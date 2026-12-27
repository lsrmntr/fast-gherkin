# Runs on GitHub: updates the mock account and writes data.json for the page.
import json, datetime as dt
import yfinance as yf
import model

trained, error = {}, ""

def new_state(tickers, start):
    return {"tickers": tickers, "start": start, "accounts": {}, "trades": []}

def download(t, **kw):
    return yf.download([t], progress=False, **kw).dropna()

def tick():
    global error
    problems = []
    for t in state["tickers"]:
        try:
            if t not in trained:
                data = download(t, start="2005-01-01", end="2015-01-01")
                if len(data) < 500:
                    raise ValueError("insufficient train data")
                trained[t] = model.train(data)
            live = download(t, start="2015-01-02")
            Openbct, pno, spec = model.signals(live)
            dates = [x.date().isoformat() for x in live.index]
            price = float(live["Close"].squeeze().iloc[-1])
            a = state["accounts"].get(t)
            if a is None:
                first = next((k for k, x in enumerate(dates) if x >= state["start"]), None)
                bench = Openbct[first] if first is not None else price
                a = state["accounts"][t] = {"cash": model.cashint, "stocks": 0.0,
                    "cost": 0.0, "realised": 0.0, "bench": model.cashint / bench,
                    "last": "", "history": {}}
            for k in range(1, len(Openbct)):
                day = dates[k]
                if day < state["start"] or day <= a["last"]:
                    continue
                if model.caught_up(a["cash"], a["stocks"], Openbct[k], a["bench"]):
                    a["ev_on"] = True      # stays on once reached
                cash, stocks = model.step(k - model.lag, a["cash"], a["stocks"], Openbct, pno, spec, trained[t], a.get("ev_on", False))
                q = stocks - a["stocks"]
                if q > 1e-9:
                    a["cost"] += q * Openbct[k]
                elif q < -1e-9:
                    out = a["cost"] * (-q / a["stocks"])
                    a["realised"] += -q * Openbct[k] - out
                    a["cost"] -= out
                if abs(q) > 1e-9:
                    state["trades"].append({"date": day, "ticker": t,
                        "side": "Buy" if q > 0 else "Sell", "qty": abs(q), "price": Openbct[k]})
                a.update(cash=cash, stocks=stocks, last=day)
                a["history"][day] = [cash + stocks * Openbct[k], a["bench"] * Openbct[k]]
            a.update(price=price, tape="".join(pno[-model.d:]))
        except Exception as e:
            problems.append(f"{t}: {e}")
    error = "; ".join(problems)

def metrics():
    accts = {t: state["accounts"][t] for t in state["tickers"] if t in state["accounts"]}
    days = sorted({x for a in accts.values() for x in a["history"]})
    curve, last = [], {t: [model.cashint, model.cashint] for t in accts}
    for day in days:
        for t, a in accts.items():
            last[t] = a["history"].get(day, last[t])
        curve.append([day, sum(v[0] for v in last.values()), sum(v[1] for v in last.values())])
    start = model.cashint * len(accts)
    equity = sum(a["cash"] + a["stocks"] * a["price"] for a in accts.values() if "price" in a)
    bh = sum(a["bench"] * a["price"] for a in accts.values() if "price" in a)
    series = [start] + [c[1] for c in curve] + [equity]
    peak, dd = start, 0
    for v in series:
        peak = max(peak, v)
        dd = min(dd, v / peak - 1 if peak else 0)
    r = [b / a - 1 for a, b in zip([start] + [c[1] for c in curve], [c[1] for c in curve]) if a]
    sharpe = None
    if len(r) > 20:
        mean = sum(r) / len(r)
        sd = (sum((x - mean) ** 2 for x in r) / (len(r) - 1)) ** 0.5
        sharpe = mean / sd * 252 ** 0.5 if sd else None
    realised = sum(a["realised"] for a in accts.values())
    return {"equity": equity, "pnl": equity - start, "ret": (equity / start - 1) * 100 if start else 0,
            "vs_bh": equity - bh, "realised": realised,
            "unrealised": sum(a["stocks"] * a.get("price", 0) - a["cost"] for a in accts.values()),
            "drawdown": dd * 100, "sharpe": sharpe, "cash": sum(a["cash"] for a in accts.values()),
            "curve": curve, "accounts": accts}

cfg = json.load(open("settings.json"))
try:
    state = json.load(open("data.json"))["state"]
except FileNotFoundError:
    state = None
if not state or (state["tickers"], state["start"]) != (cfg["tickers"], cfg["start"]):
    state = new_state(cfg["tickers"], cfg["start"])

tick()
out = dict(metrics(), trades=state["trades"][-50:][::-1], error=error,
           updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), state=state)
json.dump(out, open("data.json", "w"), allow_nan=False)
if error:
    print(error)
if not out["accounts"]:
    raise SystemExit("No ticker could be updated")

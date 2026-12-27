# Core model. Edit this file on GitHub to change how it trades.
from itertools import product

d = 4
cashint = 10000
ev_scale = 25   # trade fraction per unit of expected return: a 0.2% edge trades 5%
slippage = 0.0005        # half-spread + slippage, each side (0.05%), an assumption
sec_fee = 20.60 / 1e6    # SEC fee per dollar sold
taf_fee = 0.000195       # FINRA fee per share sold
sensitivity = 6   # higher = smaller moves trigger a trade (1 = old threshold)
lag = 0      # 1 = as originally written, 0 = trade on the open that completes the pattern

symbols = ['=', '+', '-']
atrans = []
for length in range(1, 8):
    for combo in product(symbols, repeat=length):
        atrans.append(''.join(combo))


def amount_probs(changes):
    # [amount, probability] pairs: your counting code
    inccount = []
    for k in changes:
        k = round(k, 1)          # 0.1% buckets, so amounts can repeat
        for j in inccount:
            if j[0] == k:
                j[1] += 1
                break
        else:
            inccount.append([k, 1])
    m = []
    pinccount = []
    for i in inccount:
        m.append(i[1])
    total = sum(m)
    for i in inccount:
        pinccount.append([i[0], i[1]/total])
    return pinccount


def expected(table):
    return sum(amount * p for amount, p in table)


def train(data):
    Open = data["Open"].squeeze().tolist()
    pnolist = []
    pnospeclist = []
    for i in range(len(Open) - 1):
        dif = Open[i + 1] - Open[i]
        pnospeclist.append(dif)
        if dif > 0:
            pnolist.append('+')
        elif dif < 0:
            pnolist.append('-')
        else:
            pnolist.append('=')

    jpno = "".join(pnolist)
    gposo = []
    gnego = []
    geqo = []
    gavgo = []
    gnext = []

    for j, i in enumerate(atrans):
        poso = [0] * (len(jpno) - len(i))
        nego = [0] * (len(jpno) - len(i))
        eqo = [0] * (len(jpno) - len(i))
        gayo_list = []
        nextmoves = []
        for l in range(len(jpno) - len(i)):
            if jpno[l:l + len(i)] == i:
                sl = pnospeclist[l:l + len(i)]
                # % move on the day AFTER the pattern
                nextmoves.append(100 * pnospeclist[l + len(i)] / Open[l + len(i)])
                if jpno[l + len(i)] == '+':
                    poso[l] += 1
                elif jpno[l + len(i)] == '-':
                    nego[l] += 1
                elif jpno[l + len(i)] == '=':
                    eqo[l] += 1
                p = 0
                pc = 0
                n = 0
                nc = 0
                ec = 0
                for z in sl:
                    if z > 0:
                        p += z
                        pc += 1
                    elif z < 0:
                        n += z
                        nc += 1
                    else:
                        ec += 1
                gayo_list.append(((p / (pc + nc + ec)), (n / (pc + nc + ec))))

        ups = amount_probs([x for x in nextmoves if x > 0])
        downs = amount_probs([-x for x in nextmoves if x < 0])
        gnext.append((ups, downs))      # two separate lists
        gposo.append(poso)
        gnego.append(nego)
        geqo.append(eqo)
        if gayo_list:
            u = sum(x[0] for x in gayo_list) / len(gayo_list)
            um = sum(x[1] for x in gayo_list) / len(gayo_list)
            gavgo.append((u, um))
        else:
            gavgo.append((0, 0))

    probso = []
    mc = 5
    for j, pattern in enumerate(atrans):
        tpos = sum(gposo[j])
        tneg = sum(gnego[j])
        teq = sum(geqo[j])
        to = tpos + tneg + teq

        if to == 0 or to < mc:
            continue

        ppos = tpos / to
        pneg = tneg / to
        peq = teq / to
        faketuple69 = [ppos, pneg, peq, gavgo[j], pattern]
        faketuple69.insert(4, (expected(gnext[j][0]), expected(gnext[j][1])))
        probso.append(faketuple69)

    for i in probso:
        i.insert(0, len(i[-1]))

    dprobs = [i for i in probso if i[0] == d]
    return dprobs


def signals(databct):
    Openbct = databct["Open"].squeeze().tolist()
    pnolistbct = []
    pnospeclistbct = []
    for i in range(len(Openbct) - 1):
        dif = Openbct[i+1] - Openbct[i]
        pnospeclistbct.append(dif)
        if dif > 0:
            pnolistbct.append('+')
        elif dif < 0:
            pnolistbct.append('-')
        else:
            pnolistbct.append('=')
    return Openbct, pnolistbct, pnospeclistbct


def step(i, cash, stocks, Openbct, pnolistbct, pnospeclistbct, dprobs, ev_on=True):
    if not ev_on:                      # opening phase: go all in
        price = Openbct[i + lag]
        return 0.0, stocks + cash / (price * (1 + slippage))

    mavgs = 0
    if i > 30:
        nums = pnospeclistbct[i-30:i]
        mavgs = sum(nums)/30
    if mavgs > 0:
        cp = 0.55*mavgs
    elif mavgs < 0:
        cp = abs(0.49*mavgs)
    else:
        cp = 0.52

    cp = cp / sensitivity

    if i >= d:
        a = "".join(pnolistbct[i - d:i])
        matched = None
        for j in dprobs:
            if j[-1] == a:
                matched = j
                pp = j[1]
                pn = j[2]
                break

        if matched is not None:
            price = Openbct[i + lag]
            up, down = matched[5]                     # E[A|+], E[A|-] in %
            buy = pp * up / 100 * Openbct[i]          # P(+|pattern) E[A|+] in $
            sell = pn * down / 100 * Openbct[i]       # P(-|pattern) E[A|-] in $
            if buy > cp and buy >= sell:
                alloc_frac = min(ev_scale * (buy - sell) / price, 1.0)    # EV
                target_dollars = cash * alloc_frac
                shares_to_buy = target_dollars / (price * (1 + slippage))
                stocks += shares_to_buy
                cash -= target_dollars

            elif sell > cp:
                sell_frac = min(ev_scale * (sell - buy) / price, 1.0)     # -EV
                shares_to_sell = stocks * sell_frac
                stocks -= shares_to_sell
                proceeds = shares_to_sell * price * (1 - slippage)
                fees = proceeds * sec_fee + min(shares_to_sell * taf_fee, 9.79)
                cash += proceeds - fees

    return cash, stocks


def caught_up(cash, stocks, price, bench):
    # "with" buy and hold means within 0.2% of it
    return stocks > 0 and cash + stocks * price >= 0.998 * bench * price

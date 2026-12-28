# Bare bones: after this pattern, did the open usually rise or fall?
d = 4             # pattern length
cashint = 10000   # per stock
fraction = 0.5    # share of cash bought, or of shares sold, on each signal
lag = 0           # trade on the open that completes the pattern
slippage = 0.0005 # trading cost, each side


def signals(data):
    Openbct = data["Open"].squeeze().tolist()
    pnolist, pnospeclist = [], []
    for i in range(len(Openbct) - 1):
        dif = Openbct[i+1] - Openbct[i]
        pnospeclist.append(dif)
        pnolist.append('+' if dif > 0 else '-' if dif < 0 else '=')
    return Openbct, pnolist, pnospeclist


def train(data):
    jpno = "".join(signals(data)[1])
    counts = {}                          # pattern -> what came next
    for l in range(len(jpno) - d):
        c = counts.setdefault(jpno[l:l+d], {'+': 0, '-': 0, '=': 0})
        c[jpno[l+d]] += 1
    # pattern -> (P(+|pattern), P(-|pattern))
    return {p: (c['+']/sum(c.values()), c['-']/sum(c.values()))
            for p, c in counts.items() if sum(c.values()) >= 5}


def step(i, cash, stocks, Openbct, pnolistbct, pnospeclistbct, probs):
    if i < d:
        return cash, stocks
    a = "".join(pnolistbct[i-d:i])
    if a not in probs:
        return cash, stocks
    pp, pn = probs[a]
    price = Openbct[i + lag]
    if pp > pn:                          # buy
        stocks += cash * fraction / (price * (1 + slippage))
        cash -= cash * fraction
    elif pn > pp:                        # sell
        cash += stocks * fraction * price * (1 - slippage)
        stocks -= stocks * fraction
    return cash, stocks

# Core model. Edit this file on GitHub to change how it trades.
from itertools import product

d = 4
cashint = 25000
sensitivity = 5   # higher = smaller moves trigger a trade (1 = old threshold)
lag = 1      # 1 = as originally written, 0 = trade on the open that completes the pattern

symbols = ['=', '+', '-']
atrans = []
for length in range(1, 8):
    for combo in product(symbols, repeat=length):
        atrans.append(''.join(combo))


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

    for j, i in enumerate(atrans):
        poso = [0] * (len(jpno) - len(i))
        nego = [0] * (len(jpno) - len(i))
        eqo = [0] * (len(jpno) - len(i))
        gayo_list = []
        for l in range(len(jpno) - len(i)):
            if jpno[l:l + len(i)] == i:
                sl = pnospeclist[l:l + len(i)]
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


def step(i, cash, stocks, Openbct, pnolistbct, pnospeclistbct, dprobs):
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
            buy = abs(pp * matched[4][0])
            sell = abs(pn * matched[4][1])
            if buy > cp and buy >= sell:
                alloc_frac = min(abs(pp * matched[4][0]) / price, 1.0)
                target_dollars = cash * alloc_frac
                shares_to_buy = target_dollars / price
                stocks += shares_to_buy
                cash -= target_dollars

            elif sell > cp:
                sell_frac = min(abs(pn * matched[4][1]) / price, 1.0)
                shares_to_sell = stocks * sell_frac
                stocks -= shares_to_sell
                cash += shares_to_sell * price

    return cash, stocks

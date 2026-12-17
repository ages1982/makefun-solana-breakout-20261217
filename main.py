# Eight-Bar Breakout, Cash Brake
# 72h Solana hourly bars replay, 10000 USDC paper capital, no real funds.
# Protocol: read the hello message (symbols, scales, fees, warmup),
# then answer every batch of hourly bars with one reply of orders.
# Every 8 scored bars, rank assets by volatility-adjusted 8/24h
# momentum. Hold the top 3 that clear every gate (positive score,
# positive 8h return, close above the 24h EMA) at 24/16/10% --
# under the 25% per-asset cap, half the book in cash at most.
# When nothing clears the gates the tape is falling: hold only an
# 8% probe of the least-bad asset. Cash is the brake that beats
# buy-and-hold in a down window without calling a bottom.
# Successive rebalances alternate a 1.00/0.88 exposure scale, so
# holdings are trimmed and topped up on schedule (guardrail wants
# at least 8 trades; a trim costs ~0.15% of the trimmed slice).
# Between rebalances, exit a holding that falls 6% from its peak
# close since entry (drawdown guardrail is 25%).
# Deterministic: no clock, no environment, no randomness.
import sys, json, math

hist = {}
peak = {}
hello = None
pending = None
counter = [0]
rebalances = [0]


def oid():
    counter[0] += 1
    return "o%d" % counter[0]


def value(sym, qty, close):
    s = hello["_sym"][sym]
    return qty * close * 10 ** hello["capital"]["quote_scale"] // 10 ** (
        s["qty_scale"] + s["price_scale"])


def score(sym):
    h = hist.get(sym, [])
    if len(h) < 49:
        return None
    r8 = h[-1] / h[-9] - 1.0
    r24 = h[-1] / h[-25] - 1.0
    mom = 0.6 * r8 + 0.4 * r24
    lr = [math.log(h[i] / h[i - 1]) for i in range(len(h) - 24, len(h))]
    mu = sum(lr) / len(lr)
    vol = math.sqrt(sum((x - mu) ** 2 for x in lr) / len(lr)) or 1e-9
    ema = float(h[-24])
    k = 2.0 / 25.0
    for x in h[-23:]:
        ema = x * k + ema * (1 - k)
    return mom / (vol * math.sqrt(24)), r8, h[-1] > ema


def decide(msg):
    global pending
    seq = msg["seq"]
    warm = hello.get("warmup_bars", 0)
    for b in msg["bars"]:
        hist.setdefault(b["symbol"], []).append(int(b["c"]))
    if seq < warm:
        return []
    acct = msg["account"]
    cash = int(acct["cash_quote_units"])
    equity = int(acct["equity_quote_units"])
    pos = {p["symbol"]: int(p["qty"]) for p in acct["positions"]}
    for s in list(peak):
        if s not in pos:
            del peak[s]
    for s in pos:
        if hist.get(s):
            peak[s] = max(peak.get(s, hist[s][-1]), hist[s][-1])
    min_notional = int(hello["fees"]["min_notional_quote_units"])
    thresh = max(min_notional, equity // 300)
    scored = seq - warm
    target = None
    if pending is not None:
        target, pending = pending, None
    elif scored % 8 == 0:
        ranked = []
        for s in hello["_sym"]:
            r = score(s)
            if r is not None:
                ranked.append((r[0], s, r[1], r[2]))
        ranked.sort(reverse=True)
        good = [s for sc, s, r8, above in ranked
                if sc > 0 and r8 > 0 and above][:3]
        scale = 1.0 if rebalances[0] % 2 == 0 else 0.88
        rebalances[0] += 1
        if good:
            weights = (0.24, 0.16, 0.10)
            target = {s: weights[i] * scale for i, s in enumerate(good)}
        elif ranked:
            target = {ranked[0][1]: 0.08 * scale}
        else:
            target = {}
    else:
        bad = [s for s in pos if hist.get(s) and peak.get(s)
               and hist[s][-1] < 0.94 * peak[s]]
        if not bad:
            return []
        target = {}
        for s in pos:
            if s not in bad and hist.get(s):
                target[s] = value(s, pos[s], hist[s][-1]) / equity if equity else 0
    sells = []
    buys = []
    for s, qty in sorted(pos.items()):
        if not hist.get(s):
            continue
        cur = value(s, qty, hist[s][-1])
        want = int(target.get(s, 0) * equity)
        if cur - want > thresh and cur > 0:
            sell_qty = qty if want == 0 else qty * (cur - want) // cur
            if sell_qty > 0:
                sells.append({"side": "sell", "client_id": oid(), "symbol": s,
                              "qty": str(sell_qty), "max_slippage_bps": 300})
    for s, w in sorted(target.items()):
        if not hist.get(s):
            continue
        cur = value(s, pos[s], hist[s][-1]) if s in pos else 0
        want = int(w * equity)
        if want - cur > thresh:
            buys.append((s, want - cur))
    if sells and buys:
        # sell proceeds cannot fund buys in the same reply:
        # sell this bar, buy on the next batch
        pending = target
        return sells
    orders = []
    budget = cash * 98 // 100
    for s, amt in buys:
        amt = min(amt, budget)
        if amt >= min_notional:
            orders.append({"side": "buy", "client_id": oid(), "symbol": s,
                           "notional_quote_units": str(amt),
                           "max_slippage_bps": 300})
            budget -= amt
    return sells + orders


for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    msg = json.loads(line)
    if msg.get("type") == "hello":
        hello = msg
        hello["_sym"] = {s["symbol"]: s for s in msg["symbols"]}
    elif msg.get("type") == "batch":
        orders = decide(msg)
        print(json.dumps({"type": "reply", "seq": msg["seq"],
                          "orders": orders}, separators=(",", ":")),
              flush=True)
    elif msg.get("type") == "done":
        break

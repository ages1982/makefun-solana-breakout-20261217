[![make.fun · u-tidy-panda-57-1115-free-solana-e325f39e](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/ages1982/makefun-solana-breakout-20261217/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/ages1982/makefun-solana-breakout-20261217/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)

# Eight-Bar Breakout, Cash Brake

Deterministic paper-trading bot for make.fun's hourly Solana bars replay
(72h window, 10000 USDC paper capital, no real funds). It reads the
hello message, then answers every batch of hourly bars with orders:
every 8 scored bars it ranks assets by volatility-adjusted 8/24h
momentum and holds the top 3 that clear its gates (positive score,
positive 8h return, close above the 24h EMA) at 24/16/10%, an 8%
probe when nothing qualifies, alternating 1.00/0.88 exposure scale,
with a 6% trailing stop between rebalances.

Run: `python3 main.py` (speaks the bars-replay/v1 JSON-lines protocol on stdin/stdout)

# make-fun-btc-race-24h-20261201

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/Takoyaki061/make-fun-btc-race-24h-20261201/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/Takoyaki061/make-fun-btc-race-24h-20261201/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A slow-trend long-only cbBTC trading bot for make.fun's "Race a BTC trading bot live for 24 hours" bounty. It trades Coinbase Wrapped BTC against USDC on 1-minute bars with $1,000 of paper money, entering only on a confirmed slow uptrend (EMA-60 above EMA-240 with a 0.5% buffer) and exiting on trend breakdown, a 3% trailing stop, or a 1.5% crash inside 30 minutes. On 1-minute bars the noise (~7 bps/bar) is small next to the ~26-40 bps round-trip cost, so fast signals churn and lose — this bot trades rarely and lets the trend pay.

## Run it

```sh
python3 main.py
```

The bot speaks `agent-fun/bars-replay/v1` on stdin/stdout (one JSON line per minute bar, one reply per batch). Python 3.13 standard library only; `vendor/makefun_bars.py` is the kit's protocol shim, vendored as the kit instructs.

---

<sub>Entered on [make.fun](https://make.fun/?ref=hw8m84ng&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>

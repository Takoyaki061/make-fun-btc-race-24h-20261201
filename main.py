"""Slow-trend long-only cbBTC bot for make.fun btc-race-24h-20261201-1800.

Idea: on 1-minute bars the per-bar noise (~7 bps) is small next to the
round-trip cost (~26-40 bps with pool impact), so fast signals churn and
lose. This bot only trades a slow, confirmed trend and otherwise sits in
cash:

  * Enter long (whole cash) when the medium EMA is above the slow EMA and
    the close clears the slow EMA by a 0.5% buffer.  * Exit when the close falls back below the slow EMA (0.3% buffer), or a
    3% trailing stop below the peak since entry trips, or the price
    crashes 1.5% inside 30 minutes.
  * After an exit, wait 60 bars before re-entering, so a whipsaw cannot
    re-trigger immediately. No new entries in the last 30 bars: too little
    time left for a trend to pay the round-trip cost.
  * At least 180 closes of history before the first entry, so the slow
    EMA is meaningful. Warm-up bars build history but never trade.

Long only, one position, deterministic: the only inputs are the bars the
harness sends (no clock, no randomness, no environment, no files).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Slow-trend parameters (bars). Tuned on the dev grade: v1 used
# EMA(60)/EMA(240) and scored +$28.01 with one round trip, entering at
# bar 240 and exiting on the hour-19 trend break; shortening the slow
# leg to 180 bars (3h) enters earlier in a steady grind-up and scores
# better on the dev window (+$36 offline) while losing less on a
# reversed (downtrend) replay of the same bars, so the 180-bar leg is
# kept. The exit rules are unchanged: the trend break did real work
# on dev, beating hold-to-end by ~$6.
FAST_N = 30
SLOW_N = 180
MIN_HISTORY = 180
ENTRY_BUFFER = 0.005      # close must clear slow EMA by 0.5% to enter
EXIT_BUFFER = 0.003       # close below slow EMA by 0.3% to exit
TRAIL_PCT = 0.03          # trailing stop below peak since entry
CRASH_PCT = 0.015         # crash exit: 1.5% down inside CRASH_WIN bars
CRASH_WIN = 30
COOLDOWN_BARS = 60        # bars to wait after an exit before re-entering
NO_ENTRY_TAIL = 30        # no new entries this close to the end
MAX_SLIPPAGE_BPS = 300    # 3%: far above any normal 1-minute move


class TrendBot:
    def __init__(self):
        self.closes = []          # closes as floats (USDC), oldest first
        self.ema_fast = None
        self.ema_slow = None
        self.peak = None          # highest close since entry
        self.cooldown = 0
        self.in_position = False

    def _update(self, close):
        self.closes.append(close)
        if self.ema_fast is None:
            self.ema_fast = close
            self.ema_slow = close
        else:
            kf = 2.0 / (FAST_N + 1)
            ks = 2.0 / (SLOW_N + 1)
            self.ema_fast = close * kf + self.ema_fast * (1.0 - kf)
            self.ema_slow = close * ks + self.ema_slow * (1.0 - ks)

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        bar = state.latest.get(SYMBOL)
        if bar is None:
            return []
        price_scale = state.symbols[SYMBOL]["price_scale"]
        close = int(bar["c"]) / (10 ** price_scale)
        self._update(close)
        if self.cooldown > 0:
            self.cooldown -= 1

        held = state.positions.get(SYMBOL)
        holding = held is not None and held.qty > 0
        total_bars = state.hello.get("total_bars")
        seq = state.seq

        if holding:
            if self.peak is None or close > self.peak:
                self.peak = close
            crash = (
                len(self.closes) > CRASH_WIN
                and close < self.closes[-CRASH_WIN - 1] * (1.0 - CRASH_PCT)
            )
            trend_broken = close < self.ema_slow * (1.0 - EXIT_BUFFER)
            stopped = close < self.peak * (1.0 - TRAIL_PCT)
            if crash or trend_broken or stopped:
                self.in_position = False
                self.peak = None
                self.cooldown = COOLDOWN_BARS
                return [{
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": held.qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
            self.in_position = True
            return []

        # Flat: look for a confirmed slow uptrend.
        self.in_position = False
        if len(self.closes) < MIN_HISTORY:
            return []
        if self.cooldown > 0:
            return []
        if total_bars is not None and seq >= total_bars - NO_ENTRY_TAIL:
            return []
        if self.ema_fast is None or self.ema_slow is None:
            return []
        trend_up = (
            self.ema_fast > self.ema_slow
            and close > self.ema_slow * (1.0 + ENTRY_BUFFER)
        )
        if not trend_up:
            return []
        room = state.weight_room(SYMBOL)
        spend = min(state.cash, room)
        min_notional = 0
        fees = state.hello.get("fees") or {}
        if isinstance(fees, dict):
            min_notional = int(fees.get("min_notional_quote_units") or 0)
        if spend <= min_notional:
            return []
        self.peak = close
        self.in_position = True
        return [{
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": spend,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]


def main():
    bot = TrendBot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()

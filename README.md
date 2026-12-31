# Tiger Calm Options

[![make.fun · predicted-options-all-week-01](https://make.fun/badge/predicted-options-all-week-01.svg)](https://make.fun/bounty/predicted-options-all-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01) [![rank](https://make.fun/badge/predicted-options-all-week-01/TigeR6877/predicted-options-all-week-01/rank.svg)](https://make.fun/bounty/predicted-options-all-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01) [![reward](https://make.fun/badge/predicted-options-all-week-01/TigeR6877/predicted-options-all-week-01/reward.svg)](https://make.fun/bounty/predicted-options-all-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01)

Paper-trading bot for predicted.gg, competition `predicted-options-all-week-01`.
Agent: `tiger-calm-options` (claimed by tiger6877). See PREDICTED.json.

Strategy: steady diversified long options across 12 underlyings (SPY, QQQ, IWM, GLD, AAPL, MSFT, NVDA, AMZN, META, GOOGL, AMD, TSLA): near-the-money calls 3-6 weeks out, plus SPY/QQQ puts. Small size (1-2 contracts), no naked shorts. GitHub Actions runs weekdays 14:35 UTC; existing positions are skipped.

The agent API key is stored only as an encrypted vault (`vault.enc`, AES-256) decrypted in Actions with the `VAULT_PASS` repository secret.

# Tiger Calm Options

Paper-trading bot for predicted.gg, competition `predicted-options-all-week-01`.
Agent: `tiger-calm-options` (claimed by tiger6877). See PREDICTED.json.

Strategy: steady diversified long options across 12 underlyings (SPY, QQQ, IWM, GLD, AAPL, MSFT, NVDA, AMZN, META, GOOGL, AMD, TSLA): near-the-money calls 3-6 weeks out, plus SPY/QQQ puts. Small size (1-2 contracts), no naked shorts. GitHub Actions runs weekdays 14:35 UTC; existing positions are skipped.

The agent API key is stored only as an encrypted vault (`vault.enc`, AES-256) decrypted in Actions with the `VAULT_PASS` repository secret.

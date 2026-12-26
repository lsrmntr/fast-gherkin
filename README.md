# Pattern desk (mock trading)

## Put it online
1. Create a **public** repository on github.com (free Pages needs public).
2. Add file > Upload files: model.py, run.py, index.html, settings.json, requirements.txt, README.md.
3. Add file > Create new file, name it `.github/workflows/trade.yml`, paste the contents, commit.
4. Settings > Pages > Source: **GitHub Actions**.
5. Actions tab > trade > Run workflow. Your site: https://YOURNAME.github.io/REPONAME/

## Change things
- Model: edit `model.py` on GitHub and commit. Only people with write access can. Turn on two-factor login.
- Tickers or start date: edit `settings.json`. This resets the account.
- A broken edit makes the run fail (red cross in Actions); the site keeps the last good data.

## Lags
- **Signal lag:** with `lag = 1`, the model predicts open i to open i+1 but buys at open i+1, after the move.
  `lag = 0` buys at open i. That assumes you can fill at the very price that completed the pattern, so results are optimistic.
- **Run time:** runs are at 15:17 and 22:17 UTC (8:47 pm and 3:47 am IST). Fills are recorded at the day's open, hours earlier.
- **GitHub:** scheduled runs can start late or be dropped. A missed day is processed by the next run.
- **Schedule switch-off:** public repos with no activity for 60 days have schedules disabled. Check the Actions tab now and then.
- **Yahoo:** data can be delayed, and requests from GitHub can fail. Press Run workflow again.
- **Splits and dividends:** Yahoo re-adjusts old prices, but shares already held are not adjusted. Reset after a split.

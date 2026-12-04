# Dhi Command Centre

When the user shares a new telemetry export zip (files `01_inventory_daily.csv` … `08_accounts_summary.csv`), update the dashboard:

```bash
scripts/update.sh <path-to-zip>
```

This rebuilds `index.html` and `data/`, commits and pushes to `main`, and deploys to Vercel (project `dhi-dashboard`, public at https://dhi-dashboard-kaarthiksr-4602.vercel.app).

- Vercel needs an API token for `api.vercel.com`. In a cloud session, request it with the credential tool if a deploy returns 401/403; never ask for it in chat.
- Before pushing, open `index.html` in a browser (Playwright) and check every section renders with no console errors.
- After the update, report the new date range and any figures that moved a lot (join rate, reply time, cost per hour).
- Page code lives in `src/page.html` and `src/shell.html`; edit those, not `index.html`.

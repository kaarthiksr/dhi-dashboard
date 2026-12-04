# Dhi Command Centre (V1)

A single-file dashboard of Dhi's alpha and staging telemetry, Nov 23 to Dec 3, 2026 (UTC).

Open `index.html` in any browser. It has no server or network dependency: the data and the charting library (d3 v7.9.0) are embedded in the file. To host it, deploy the folder as a static site (for example on Vercel).

## Sections

- **Today's summary:** headline numbers, meetings per day by join result, and a short list of what happened.
- **Keeping users happy:** first-meeting success, accounts that came back, join rate by call app, registered users, accounts table.
- **AI quality & speed:** voice turn outcomes, reply time by day, time per voice stage.
- **App health & servers:** join results, how bot jobs ended, top exceptions, platform signals, recap and follow-up delivery.
- **Money & costs:** AI and speech cost per meeting hour, per day and per account.
- **What's measurable:** each metric in the Metrics Dictionary against what telemetry holds.

Filters: environment, call app, and window (whole export or last 7 days).

## Data

| File | From |
|---|---|
| `data/meetings.csv` | Telemetry file 07, one row per accepted dispatch |
| `data/exceptions.csv` | Telemetry file 06 |
| `data/voice_daily.json` | File 03 voice turns, summarised by `scripts/derive.py` |
| `data/voice_stages.json` | File 04 `dhi.voice.stage_duration` |
| `data/users_daily.json` | File 04 user and account gauges |
| `data/delivery_daily.json` | File 02 recap and delivery steps |
| `data/platform_daily.json` | File 01b Azure container logs |

The copies in `data/` are for reference. `index.html` embeds the same data.

## Updating with new telemetry

```bash
scripts/update.sh path/to/dhi-telemetry.zip
```

This rebuilds `index.html` and `data/` from the export, commits and pushes to GitHub, and deploys to Vercel (set `VERCEL_TOKEN` when running it on your own machine). Page code lives in `src/`; `index.html` is generated.

## Known data caveats

- 672 voice turns recorded a negative reply time and are excluded from reply-time figures.
- Reply time is the model's time to first audio, not the full wait from when a person stops speaking.
- Cost is AI and speech only, and is a floor where usage items had no price.
- Account refs are pseudonymous; no names or emails are included.

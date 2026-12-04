# Builds the Dhi Command Centre datasets from the telemetry export (2026-11-23 to 2026-12-03).
# Usage: python3 -I derive.py <telemetry_dir> <out_dir>
import sys, json, pandas as pd, numpy as np
T, O = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
CODE = open(__file__).read()
rd = lambda f: pd.read_csv(T + f, encoding='utf-8-sig', low_memory=False)

def env_of(rev):
    return 'staging' if isinstance(rev, str) and 'staging' in rev else 'alpha'

def dump(name, rows, inputs):
    meta = [{"label": "derive.py", "value": CODE, "type": "code", "lang": "python"},
            {"label": "Input", "value": inputs}]
    rows = [{k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.items()} for r in rows]
    json.dump({"rows": rows, "meta": meta}, open(O + name, 'w'))

# Voice turns: reply time (t.first_audio) and outcome, per day/env/call app, with ALL and 7D windows.
m = rd('07_account_meetings.csv')
lane_by_call = m.dropna(subset=['CallId']).set_index('CallId').Lane.to_dict()
s = rd('03_meeting_and_ai_spans.csv')
v = s[s.Operation == 'voice.turn'].copy()
v['day'] = v.TimeGenerated.str[:10]
v['env'] = v.Revision.map(env_of)
v['lane'] = v.CallId.map(lane_by_call).fillna('unknown')
v['fa'] = v.Measures.map(lambda x: json.loads(x).get('t.first_audio') if isinstance(x, str) else None).astype(float)
last = v.day.max()
days7 = sorted(v.day.unique())[-7:]
rows = []
for env in ['all', 'alpha', 'staging']:
    for lane in ['all', 'meet', 'teams-browser', 'zoom', 'unknown']:
        d = v if env == 'all' else v[v.env == env]
        d = d if lane == 'all' else d[d.lane == lane]
        groups = [(day, g) for day, g in d.groupby('day')] + [('ALL', d), ('7D', d[d.day.isin(days7)])]
        for day, g in groups:
            fa = g.fa[g.fa >= 0]
            oc = g.Outcome.value_counts()
            rows.append({"day": day, "env": env, "lane": lane, "turns": int(len(g)),
                         "answered": int(oc.get('success', 0)), "interrupted": int(oc.get('cancelled', 0)),
                         "empty": int(oc.get('empty', 0)), "skipped": int(oc.get('skipped', 0)),
                         "failed": int(oc.get('failed', 0)), "timed": int(len(fa)),
                         "negative": int((g.fa < 0).sum()),
                         "p50s": round(float(fa.quantile(.5)), 3) if len(fa) else None,
                         "p95s": round(float(fa.quantile(.95)), 3) if len(fa) else None})
dump('voice_daily.json', rows, '03_meeting_and_ai_spans.csv (Operation = voice.turn), 07_account_meetings.csv (call app by CallId)')

# Voice stage timings from the dhi.voice.stage_duration histogram (sum / samples).
g = rd('04_metrics_hourly.csv')
st = g[g.Metric == 'dhi.voice.stage_duration'].copy()
st['env'] = st.Dims.str.extract(r'dhi\.env=(\w+)')[0].fillna('unknown')
st['stage'] = st.Dims.str.extract(r'stage=([\w]+)')[0]
rows = []
for env in ['all', 'alpha', 'staging']:
    d = st if env == 'all' else st[st.env == env]
    for stage, x in d.groupby('stage'):
        rows.append({"env": env, "stage": stage, "samples": int(x.Samples.sum()),
                     "avgMs": round(1000 * x.Sum.sum() / x.Samples.sum(), 1), "maxMs": round(1000 * x.Max.max(), 1)})
dump('voice_stages.json', rows, '04_metrics_hourly.csv (Metric = dhi.voice.stage_duration)')

# Registered users and accounts: the scheduler's gauges, last value per day and env.
u = g[g.Metric.isin(['dhi.users.total', 'dhi.accounts.total'])].copy()
u['env'] = u.Dims.str.extract(r'dhi\.env=(\w+)')[0]
u = u.dropna(subset=['env'])
u['day'] = u.Hour.str[:10]
u = u.sort_values('Hour').groupby(['day', 'env', 'Metric']).Max.last().unstack('Metric').reset_index()
rows = [{"day": r.day, "env": r.env, "users": int(r['dhi.users.total']), "accounts": int(r['dhi.accounts.total'])} for _, r in u.iterrows()]
dump('users_daily.json', rows, '04_metrics_hourly.csv (Metric = dhi.users.total, dhi.accounts.total)')

# Delivery of recaps, notifications and follow-ups, per day and outcome (both environments).
o = rd('02_operations_hourly.csv')
keep = {'recap.pipeline': 'Recaps built', 'notification.send': 'Notifications sent',
        'continuity.deliver': 'Follow-ups delivered', 'memory.ingest': 'Memory updates'}
o = o[o.Operation.isin(keep)].copy()
o['day'] = o.Hour.str[:10]
o['Outcome'] = o.Outcome.fillna('unknown')
x = o.groupby(['day', 'Operation', 'Outcome']).Calls.sum().reset_index()
rows = [{"day": r.day, "operation": keep[r.Operation], "outcome": r.Outcome, "calls": int(r.Calls)} for _, r in x.iterrows()]
dump('delivery_daily.json', rows, '02_operations_hourly.csv (recap.pipeline, notification.send, continuity.deliver, memory.ingest)')

# Platform signals: container restarts, failed health probes and exits per day (Azure logs, both environments).
p = rd('01b_platform_logs_daily.csv')
keep = ['ProbeFailed', 'ContainerTerminated', 'ProcessExited', 'BackOff', 'OOMKilled', 'ScaledObjectCheckFailed']
p = p[p.Reason.isin(keep)]
x = p.groupby([p.Day.str[:10], 'Reason']).Rows.sum().reset_index()
rows = [{"day": r.Day, "reason": r.Reason, "count": int(r.Rows)} for _, r in x.iterrows()]
dump('platform_daily.json', rows, '01b_platform_logs_daily.csv')
print('ok', last, days7)

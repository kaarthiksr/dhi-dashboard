# Builds the standalone dashboard (index.html) and data/ from a telemetry export folder.
# Usage: python3 scripts/build.py <telemetry_dir>
import json, os, re, subprocess, sys
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.abspath(sys.argv[1])
DATA = os.path.join(ROOT, 'data')
os.makedirs(DATA, exist_ok=True)

# 1. Derived datasets.
subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'scripts', 'derive.py'), T, DATA], check=True)

# 2. Raw CSVs the page reads directly, without the byte-order mark.
for src, dst in [('07_account_meetings.csv', 'meetings.csv'), ('06_exceptions_daily.csv', 'exceptions.csv')]:
    text = open(os.path.join(T, src), encoding='utf-8-sig').read()
    open(os.path.join(DATA, dst), 'w', encoding='utf-8').write(text)

# 3. Date labels from the meetings file.
days = sorted({line.split(',', 1)[0][:10] for line in open(os.path.join(DATA, 'meetings.csv')).read().splitlines()[1:] if line})
first, last = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
span = (last - first).days + 1
fmt = lambda d: f"{d:%b} {d.day}"
labels = {
    '{{RANGE}}': f"{fmt(first)} – {fmt(last)}",
    '{{RANGE7}}': f"{fmt(last - timedelta(days=6))} – {fmt(last)}",
    '{{RANGE_YEAR}}': f"{fmt(first)} – {fmt(last)}, {last.year}",
    '{{DAYS}}': str(span),
    '{{LAST}}': fmt(last),
}

# 4. Assemble the single file.
page = open(os.path.join(ROOT, 'src', 'page.html')).read()
shell = open(os.path.join(ROOT, 'src', 'shell.html')).read()
for k, v in labels.items():
    page, shell = page.replace(k, v), shell.replace(k, v)
scripts = ''.join(re.findall(r'<script>.*?</script>', page, re.S))
body = re.sub(r'<script>.*?</script>', '', page, flags=re.S)
rows = lambda f: json.load(open(os.path.join(DATA, f)))['rows']
blob = {'voiceFile': rows('voice_daily.json'), 'stageFile': rows('voice_stages.json'), 'usersFile': rows('users_daily.json'),
        'delivFile': rows('delivery_daily.json'), 'platform': rows('platform_daily.json')}
parts = {
    '<!--PAGE-->': body, '<!--SCRIPTS-->': scripts,
    '<!--MEETINGS-->': open(os.path.join(DATA, 'meetings.csv')).read(),
    '<!--EXCEPTIONS-->': open(os.path.join(DATA, 'exceptions.csv')).read(),
    '<!--JSON-->': json.dumps(blob).replace('</', '<\\/'),
    '<!--D3-->': open(os.path.join(ROOT, 'vendor', 'd3.min.js')).read(),
}
for k, v in parts.items():
    if k not in ('<!--PAGE-->', '<!--SCRIPTS-->') and '</script' in v.lower():
        sys.exit(f'{k} contains a closing script tag')
    shell = shell.replace(k, v, 1)
open(os.path.join(ROOT, 'index.html'), 'w').write(shell)
print(f"Built index.html for {labels['{{RANGE_YEAR}}']} ({span} days, {len(shell):,} bytes)")

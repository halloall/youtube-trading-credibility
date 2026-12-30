import pathlib

root = pathlib.Path('.')
payload = root / '.tmp_payload'

p = root / 'src/youtube/constants.py'
t = p.read_text()
t = t.replace('CAPTIONS_PROXY_WORKERS_DEFAULT = 6', 'CAPTIONS_PROXY_WORKERS_DEFAULT = 3')
p.write_text(t)

p = root / 'docs/youtube-proxy-captions.md'
t = p.read_text()
for a, b in [
    ('(`--workers`, default **6**, max 16)', '(`--workers`, default **3**, max 16)'),
    ('`--workers` (default 6,\nmax 16)', '`--workers` (default 3,\nmax 16)'),
    ('`workers` (default 6, max 16)', '`workers` (default 3, max 16)'),
    ('--limit 100 --workers 6', '--limit 100 --workers 3'),
    ('--limit 0 --workers 6 --refresh-pool', '--limit 0 --workers 3 --refresh-pool'),
    ('--limit 536 --workers 6', '--limit 536 --workers 3'),
    ('# 100 queue rows, 6 workers, fresh pool', '# 100 queue rows, 3 workers, fresh pool'),
    ('# Whole queue (536 rows; --limit 0 = all remaining rows)', '# Whole queue (remaining rows; --limit 0 = all remaining rows)'),
    ('# 100-row measured run: fresh pool, 6 workers', '# 100-row measured run: fresh pool, 3 workers'),
    ('workers=6', 'workers=3'),
    ('with 6\n  workers it is the effective throughput per row, so the projected time for\n  536 rows is', 'with\n  parallel workers it is the effective throughput per row, so the projected\n  time for 536 rows is'),
]:
    t = t.replace(a, b)
if '### 100-row speed run and worker tuning' not in t:
    marker = '\n## How the route works'
    section = (payload / 'docs_section.md').read_text().rstrip('\n')
    t = t.replace(marker, '\n' + section + '\n' + marker, 1)
p.write_text(t)

p = root / 'MEMORY.md'
t = p.read_text()
if 'Proxy captions speed-up' not in t:
    marker = 'Living log of project state. Newest entries at the top.\n\n'
    section = (payload / 'memory_section.md').read_text().rstrip('\n')
    t = t.replace(marker, marker + section + '\n\n', 1)
p.write_text(t)

p = root / 'TODO.md'
t = p.read_text()
if 'Proxy captions speed-up' not in t:
    marker = '7853 proxies tested / 1135 alive, pool usable 496, avg 21.24 s/row.\n'
    line = (payload / 'todo_line.txt').read_text().rstrip('\n')
    t = t.replace(marker, marker + line + '\n', 1)
p.write_text(t)

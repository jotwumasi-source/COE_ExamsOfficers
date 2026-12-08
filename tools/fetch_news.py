"""Build news.json from the public KNUST RSS feeds (titles, dates and links only).
Run by .github/workflows/news.yml every 2 hours. Standard library only."""
import json, re, sys, urllib.request, email.utils, datetime as dt
import xml.etree.ElementTree as ET

FEEDS = ['https://www.knust.edu.gh/news/rss.xml', 'https://www.knust.edu.gh/rss.xml']
EXAM = re.compile(r'exam|invigilat|timetable|academic calendar|semester|registration|resum|reopen|congregation|graduat|matriculat|'
                  r'result|transcript|deadline|holiday|break|vacation|closure|suspen|lecture|orientation|fees?\b', re.I)
MAX_AGE_DAYS = 120


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (COE exams duty app news reader)'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()


def items(url):
    root = ET.fromstring(get(url))
    for it in root.iter('item'):
        t = (it.findtext('title') or '').strip()
        l = (it.findtext('link') or '').strip()
        p = it.findtext('pubDate')
        try:
            d = email.utils.parsedate_to_datetime(p).astimezone(dt.timezone.utc)
        except Exception:
            continue
        if t and l.startswith('https://www.knust.edu.gh/'):
            yield {'t': re.sub(r'\s+', ' ', t), 'u': l, 'd': d}


def main(out):
    now = dt.datetime.now(dt.timezone.utc)
    seen, rows = set(), []
    for f in FEEDS:
        try:
            for x in items(f):
                if x['u'] in seen or x['t'].lower() in seen or (now - x['d']).days > MAX_AGE_DAYS:
                    continue
                seen.add(x['u']); seen.add(x['t'].lower()); rows.append(x)
        except Exception as e:
            print('feed failed', f, e, file=sys.stderr)
    if not rows:
        print('no items; keeping old news.json', file=sys.stderr)
        return
    rows.sort(key=lambda x: x['d'], reverse=True)
    res = []
    for x in rows[:24]:
        kind = 'Announcement' if '/announcements/' in x['u'] else 'Event' if '/events/' in x['u'] else 'News'
        res.append({'t': x['t'], 'u': x['u'], 'd': x['d'].strftime('%Y-%m-%dT%H:%MZ'), 'k': kind, 'x': bool(EXAM.search(x['t']))})
    json.dump({'updated': now.strftime('%Y-%m-%dT%H:%MZ'), 'source': 'https://www.knust.edu.gh/', 'items': res},
              open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('wrote', len(res), 'items')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'news.json')

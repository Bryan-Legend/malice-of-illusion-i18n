"""Tell IndexNow search engines (Bing, Yandex, Naver, Seznam, Yep) that the pages in site/sitemap.xml changed.

Usage: python indexnow.py      (run after the changes are live)
The key is the name of the 32-character .txt file in site/; it is public by design.
"""
import json, pathlib, re, urllib.request
from build import BASE

R = pathlib.Path(__file__).parent
key = next(f.stem for f in (R / 'site').glob('*.txt') if re.fullmatch('[0-9a-f]{32}', f.stem))
urls = re.findall('<loc>(.*?)</loc>', (R / 'site/sitemap.xml').read_text('utf-8'))
body = {'host': BASE.split('/')[2], 'key': key, 'keyLocation': f'{BASE}{key}.txt', 'urlList': urls}
req = urllib.request.Request('https://api.indexnow.org/indexnow', json.dumps(body).encode(), {'Content-Type': 'application/json; charset=utf-8'})
with urllib.request.urlopen(req) as r:
    print(r.status, r.reason, f'- {len(urls)} URLs submitted')

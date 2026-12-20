"""Mirror the game's pages and assets into source/. Run from anywhere."""
import json,re,subprocess,time,pathlib
S=pathlib.Path(__file__).parent/'source'; B='https://malice.ibarayugi.com/'
def get(p):
    f=S/p; f.parent.mkdir(parents=True,exist_ok=True)
    if f.exists() and f.stat().st_size: return
    r=subprocess.run(['curl','-sSL','--fail','-o',str(f),B+p]); time.sleep(.15)
    if r.returncode: print('FAILED',p)
ids=json.loads((S/'routes.json').read_text('utf-8'))['pages']
for i in ids: get(f'data/{i}.json')
refs=set()
for f in [*S.glob('*.*'),*S.glob('data/*.json')]:
    refs|=set(re.findall(r'assets/[\w.\-]+',f.read_text('utf-8',errors='ignore')))
refs|={'assets/%s.webp'%h for h in re.findall(r"image:'(\w+)'",(S/'app.js').read_text('utf-8'))}
for r in sorted(refs): get(r)
print(len(ids),'pages',len(refs),'assets')

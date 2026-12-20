"""List every translatable string once, in reading order -> strings_ja.json"""
import json,re,pathlib
R=pathlib.Path(__file__).parent; S=R/'source'
JA=re.compile(r'[぀-ヿ㐀-鿿！-｠]|[―…ー]{2}')
LEAF=re.compile(r'<(p|h[1-6]|li|td|th|summary|blockquote|div)\b[^>]*>((?:(?!<(?:p|h[1-6]|li|td|th|ul|ol|div|blockquote)\b).)*?)</\1>',re.S)
def units(d):
    """yield strings of a page/blocks tree"""
    if isinstance(d,list):
        for x in d: yield from units(x)
    elif isinstance(d,dict):
        for k,v in d.items():
            if k in('id','path','kind','character','chapter','type','src','href','image','text'): continue
            if k=='html':
                got=[m.group(2) for m in LEAF.finditer(v)]
                rest=LEAF.sub('',v)
                if JA.search(re.sub('<[^>]+>','',rest)): yield 'WHOLE:'+v
                yield from got
            elif isinstance(v,str): yield v
            elif isinstance(v,(dict,list)): yield from units(v)
def main():
    rt=json.loads((S/'routes.json').read_text('utf-8'))
    seen={}; 
    for i,m in rt['pages'].items():
        d=json.loads((S/f'data/{i}.json').read_text('utf-8'))
        for u in units(d):
            if JA.search(u) and u not in seen: seen[u]=m['path']
    h=json.loads((S/'home.json').read_text('utf-8'))
    for u in units(h):
        if JA.search(u) and u not in seen: seen[u]='home'
    json.dump([{'n':n,'page':p,'ja':u} for n,(u,p) in enumerate(seen.items())],open(R/'strings_ja.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
    return seen
if __name__=='__main__':
    s=main(); print(len(s),'strings',sum(map(len,s)),'chars',sum(u.startswith('WHOLE') for u in s),'whole')

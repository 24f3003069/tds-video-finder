"""Add derived timed keyword windows from authorized local captions."""
import argparse, collections, json, pathlib, re, sys
from search_common import tokens

def to_secs(s):
 s=s.replace(',','.');a=s.split(':');n=0.
 for x in a:n=n*60+float(x)
 return int(n)
def events(p):
 if p.suffix=='.json3' or p.suffix=='.json':
  for e in json.loads(p.read_text(errors='replace')).get('events',[]):
   text=''.join(x.get('utf8','') for x in e.get('segs',[]))
   if text.strip():yield int(e.get('tStartMs',0))/1000,text
 else:
  raw=p.read_text(errors='replace')
  for m in re.finditer(r'(?m)^\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d+)\s*-->[^\n]*\n([\s\S]*?)(?=\n\s*\n|\Z)',raw):
   t=to_secs(m.group(1));text=re.sub('<[^>]+>','',m.group(2))
   if text.strip():yield t,text
def main():
 a=argparse.ArgumentParser();a.add_argument('--captions-dir',required=True);a.add_argument('--cache',required=True);args=a.parse_args()
 root=pathlib.Path(args.cache)
 vm=json.loads((root/'video_manifest.json').read_text())
 n=0
 for p in pathlib.Path(args.captions_dir).rglob('*'):
  if p.suffix.lower() not in ('.json3','.json','.vtt','.srt'):continue
  id=next((i for i in vm if i in p.name),None)
  if not id:continue
  ev=list(events(p))
  if not ev:continue
  windows=collections.defaultdict(list)
  for t,txt in ev:
   start=int(t)//60*60
   windows[start].append(txt)
   if start>=60:windows[start-60].append(txt)
  chunks=[]
  for start,txt in sorted(windows.items()):
   c=collections.Counter(tokens(' '.join(txt)))
   if not c:continue
   kw=' '.join(w for w,_ in c.most_common(45))
   short=' '.join(w for w,_ in c.most_common(12))
   chunks.append([start,short,kw])
  f=root/(id+'.json')
  m=json.loads(f.read_text()) if f.exists() else {'title':vm[id].get('title') or 'TDS course video','chapters':[],'duration':0}
  m['caption_segments']=chunks
  f.write_text(json.dumps(m,ensure_ascii=False),encoding='utf8')
  n+=1;print(id,len(chunks),'derived caption segments')
 print('Imported',n,'videos')
if __name__=='__main__':main()

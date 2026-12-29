"""Build a compact, partitioned, original search index. Source FAQs are MIT licensed."""
from __future__ import annotations
import argparse, collections, gzip, json, math, re, pathlib, shutil
from refresh import read_source,identify,plain
from search_common import tokens,keys,bucket
ROOT=pathlib.Path(__file__).resolve().parent
NPOST=20; NDOC=8
GENERIC=set("introduction overview closing questions answers break session discussion recap summary welcome conclusion demo demonstration review".split())
def save(p,x):
 p.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')),encoding='utf8')
def timestamp(s):
 a=[int(n) for n in s.split(':')]
 v=0
 for n in a:v=v*60+n
 return v
def faq_parts(txt):
 # Covers the official FAQ format. Q&A sections preserve source order.
 parts=[]
 rx=re.compile(r'(?im)^\s*\*\*Q\s*\d*\s*[:.)]\s*(.+?)(?:\*\*|$)')
 matches=list(rx.finditer(txt))
 for i,m in enumerate(matches):
  raw=txt[m.start():matches[i+1].start() if i+1<len(matches) else len(txt)]
  q=plain(m.group(1))[:280]
  if not q:continue
  times=re.findall(r'\((\d{1,2}:\d{2}(?::\d{2})?)\)',raw)
  parts.append((q,plain(raw)[:1300],timestamp(times[0]) if times else None))
 return parts
def distinct_words(s,limit=80):
 return " ".join(dict.fromkeys(tokens(s)))[:1000]
def chapter_match(label,faq):
 l=set(keys(label));q=set(keys(faq[0]));a=set(keys(faq[1]))
 l-=GENERIC
 if not l:return 0
 return (2*len(l&q)+.7*len(l&a))/(max(1,len(l))**.55)
def build(files,manifest,metadata,out):
 records=[];stats=collections.Counter()
 def record(id,t,title,label,kind,context="",support="",dur=0):
  if not title or not re.fullmatch(r'[\w-]{11}',id):return
  if t<0 or (dur and t>dur):return
  records.append([id,int(t),title[:165],label[:200],kind,context[:360],support[:600],int(dur)])
  stats[kind]+=1
 for id,r in manifest.items():
  v=metadata.get(id,{})
  title=v.get("title") or r.get("title") or ""
  if not title:
   # Prefer the alt text of the actual embedded video, followed by its nearest course topic.
   for path in r.get("sources",[]):
    txt=files.get(path,"")
    for line in txt.splitlines():
     if id not in line:continue
     alt=re.search(r"!\[([^\]]+)\]",line)
     if alt and len(alt.group(1))>4 and alt.group(1).lower() not in ("video","youtube","youtube video","image"):
      title=plain(alt.group(1));break
    if title:break
   if not title:
    for path in r.get("sources",[]):
     txt=files.get(path,"")
     title=next((plain(line) for line in txt.splitlines() if line.startswith("# ")), "")
     if title and title not in ("Live Sessions","Archive"):break
   if not title:title=next((x for x in r.get("context",[]) if len(x)>6),"")
  duration=int(v.get("duration") or 0)
  if not title or title.lower() in ("video","youtube","faq"):continue
  # For each explicitly referenced subject page use only the page heading, not unrelated code or neighboring videos.
  context=[]; topic_words=[]
  for src in r.get("sources",[]):
   if src.startswith("live-sessions/") or src=="topics/live-sessions.md" or src.startswith("http"):continue
   txt=files.get(src,"")
   heading=next((plain(line) for line in txt.splitlines() if line.startswith("# ")), "")
   if heading and len(heading)<140:context.append(heading)
   # A single embedded video on a dedicated course page can inherit the
   # page's subject headings and a concise bag of keywords as search context.
   from refresh import PAT
   page_ids=set(PAT.findall(txt))
   if len(page_ids)==1:
    subheadings=" ".join(plain(line) for line in txt.splitlines() if re.match(r"^#{2,4} ",line))
    topic_words.append(distinct_words(subheadings+" "+plain(txt[:2500])))
  context=" ".join(dict.fromkeys(context))[:360]
  topic_support=" ".join(dict.fromkeys(topic_words))[:600]
  faq=[]
  for path in r.get("sources",[]):
   if path.startswith("live-sessions/"):faq+=faq_parts(files.get(path,""))
  chapters=v.get("chapters",[])
  # Specific title or course topic: the beginning is a title-only candidate, not a transcript-verified hit.
  if not chapters or (chapters and chapters[0][0]>150):
   record(id,0,title,title,"title",context,topic_support,duration)
  if chapters:
   for t,label in chapters:
    ranked=sorted([(chapter_match(label,f),i,f) for i,f in enumerate(faq)],reverse=True)
    support=" ".join(distinct_words(f[1]) for score,_,f in ranked[:2] if score>=1.5)
    record(id,t,title,label,"chapter",context,support,duration)
  for question,body,t in faq:
   if t is not None:record(id,t,title,question,"faq-timestamp",context,distinct_words(body,75),duration)
  # Caption data collected from accessible public tracks, if supplied as timed segments.
  for chunk in v.get("caption_segments",[]):
   if len(chunk)>=3:
    t,short,kw=chunk
    record(id,t,title,short,"caption",context,kw,duration)
 # Dedupe identical timestamp+segment.
 unique=[];seen=set()
 for r in records:
  k=(r[0],r[1],r[3].lower())
  if k not in seen:unique.append(r);seen.add(k)
 records=unique
 # Field-weighted postings. Each posting stores the doc's weighted, capped frequency.
 ix=collections.defaultdict(list)
 for i,r in enumerate(records):
  id,t,title,label,kind,context,support,dur=r
  weights=collections.defaultdict(int)
  fields=[(label,7),(title,2 if kind!='title' else 1),(context,2),(support,2)]
  for text,w in fields:
   for word,count in collections.Counter(keys(text)).items():
    weights[word]+=w*min(2,count)
  for w,score in weights.items():
   ix[w].append([i,min(score,21)])
 out.mkdir(parents=True,exist_ok=True)
 posts=[{} for _ in range(NPOST)]
 for word,items in ix.items():posts[bucket(word,NPOST)][word]=items
 for i,p in enumerate(posts):save(out/f'p{i:02d}.json',p)
 docs=[{} for _ in range(NDOC)]
 for i,r in enumerate(records):docs[i%NDOC][str(i)]=r
 for i,d in enumerate(docs):save(out/f'd{i:02d}.json',d)
 save(out/'stats.json',{"documents":len(records),"videos":len(set(r[0] for r in records)),"source_counts":dict(collections.Counter(r[4] for r in records)),"postings_shards":NPOST,"docs_shards":NDOC})
 # Plain text fallback: short searchable chapter labels and explicit source types, not entire transcripts.
 with (out/'catalog.tsv').open('w',encoding='utf8') as f:
  for r in records:
   id,t,title,label,kind,context,support,dur=r
   f.write(f"{id}\t{t}\t{kind}\t{title}\t{label}\n".replace("\r"," "))
 print(json.dumps({"records":len(records),"videos":len(set(r[0] for r in records)), "source_kinds":dict(collections.Counter(r[4] for r in records)),"with_metadata":len(metadata)},indent=2))
 return records
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--source-dir");ap.add_argument("--cache",required=True);ap.add_argument("--out",default=str(ROOT/'index'))
 a=ap.parse_args();files=read_source(a.source_dir);cache=pathlib.Path(a.cache)
 manifest=json.loads((cache/'video_manifest.json').read_text())
 metadata={p.stem:json.loads(p.read_text()) for p in cache.glob('*.json') if p.name!='video_manifest.json'}
 build(files,manifest,metadata,pathlib.Path(a.out))
 # Small maintenance snapshot with no unabridged video descriptions/transcripts.
 clean={id:{k:v for k,v in m.items() if k!='description'} for id,m in metadata.items()}
 with gzip.open(ROOT/'metadata-cache.json.gz','wt',encoding='utf8') as f:json.dump(clean,f,ensure_ascii=False,separators=(',',':'))
 with gzip.open(ROOT/'video-manifest.json.gz','wt',encoding='utf8') as f:json.dump(manifest,f,ensure_ascii=False,separators=(',',':'))
if __name__=='__main__':main()

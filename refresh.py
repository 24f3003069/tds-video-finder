"""Build an index from the official TDS material and available YouTube metadata.
This is an offline maintenance command, never invoked by the question-answering agent.
"""
from __future__ import annotations
import collections, concurrent.futures as cf, gzip, hashlib, html, io, json, math, os, re, sys, time, urllib.request, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
UPSTREAM="https://codeload.github.com/sanand0/tools-in-data-science-public/zip/refs/heads/main"
PAT=re.compile(r"(?:youtu\.be/|youtube(?:-nocookie)?\.com/(?:watch\?v=|embed/|shorts/)|(?:img|i)\.youtube\.com/vi(?:_webp)?/)([\w-]{11})")
ID=re.compile(r"^[\w-]{11}$")
CHAPTER=re.compile(r"^\s*[-•*]?\s*\[?(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\]?\s*[-–—:]?\s+(.+?)\s*$")
UA="Mozilla/5.0 (compatible; TDSLectureIndex/1.0; educational research)"
def get(url, timeout=20):
 req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept-Language":"en-US,en;q=0.9"})
 with urllib.request.urlopen(req,timeout=timeout) as r:
  return r.read()
def jd(text,pat):
 m=re.search(pat,text)
 if not m:return None
 try:return json.JSONDecoder().raw_decode(text[m.end():])[0]
 except ValueError:return None
def read_source(path=None):
 if path:
  base=Path(path)
  return {str(p.relative_to(base)):p.read_text(errors='replace') for p in base.rglob("*.md")}
 z=zipfile.ZipFile(io.BytesIO(get(UPSTREAM,60)))
 return {n.split("/",1)[1]:z.read(n).decode("utf8","replace") for n in z.namelist() if n.endswith(".md")}
def plain(s):
 s=re.sub(r"!?\[([^\]]*)\]\([^)]+\)",r"\1",s)
 s=re.sub(r"https?://\S+"," ",s)
 s=re.sub(r"[`*_#<>]"," ",s)
 return " ".join(html.unescape(s).split())
def identify(files):
 result={}
 for path,txt in files.items():
  if path.startswith(("prompts/","hugo/")): continue
  for m in PAT.finditer(txt):
   id=m.group(1); pos=m.start()
   line=txt[txt.rfind("\n",0,pos)+1:txt.find("\n",pos) if txt.find("\n",pos)>=0 else len(txt)]
   title=plain(line)
   heading=next((plain(l) for l in txt.splitlines() if l.startswith("# ")), "")
   r=result.setdefault(id,{"sources":set(),"context":set(),"title":"","live":False})
   r["sources"].add(path)
   if heading and len(heading)<150: r["context"].add(heading)
   if len(title)<250 and title: r["context"].add(title)
   if path.startswith("live-sessions/") or path=="topics/live-sessions.md":
    r["live"]=True
    if path=="topics/live-sessions.md":
     r["title"]=plain(line.split("|")[-1])
  if path.startswith("live-sessions/"):
   id=Path(path).stem[9:]
   if ID.fullmatch(id):
    r=result.setdefault(id,{"sources":set(),"context":set(),"title":"","live":True})
    r["sources"].add(path);r["live"]=True
 return result
def playlist(url):
 try:
  data=get(url,30).decode("utf8","replace")
  initial=jd(data,r"(?:var\s+)?ytInitialData\s*=\s*")
  out={}
  def walk(x):
   if isinstance(x,dict):
    for tag in ("playlistVideoRenderer","gridVideoRenderer","videoRenderer","lockupViewModel"):
     v=x.get(tag)
     if isinstance(v,dict):
      id=v.get("videoId") or v.get("contentId")
      t=v.get("title",{})
      title=t.get("simpleText","") if isinstance(t,dict) else ""
      if isinstance(t,dict) and t.get("runs"):title="".join(r.get("text","") for r in t["runs"])
      if id and ID.fullmatch(id) and id not in out: out[id]=title
    for v in x.values():walk(v)
   elif isinstance(x,list):
    for v in x:walk(v)
  if initial:walk(initial)
  print("playlist",url,len(out),flush=True)
  return out
 except Exception as e:
  print("playlist unavailable",url,type(e).__name__,flush=True)
  return {}
def watch(id):
 try:
  h=get("https://www.youtube.com/watch?v="+id,22).decode("utf8","replace")
  p=jd(h,r"(?:var\s+)?ytInitialPlayerResponse\s*=\s*") or {}
  v=p.get("videoDetails",{})
  if not v.get("title"):return None
  d=v.get("shortDescription","");length=int(v.get("lengthSeconds") or 0)
  chapters=[]
  for l in d.splitlines():
   m=CHAPTER.match(l)
   if m:
    a,b,c,title=m.groups();t=int(a or 0)*3600+int(b)*60+int(c)
    if t<=length and len(title)>2 and not title.startswith("IST"):chapters.append([t,plain(title)[:240]])
  # Publicly displayed chapter markers in the watch page.
  if not chapters:
   initial=jd(h,r"(?:var\s+)?ytInitialData\s*=\s*") or {}
   def walk(x):
    if isinstance(x,dict):
     z=x.get("chapterRenderer")
     if isinstance(z,dict):
      title=z.get("title",{}).get("simpleText","")
      if not title:title="".join(r.get("text","") for r in z.get("title",{}).get("runs",[]))
      t=int(z.get("timeRangeStartMillis",0))//1000
      if title and 0<=t<=length:chapters.append([t,plain(title)[:240]])
     for y in x.values():walk(y)
    elif isinstance(x,list):
     for y in x:walk(y)
   walk(initial)
  return {"title":v["title"],"duration":length,"author":v.get("author",""),"chapters":sorted({(t,tx) for t,tx in chapters}),"description":d[:10000]}
 except Exception as e:return None
def collect(videos, cache, workers=7, limit=None):
 cache.mkdir(parents=True,exist_ok=True)
 snapshot=ROOT/"metadata-cache.json.gz"
 if snapshot.exists():
  with gzip.open(snapshot,"rt",encoding="utf8") as f:old=json.load(f)
  for id,v in old.items():
   if id in videos and not (cache/(id+".json")).exists():
    (cache/(id+".json")).write_text(json.dumps(v,ensure_ascii=False))
 todo=[id for id in videos if not (cache/(id+".json")).exists()]
 if limit:todo=todo[:limit]
 print("videos",len(videos),"cached",len(videos)-len(todo),"fetching",len(todo),flush=True)
 done=0;ok=0
 with cf.ThreadPoolExecutor(max_workers=workers) as pool:
  for offset in range(0,len(todo),workers):
   batch=todo[offset:offset+workers]
   results=list(pool.map(watch,batch))
   for id,v in zip(batch,results):
    done+=1
    if v:
     (cache/(id+".json")).write_text(json.dumps(v,ensure_ascii=False));ok+=1
   print("metadata",done,"/",len(todo),"success",ok,flush=True)
   if all(v is None for v in results):
    print("Stopping on a batch of unavailable videos; keep previous cache and try another day.",flush=True)
    break
   time.sleep(.8)
 return {p.stem:json.loads(p.read_text()) for p in cache.glob("*.json") if p.stem in videos}
def main():
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument("--source-dir");ap.add_argument("--cache",default=str(ROOT/"metadata-cache"));ap.add_argument("--skip-fetch",action="store_true");ap.add_argument("--workers",type=int,default=3);ap.add_argument("--limit",type=int);ap.add_argument("--skip-playlists",action="store_true")
 args=ap.parse_args();files=read_source(args.source_dir);videos=identify(files)
 if not args.skip_playlists:
  urls=["https://www.youtube.com/@se-lr5ff/videos","https://www.youtube.com/@se-lr5ff/streams","https://www.youtube.com/playlist?list=PLZ2ps__7DhBZJ2q_hd8ZbDRgOJlB0CZLw","https://www.youtube.com/playlist?list=PL_h5u1jMeBCl1BquBhgunA4t08XAxsA-C"]
  with cf.ThreadPoolExecutor(max_workers=4) as pool:
   for url,items in zip(urls,pool.map(playlist,urls)):
    for id,t in items.items():
     r=videos.setdefault(id,{"sources":set(),"context":set(),"title":"","live":("se-lr5ff" in url or "h5u" in url)})
     r["sources"].add(url)
     if not r["title"]:r["title"]=t
 # Important live videos and recent course materials first.
 videos=dict(sorted(videos.items(),key=lambda kv:(not kv[1]["live"],not any(x.startswith("2026-09") for x in kv[1]["sources"]),kv[0])))
 Path(str(args.cache)).mkdir(parents=True,exist_ok=True)
 previous=ROOT/"video-manifest.json.gz"
 if previous.exists():
  with gzip.open(previous,"rt",encoding="utf8") as f:old=json.load(f)
  for id,r in old.items():
   v=videos.setdefault(id,{"sources":set(),"context":set(),"title":"","live":r.get("live",False)})
   v["sources"].update(r["sources"]);v["context"].update(r["context"])
   if not v["title"]:v["title"]=r.get("title","")
 vm={k:{**v,"sources":sorted(v["sources"]),"context":sorted(v["context"])} for k,v in videos.items()}
 (Path(args.cache)/"video_manifest.json").write_text(json.dumps(vm,ensure_ascii=False))
 if args.skip_fetch:return
 collect(videos,Path(args.cache),args.workers,args.limit)
if __name__=="__main__":main()

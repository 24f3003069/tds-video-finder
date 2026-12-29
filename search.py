"""Shared token normalization; no dependencies."""
import re, hashlib
STOP=set("""a an the to of and or in is are was were be been being for from with into on at by as it this that these those can could would should will do does did have has had i me my we our you your they their he she what which where when how why who whom please show tell explain example question doubt video lecture class session tutorial part find teach learn know want using use used about demonstrate discuss help need there some any more much many then than if not so just also actually first second third time course tds tools data science madras iitm student students sir""".split())
AKA={
 'gcp':['google','cloud','run','appengine'],'app':['application','webapp','service'],'application':['app','webapp','service'], 'aws':['amazon','cloud','ec2','lambda'],
 'gcloud':['google','cloud','gcp'], 'github':['git','actions','repository'],
 'postgresql':['postgres','sql'], 'postgres':['postgresql','sql'], 'sqlite':['sql','database'],
 'deployment':['deploy','hosting','publish'], 'deploy':['deployment','host','hosting','publish'],
 'container':['docker','image'], 'docker':['container','dockerfile','compose'],
 'deployment':['deploy','hosting','publish'], 'host':['deploy','hosting'],
 'scrape':['scraping','crawler','scraper','beautifulsoup','playwright'],
 'scraping':['scrape','scraper','web'], 'api':['endpoint','http','request','rest'],
 'embeddings':['embedding','vector','similarity'], 'embedding':['embeddings','vector','semantic'],
 'rag':['retrieval','augmented','generation','embedding'], 'llm':['language','model'],
 'pca':['principal','component','analysis'], 'svd':['singular','value','decomposition'],
 'regex':['regular','expression','pattern','regexp'], 'regexp':['regex','regular','expression'],
 'git':['github','commit','repository','branch'], 'repo':['repository','github'],
 'pandas':['dataframe','csv','dataframes'], 'dataframe':['pandas','dataframes'],
 'excel':['spreadsheet','formula'], 'oauth':['authentication','authorization','token','google'],
 'jwt':['token','authentication'], 'fastapi':['api','endpoint','uvicorn'],
 'mapping':['map','geospatial','gis'], 'geojson':['geospatial','map'],
 'similarity':['cosine','distance'], 'clustering':['cluster','kmeans','k-means'],
 'kmeans':['k-means','cluster','clustering'], 'visualization':['chart','plot','graph','visualisation'],
 'visualisation':['visualization','chart','plot'], 'bash':['shell','linux','terminal'],
 'command':['shell','terminal'], 'environment':['env','variable'], 'env':['environment','variable'],
 'transcript':['subtitle','caption','transcription'], 'caption':['subtitle','transcript'],
 'youtube':['video','subtitle','transcript'], 'ocr':['image','text','tesseract'],
 'pdf':['document','pdfplumber','pymupdf'], 'prompt':['prompting','instruction'],
 'prompting':['prompt','instruction'], 'vercel':['deploy','hosting','serverless'],
 'cloudflare':['worker','workers','deploy'], 'worker':['workers','cloudflare'],
 'ngrok':['tunnel','localhost'], 'json':['structured','object'], 'csv':['tabular','pandas'],
 'validation':['validate','testing'], 'evaluate':['evaluation','evals','metrics'],
 'evals':['evaluation','evaluate'], 'ci':['github','actions','pipeline'],
 'cd':['deployment','pipeline'], 'uv':['python','dependency','package','venv'],
 'venv':['virtual','environment','python'], 'mcp':['model','context','protocol'],
 'toolcalling':['function','calling','tool'], 'functions':['function','calling'],
 'http':['request','response','api'], 'curl':['http','request','api'], 'discourse':['forum','api','scraping'],
 'linear':['regression','model'], 'regression':['linear','prediction','model'],
 'geospatial':['map','geojson','gis'], 'sankey':['diagram','visualization'],
 'sentiment':['classification','emotion','polarity'], 'correlation':['pearson','relationship'],
 'githubactions':['github','actions','workflow'], 'base64':['encoding','decode'],
 'jupyter':['notebook','colab'], 'colab':['notebook','jupyter']
}
def stem(t):
 # Only conservative plurals and common verb forms; preserve technology names.
 if t.endswith('ies') and len(t)>5:return t[:-3]+'y'
 if t.endswith('ing') and len(t)>6 and t[:-3] not in ('str','embedd'): 
  b=t[:-3]
  return b if not b.endswith('pp') else b[:-1]
 if t.endswith('ed') and len(t)>5:return t[:-2]
 if t.endswith('s') and len(t)>4 and not t.endswith(('ss','is','us','ous')):return t[:-1]
 return t
def tokens(s):
 r=[]
 for t in re.findall(r"[A-Za-z][A-Za-z0-9_+.#-]*|\d{2,}",s.lower()):
  t=t.strip('.#-_')
  if not t or t in STOP or not any(c.isalpha() for c in t):continue
  r.append(t)
  if '-' in t or '_' in t or '.' in t:
   r.extend(x for x in re.split(r'[-_.]',t) if len(x)>1 and x not in STOP)
 return r
def keys(s):
 ks=[]
 for t in tokens(s):
  ks.append(t)
  q=stem(t)
  if q!=t and q not in STOP:ks.append(q)
 return ks
def bucket(key,n=20):
 return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4],'big')%n
def query_terms(question):
 words=list(dict.fromkeys(tokens(question)))[:16]
 weights={}
 for w in words:
  weights[w]=max(weights.get(w,0),1.0)
  s=stem(w)
  if s!=w:weights[s]=max(weights.get(s,0),.8)
  for extra in AKA.get(w,[]):
   if extra not in STOP:weights[extra]=max(weights.get(extra,0),.26)
 # multiword technical phrases
 low=question.lower()
 for phrase,alternatives in [
  ('google cloud',['gcp','gcloud','cloud','run']),
  ('github actions',['ci','workflow','githubactions']),
  ('regular expression',['regex','regexp']),
  ('model context protocol',['mcp']),
  ('large language model',['llm']),
  ('retrieval augmented generation',['rag']),
  ('function calling',['toolcalling','function','calling']),
  ('virtual environment',['venv','uv','environment'])]:
  if phrase in low:
   for t in alternatives:weights[t]=max(weights.get(t,0),.65)
 return weights,words

# --- Self-contained search program, read-only HTTP GETs, no AI/API key required. ---
import argparse, collections, concurrent.futures as cf, json, math, pathlib, sys, urllib.request
DEFAULT_BASE="https://raw.githubusercontent.com/24f3003069/tds-video-finder/main/index/"
def fetch(base,name):
 if base.startswith(('http://','https://')):
  req=urllib.request.Request(base.rstrip('/')+'/'+name,headers={'User-Agent':'TDS-Video-Finder/1.0'})
  with urllib.request.urlopen(req,timeout=9) as r:return json.load(r)
 return json.loads((pathlib.Path(base)/name).read_text())
def parallel_files(base,names):
 with cf.ThreadPoolExecutor(max_workers=min(8,max(1,len(names)))) as pool:
  results={}
  fs={pool.submit(fetch,base,name):name for name in names}
  for f in cf.as_completed(fs):
   try:results[fs[f]]=f.result()
   except Exception as e:print(f"fetch failed {fs[f]}: {type(e).__name__}",file=sys.stderr)
  return results
def find(question,base=DEFAULT_BASE,top=5,explain=False):
 terms,original=query_terms(question)
 if not terms:return [],[]
 stat=fetch(base,'stats.json');N=stat['documents'];npost=stat['postings_shards'];ndoc=stat['docs_shards']
 names={f'p{bucket(t,npost):02d}.json' for t in terms}
 shards=parallel_files(base,names)
 scores=collections.defaultdict(float);matched=collections.defaultdict(set)
 idf={}
 for t,w in terms.items():
  arr=shards.get(f'p{bucket(t,npost):02d}.json',{}).get(t,[])
  if not arr:continue
  # Term frequency saturation, corpus-document-frequency weighted.
  IDF=math.log(1+(N-len(arr)+.5)/(len(arr)+.5))
  idf[t]=IDF
  for i,f in arr:
   scores[i]+=w*IDF*(f/(f+4))*2
   if t in original:matched[i].add(t)
 ranked=sorted(scores,key=lambda i:scores[i]+.8*len(matched[i]),reverse=True)[:70]
 if not ranked:return [],[]
 docs=parallel_files(base,{f'd{i%ndoc:02d}.json' for i in ranked})
 rerank=[]
 for i in ranked:
  r=docs.get(f'd{i%ndoc:02d}.json',{}).get(str(i))
  if not r:continue
  vid,t,title,label,kind,ctx,kw,duration=r
  labels=set(keys(label));titles=set(keys(title));contexts=set(keys(ctx));supports=set(keys(kw))
  main=set(original)
  exact_label=sum(math.sqrt(max(.5,idf.get(w,1))) for w in original if w in labels or stem(w) in labels)
  exact_title=sum(math.sqrt(max(.5,idf.get(w,1))) for w in original if w in titles or stem(w) in titles)
  direct=len(main&(labels|titles|contexts|supports))
  score=scores[i]+1.45*exact_label+.75*exact_title+.3*direct
  # A query about an action plus a service must match both where possible.
  vocab=labels|titles|contexts|supports
  intent_groups={
   "deploy":{"deploy","deployment","deployed","hosting","host","publish","serverless"},
   "scrape":{"scrape","scraping","scraper","crawler","crawl","extract"},
   "install":{"install","installation","setup","configure","configuration"},
   "calculate":{"calculate","calculation","compute","computation","formula"},
   "train":{"train","training","fit","fitting","model"},
   "visualize":{"visualize","visualization","chart","plot","graph"},
   "authenticate":{"authentication","authenticate","oauth","login","token"},
   "extract":{"extract","extraction","parse","parsing","scrape"}
  }
  for verb,alternatives in intent_groups.items():
   if verb in main and not vocab&alternatives:score*=.67
  # Do not mistake a provider mentioned in a channel name for a matching subject.
  if 'google cloud' in question.lower():
   if 'cloud' not in vocab and 'gcp' not in vocab:score*=.72
   if 'deploy' in main and not vocab&intent_groups['deploy']:score*=.65
  # Bonus for meaningful adjacent phrase matches in chapter titles.
  norm_label=" ".join(tokens(label));norm_title=" ".join(tokens(title))
  for a,b in zip(original,original[1:]):
   phrase=a+" "+b
   if phrase in norm_label:score+=1.1
   elif phrase in norm_title:score+=.6
  if kind in ('chapter','caption','faq-timestamp'):score*=1.08
  # Title-only candidates can be useful for tightly focused short tutorial videos.
  if kind=='title':
   score*=.82 if duration and duration<=900 else .68
  if label.lower().strip() in ('intro','introduction','discussion','questions and answers','q&a','conclusion','break'):
   score*=.72
  rerank.append((score,r))
 rerank.sort(key=lambda x:x[0],reverse=True)
 # Favor independently relevant videos. Allow a second moment when it is unusually useful
 # and not just another timestamp for essentially the same scene.
 chosen=[];seen_vid=collections.Counter();seen_link=set()
 for score,r in rerank:
  vid,t,*_=r
  if (vid,t) in seen_link or seen_vid[vid]:continue
  chosen.append((score,r));seen_vid[vid]+=1;seen_link.add((vid,t))
  if len(chosen)>=top:break
 # If the query is rare, additional actual chapters can be helpful.
 if len(chosen)<top:
  for score,r in rerank:
   vid,t,*_=r
   if (vid,t) in seen_link or any(z[1][0]==vid and abs(z[1][1]-t)<150 for z in chosen):continue
   chosen.append((score,r));seen_link.add((vid,t))
   if len(chosen)>=top:break
 links=[f"https://www.youtube.com/watch?v={r[0]}&t={r[1]}s" for _,r in chosen[:top]]
 if explain:
  for score,r in chosen:print(f"{score:7.2f} | {r[0]} {r[1]:5d}s | {r[4]} | {r[3]} | {r[2]}",file=sys.stderr)
 return links,chosen
def main():
 ap=argparse.ArgumentParser();ap.add_argument('question',nargs='*');ap.add_argument('--base',default=DEFAULT_BASE);ap.add_argument('--explain',action='store_true')
 a=ap.parse_args();question=' '.join(a.question) if a.question else sys.stdin.read().strip()
 try:links,_=find(question,a.base,5,a.explain)
 except Exception as e:
  print(type(e).__name__+': '+str(e),file=sys.stderr);links=[]
 print(json.dumps({'question':question,'links':links},ensure_ascii=False))
if __name__=='__main__':main()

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

"""Locate chosen IDs in a sorted public archive using paged reads.
No expensive server-side dataset index required; cache all results locally.
"""
import json,urllib.request,urllib.parse,urllib.error,time,threading,subprocess,bisect
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
BASE=Path(__file__).resolve().parents[1];CACHE=BASE/'tools/archive-pages';CACHE.mkdir(exist_ok=True)
choices=json.loads((BASE/'tools/artic-selection.json').read_text(encoding='utf-8'))
targets=sorted({x for xs in choices.values() for x in xs}); found={}
request_lock=threading.Lock()
def page(n):
 path=CACHE/f'{n}.json'
 if path.exists(): return json.loads(path.read_text(encoding='utf-8'))
 params={'dataset':'links-ads/artic-dataset','config':'default','split':'train','offset':n*100,'length':100}
 url='https://datasets-server.huggingface.co/rows?'+urllib.parse.urlencode(params)
 for attempt in range(8):
  try:
   with request_lock:
    time.sleep(3)
    temporary=CACHE/f'{n}.download'
    run=subprocess.run(['curl.exe','--silent','--show-error','--max-time','15','-o',str(temporary),'-w','%{http_code}',url],capture_output=True,text=True)
    status=run.stdout.strip()
    if status=='429':
     print('Archive rate limit; wait 60 seconds',flush=True);time.sleep(60);continue
    if run.returncode or status!='200':
     print('Reading smaller slices for page',n,flush=True)
     result={'rows':[]}
     for part in range(4):
      sliced=dict(params,offset=n*100+part*25,length=25)
      parturl='https://datasets-server.huggingface.co/rows?'+urllib.parse.urlencode(sliced)
      time.sleep(3)
      partfile=CACHE/f'{n}-{part}.download'
      sub=subprocess.run(['curl.exe','--silent','--show-error','--max-time','20','-o',str(partfile),'-w','%{http_code}',parturl],capture_output=True,text=True)
      if sub.returncode or sub.stdout.strip()!='200':raise ValueError('Slice response '+sub.stdout)
      result['rows'].extend(json.loads(partfile.read_text(encoding='utf-8'))['rows'])
    else:result=json.loads(temporary.read_text(encoding='utf-8'))
   if 'rows' not in result:raise ValueError(result)
   path.write_text(json.dumps(result),encoding='utf-8');return result
  except urllib.error.HTTPError as e:
   if e.code==429:
    delay=int(e.headers.get('Retry-After','60'))
    print('Archive rate limit; waiting',delay,'seconds',flush=True);time.sleep(delay)
   elif attempt==7:raise
   else:time.sleep(5)
  except Exception:
   if attempt==7:raise
   time.sleep(5)
pending=[(0,640,targets)]; count=0
def guess(lo,hi,ids):
 known=sorted({(r['row']['id'],r['row_idx']) for f in CACHE.glob('*.json') for r in json.loads(f.read_text(encoding='utf-8'))['rows']})
 target=ids[len(ids)//2]
 where=bisect.bisect_left([x[0] for x in known],target)
 if 0<where<len(known):
  a,b=known[where-1],known[where]
  position=a[1]+(target-a[0])/(b[0]-a[0])*(b[1]-a[1]) if b[0]!=a[0] else b[1]
  return max(lo,min(hi,int(position)//100))
 return (lo+hi)//2
with ThreadPoolExecutor(max_workers=1) as executor:
 while pending:
  jobs=[(guess(lo,hi,ids),lo,hi,ids) for lo,hi,ids in pending];pending=[]
  results=list(executor.map(page,[j[0] for j in jobs]))
  for (n,lo,hi,ids),data in zip(jobs,results):
   rows=data['rows']; values=[r['row']['id'] for r in rows]
   assert values==sorted(values),'Archive not sorted'
   count+=1
   lower=[];upper=[]
   for ident in ids:
    matches=[r for r in rows if r['row']['id']==ident]
    if matches:found[str(ident)]=matches[0]
    elif ident<values[0]:lower.append(ident)
    elif ident>values[-1]:upper.append(ident)
    else:raise ValueError(f'ID {ident} missing from archive')
   if lower:
    if lo>n-1:raise ValueError(f'Missing {lower}')
    pending.append((lo,n-1,lower))
   if upper:
    if n+1>hi:raise ValueError(f'Missing {upper}')
    pending.append((n+1,hi,upper))
  (BASE/'tools/archive-selected.json').write_text(json.dumps(found),encoding='utf-8')
  print(f'Located {len(found)}/50; {count} pages examined; {len(pending)} ranges left',flush=True)
assert len(found)==50

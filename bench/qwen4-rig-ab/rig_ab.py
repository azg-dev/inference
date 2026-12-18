#!/usr/bin/env python3
"""Loopback-only Strata rig trial; Python 3.10+, no third-party packages."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import http.client
import json
import math
from pathlib import Path
import random
import statistics
import threading
import time

MODEL = 'qwen4-rig-ab'
PORT = 18093
BASE = '3f72fa282604d2405e00a73c928c5076bc0c0df0'
PATCH = '144fe4fa18dbb5e2b9182bb8b765f8ad4a48692eeb532076c930bc30e3aff51a'
REV = '38e9fe264223145a2c0b52e77d569da0a1161e9f'
INPUTS = {
 'Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf':'6c9edd5ee7913f23bb57160408b0f9c7acf9d92354b84dcaba7bdbc0a0e5b033',
 'ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf':'537fac733dd303202d4d13e517fd27eb0726b4e6452a45ae6540fa5db067ba0e',
}

def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(8*1024**2), b''):
            h.update(block)
    return h.hexdigest()

def dumps(data):
    return json.dumps(data, sort_keys=True, separators=(',',':'))

def digest(data):
    return hashlib.sha256(dumps(data).encode()).hexdigest()

def write(path, data):
    with open(path, 'x') as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write('\n')

def prepare(a):
    model = Path(a.originals).resolve(strict=True)
    for name, expected in INPUTS.items():
        if file_hash(model/name) != expected:
            raise ValueError('incorrect published model bytes: '+name)
    art = Path(a.prepared).resolve(strict=True)
    outputs = ['trunk.gguf','expert-profile.bin']
    outputs += [str(p.relative_to(art)) for p in sorted((art/'pack').rglob('*')) if p.is_file()]
    if len(outputs) <= 2 or not (art/'pack/tokenizer').is_dir():
        raise ValueError('prepared pack/tokenizer missing')
    write(a.output, {'revision':REV, 'originals':INPUTS, 'prepared':{k:file_hash(art/k) for k in outputs}})

def config(a):
    ids = list(map(int,a.gpus.split(',')))
    if any(i<0 for i in ids) or len(ids)!=len(set(ids)) or len(ids)!={'mi50':2,'5090':1}[a.rig]:
        raise ValueError('supply the verified GPU IDs for this rig')
    root = Path(a.prepared).resolve(strict=True)
    manifest = json.loads(Path(a.manifest).read_text())
    if manifest['revision'] != REV or manifest['originals'] != INPUTS:
        raise ValueError('model manifest revision mismatch')
    for k, expected in manifest['prepared'].items():
        if file_hash(root/k) != expected:
            raise ValueError('prepared bytes mismatch: '+k)
    ple = Path(a.ple).resolve(strict=True)
    if file_hash(ple) != INPUTS['ngram/Qwen4-35B-A3B-ngram-Q8_0.gguf']:
        raise ValueError('PLE SHA mismatch')
    exe = str(Path(a.binary).resolve(strict=True))
    cfg = {'exe':exe,'model_name':MODEL,'tokenizer':str(root/'pack/tokenizer'),
           'host':'127.0.0.1','port':PORT,'parallel':a.clients,'gpu':ids,
           'drafting':'off','mtp':False,'backend':'hip' if a.rig=='mi50' else 'cuda',
           'args':['--pack',str(root/'pack'),'--native',str(root/'trunk.gguf'),
                   '--native-dense-gguf',str(root/'trunk.gguf'),'--ple-gguf',str(ple),
                   '--expert-profile',str(root/'expert-profile.bin'),'--expert-cache','auto',
                   '--max-context',str(a.context),'--kv','int8','--prefill','2048','--no-prefill-borrow',
                   '--spec','0','--suffix-draft','0','--vram-reserve-mib','512']}
    if a.rig=='mi50':
        cfg['layer_split'] = 'auto'
        cfg['env']={'HSA_ENABLE_COREDUMP':'0','STRATA_NO_ARENA_THP':'1'}
    sidecar = {'arm':a.rig,'base':BASE,'patch_sha256':PATCH,'binary_sha256':file_hash(exe),
               'artifacts_sha256':digest(manifest),'source_revision':REV,'config_sha256':digest(cfg),
               'clients':a.clients,'context_cap':a.context,'kv':'int8','prefill':2048,'drafting':'off'}
    write(a.output,cfg)
    write(a.output+'.meta.json',sidecar)

def corpus(a):
    rng = random.Random(45723 + a.pair)
    prompts = []
    for i in range(8):
        lines = [f'Case {a.pair:04d}/{i+1:02d}. Read this synthetic monitoring log.']
        for j in range(a.lines):
            code = rng.randrange(10000000,100000000)
            lines.append(f'{j:04d} case {i+1:02d}: node {code} sent {rng.randrange(10,100)} events; status {rng.choice(["green","amber","red"])}.')
        lines.append('Write numbered verification steps for an operator, one per line. Be detailed and plan at least 150 steps. Do not summarise or stop early.')
        prompts.append('\n'.join(lines))
    write(a.output,{'version':1,'pair':a.pair,'lines':a.lines,'prompts':prompts})

def get(path, timeout=2):
    conn = http.client.HTTPConnection('127.0.0.1',PORT,timeout=timeout)
    try:
        conn.request('GET',path)
        r=conn.getresponse()
        if r.status!=200:
            raise ValueError(f'{path}: HTTP {r.status}')
        return json.load(r)
    finally:
        conn.close()

def stream(text, go, budget, timeout):
    request = {'model':MODEL,'messages':[{'role':'user','content':text}],
               'temperature':0,'top_p':1,'seed':42,'max_tokens':budget,'stream':True,
               'chat_template_kwargs':{'enable_thinking':False}}
    conn = http.client.HTTPConnection('127.0.0.1',PORT,timeout=timeout)
    go.wait(timeout=10)
    begin_mono = time.monotonic()
    begin_utc = time.time()
    first = None
    done = False
    timing = {}; usage = {}; finish = None; h = hashlib.sha256()
    try:
        conn.request('POST','/v1/chat/completions',dumps(request),{'Content-Type':'application/json'})
        r=conn.getresponse()
        if r.status!=200:
            raise ValueError(f'HTTP {r.status}')
        for line in r:
            if not line.startswith(b'data:'):
                continue
            value=line[5:].strip()
            if value==b'[DONE]':
                done=True; break
            msg=json.loads(value)
            if msg.get('error'):
                raise ValueError('SSE server error; inspect local server log')
            usage=msg.get('usage') or usage
            timing=msg.get('timings') or timing
            for ch in msg.get('choices',[]):
                d=ch.get('delta',{})
                fragment=(d.get('reasoning_content') or '')+(d.get('content') or '')
                if fragment:
                    first = first if first is not None else time.monotonic()
                    h.update(fragment.encode())
                finish=ch.get('finish_reason') or finish
        end_mono = time.monotonic()
        end_utc = time.time()
        if not done or first is None or not usage or not finish or usage['completion_tokens']<=0:
            raise ValueError('empty or incomplete token stream')
        n = usage['completion_tokens']
        return {'prompt_hash':digest(text),'output_sha256':h.hexdigest(),'prompt_tokens':usage['prompt_tokens'],
                'completion_tokens':n,'reused_tokens':(usage.get('prompt_tokens_details') or {}).get('cached_tokens'),
                'finish':finish,'ttft_s':first-begin_mono,'whole_request_tok_s':n/(end_mono-begin_mono),
                'engine_decode_tok_s':timing.get('predicted_per_second'),'engine_timings':timing,
                'start_mono':begin_mono,'end_mono':end_mono,'start_utc':begin_utc,'end_utc':end_utc}
    finally:
        conn.close()

def poll(path, stop):
    with open(path,'x') as f:
        while not stop.is_set():
            try:
                row={'utc':time.time(),'metrics':get('/metrics')}
            except (OSError, ValueError, http.client.HTTPException) as e:
                row={'utc':time.time(),'metrics_error':type(e).__name__}
            f.write(dumps(row)+'\n'); f.flush()
            stop.wait(1)

def trial(a):
    cfg=json.loads(Path(a.config).read_text())
    meta=json.loads(Path(a.config+'.meta.json').read_text())
    bank=json.loads(Path(a.prompts).read_text())
    n=meta['clients']
    prompts=bank['prompts'][:n]
    if digest(cfg)!=meta['config_sha256'] or len(set(prompts))!=n:
        raise ValueError('config changed or fewer than N distinct prompts')
    models=get('/v1/models',10)
    if MODEL not in [m['id'] for m in models['data']]:
        raise ValueError('wrong loopback model/server')
    stem=str(Path(a.output)); go=threading.Barrier(n); stop=threading.Event()
    with open(stem+'.json','x') as f:
        if Path(stem+'.metrics.jsonl').exists():
            raise FileExistsError(stem+'.metrics.jsonl')
        tracker=threading.Thread(target=poll,args=(stem+'.metrics.jsonl',stop),daemon=True)
        tracker.start()
        rows=[]
        try:
            with ThreadPoolExecutor(max_workers=n) as pool:
                jobs=[pool.submit(stream,p,go,a.output_tokens,a.timeout) for p in prompts]
                for i, j in enumerate(jobs):
                    try:
                        rows.append(j.result()|{'client':i+1})
                    except Exception as e:
                        rows.append({'client':i+1,'error':str(e)})
        finally:
            stop.set(); tracker.join()
        valid=[r for r in rows if 'error' not in r]
        meta.update(corpus_sha256=digest(bank),output_budget=a.output_tokens,pair=bank['pair'])
        data={'meta':meta,'requests':rows}
        if valid:
            start=min(r['start_utc'] for r in valid); end=max(r['end_utc'] for r in valid)
            rates=sorted(r['ttft_s'] for r in valid)
            window=max(r['end_mono'] for r in valid)-min(r['start_mono'] for r in valid)
            stats={'complete':len(valid),'window_start_utc':start,'window_end_utc':end,'window_s':window,
                   'aggregate_output_tok_s_including_prefill_and_queue':sum(r['completion_tokens'] for r in valid)/window,
                   'median_ttft_s':statistics.median(rates),'p95_ttft_s':rates[math.ceil(.95*len(rates))-1],
                   'wall_meter':None}
            if a.wall_csv:
                try:
                    stats['wall_meter']=power(a.wall_csv,start,end)
                except (OSError, ValueError) as e:
                    stats['wall_meter']={'invalid':str(e)}
            data['summary']=stats
        json.dump(data,f,indent=2); f.write('\n')
    return int(len(valid)!=n)

def power(path,t0,t1):
    with open(path,newline='') as f:
        rows=[(float(r['epoch_s']),float(r['watts'])) for r in csv.DictReader(f)]
    if len(rows)<2 or any(not math.isfinite(t) or not math.isfinite(w) or w<0 for t,w in rows):
        raise ValueError('invalid time/power rows')
    if any(a[0]>=b[0] for a,b in zip(rows,rows[1:])) or not rows[0][0]<=t0<t1<=rows[-1][0]:
        raise ValueError('timestamps must increase and bracket complete run')
    energy=peak=0.0
    for (x,u),(y,v) in zip(rows,rows[1:]):
        lo,hi=max(t0,x),min(t1,y)
        if hi<=lo:
            continue
        if y-x>5:
            raise ValueError('wall meter had a gap over five seconds')
        a=u+(v-u)*(lo-x)/(y-x); b=u+(v-u)*(hi-x)/(y-x)
        energy+=(a+b)/2*(hi-lo); peak=max(peak,a,b)
    return {'avg_watts':energy/(t1-t0),'peak_sample_watts':peak,'window_watt_hours':energy/3600}

def meter(a):
    summary = json.loads(Path(a.result).read_text())['summary']
    print(json.dumps(power(a.wall_csv,summary['window_start_utc'],summary['window_end_utc']),indent=2))

def compare(a):
    L,R=[json.loads(Path(p).read_text()) for p in (a.left,a.right)]
    fields=('base','patch_sha256','artifacts_sha256','source_revision','corpus_sha256','clients','context_cap','kv','prefill','drafting','output_budget','pair')
    for key in fields:
        if L['meta'][key]!=R['meta'][key]:
            raise ValueError('unmatched cell: '+key)
    if {r['meta']['arm'] for r in (L,R)}!={'mi50','5090'}:
        raise ValueError('comparison must contain one result from each rig')
    if not len(L['requests'])==len(R['requests'])==L['meta']['clients']:
        raise ValueError('wrong number of rows')
    differences=[]
    for l,r in zip(L['requests'],R['requests']):
        if 'error' in l or 'error' in r:
            raise ValueError('incomplete pair; keep the error with raw results')
        for key in ('client','prompt_hash','prompt_tokens','completion_tokens','finish'):
            if l[key]!=r[key]:
                differences.append((l['client'],key))
        if l['reused_tokens']!=0 or r['reused_tokens']!=0:
            differences.append((l['client'],'cold-cache proof missing or nonzero reuse'))
        if l['finish']!='length' or r['finish']!='length' or l['completion_tokens']!=L['meta']['output_budget'] or r['completion_tokens']!=R['meta']['output_budget']:
            differences.append((l['client'],'both streams must reach fixed budget'))
    result={'matched_cold_workload':not differences,'differences':differences,
            'runs':{v['meta']['arm']:v['summary'] for v in (L,R)},'compare_note':'Slot overlap and GPU-residency require metrics and log review, even for matched workloads.'}
    print(json.dumps(result,indent=2))
    return int(bool(differences))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='op',required=True)
    for name, fn, names in [('prepare',prepare,['originals','prepared','output']),('config',config,['prepared','manifest','ple','binary','output']),('corpus',corpus,['output']),('trial',trial,['config','prompts','output']),('meter',meter,['result','wall_csv']),('compare',compare,['left','right'])]:
        s=sub.add_parser(name); s.set_defaults(fn=fn)
        for x in names:
            s.add_argument(x)
        if name=='config':
            s.add_argument('--rig',choices=['mi50','5090'],required=True); s.add_argument('--gpus',required=True)
            s.add_argument('--clients',choices=[1,4,8],type=int,required=True); s.add_argument('--context',choices=[8192,16384,32768],type=int,default=16384)
        if name=='corpus':
            s.add_argument('--pair',type=int,required=True); s.add_argument('--lines',type=int,default=128)
        if name=='trial':
            s.add_argument('--wall-csv'); s.add_argument('--output-tokens',type=int,default=256); s.add_argument('--timeout',type=int,default=3600)
    a=p.parse_args()
    return a.fn(a)

if __name__=='__main__':
    raise SystemExit(main())

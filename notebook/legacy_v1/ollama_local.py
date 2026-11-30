"""Local-only Ollama helpers. Python standard library; no Python native inference DLLs."""
import json, time, hashlib, os, subprocess, shutil
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request
from urllib.error import HTTPError, URLError

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise RuntimeError('HTTP redirect refused: local inference only.')

BASE_URL = 'http://127.0.0.1:11434'
OPENER = build_opener(ProxyHandler({}), NoRedirect())

def api(endpoint, data=None, timeout=900):
    if endpoint not in ('/api/version','/api/tags','/api/ps','/api/show','/api/generate','/api/create'):
        raise ValueError('Unsupported local endpoint')
    request = Request(BASE_URL + endpoint, data=None if data is None else json.dumps(data, ensure_ascii=False).encode('utf-8'), headers={'Content-Type':'application/json'})
    try:
        with OPENER.open(request, timeout=timeout) as response:
            result = json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f'Ollama HTTP {exc.code}: {exc.read().decode("utf-8", errors="replace")}') from exc
    except URLError as exc:
        raise RuntimeError('Cannot reach local Ollama. Start Ollama with cloud disabled; see README.') from exc
    if result.get('error'):
        raise RuntimeError(result['error'])
    return result

def version():
    return api('/api/version', timeout=10)['version']

def model_info(name):
    match = next((r for r in api('/api/tags', timeout=10)['models'] if r.get('name') == name or r.get('model') == name), None)
    if not match or not match.get('digest'):
        raise FileNotFoundError(f'Local Ollama model not installed: {name}. Follow README; no automatic downloads.')
    if match.get('remote_model') or match.get('remote_host') or ':cloud' in name or name.endswith('-cloud'):
        raise RuntimeError('Cloud model refused')
    detail = api('/api/show', {'model': name}, timeout=30)
    if detail.get('remote_model') or detail.get('remote_host'):
        raise RuntimeError('Remote model refused')
    return {'name':name, 'digest':match['digest'], 'size':match['size'], 'details':match.get('details',{}), 'capabilities':detail.get('capabilities',[])}

def check_digest(name, expected):
    info = model_info(name)
    if info['digest'] != expected:
        raise RuntimeError(f'Model digest changed: {name}. Do not mix runs.')
    return info

def prompt_for(messages, thinking_model=True):
    for m in messages:
        if m['role'] not in ('system','user') or any(x in m['content'] for x in ('<|im_start|>','<|im_end|>','<|endoftext|>')):
            raise ValueError('Invalid evaluation prompt or embedded control tokens')
    prompt = ''.join('<|im_start|>'+m['role']+'\n'+m['content']+'<|im_end|>\n' for m in messages)
    return prompt+'<|im_start|>assistant\n'+('<think>\n\n</think>\n\n' if thinking_model else '')

def generate(name, messages, limit, ctx=4096, gpu_layers=0, thinking_model=True, keep_alive='5m', threads=None):
    prompt = prompt_for(messages, thinking_model)
    # Conservative UTF-8 byte budget, rather than silently allowing server-side input truncation.
    # Not an exact token count; may reject long prompts that would otherwise fit.
    if len(prompt.encode('utf-8'))+limit+16 > ctx:
        return {'answer':'','status':'context_overflow','latency_ms':0.0}
    options = {'num_ctx':ctx,'num_predict':limit,'temperature':0,'seed':42,'num_gpu':gpu_layers,'repeat_penalty':1.0,'stop':['<|im_end|>','<|endoftext|>','<|im_start|>']}
    if threads is not None: options['num_thread']=threads
    started = time.perf_counter()
    result = api('/api/generate', {'model':name,'prompt':prompt,'raw':True,'stream':False,'keep_alive':keep_alive,'options':options})
    elapsed = time.perf_counter()-started
    answer = result.get('response','').strip()
    # No hidden reasoning in output; unexpected tags are an incomplete response.
    status = ('truncated' if result.get('done_reason')=='length' else 'error' if not result.get('done') else 'unexpected_thinking' if '<think>' in answer or '</think>' in answer else 'ok' if answer else 'abstain')
    return {'answer':answer,'status':status,'latency_ms':elapsed*1000, 'prompt_tokens':result.get('prompt_eval_count'), 'generated_tokens':result.get('eval_count'), 'decode_ns':result.get('eval_duration'), 'prompt_ns':result.get('prompt_eval_duration'), 'load_ns':result.get('load_duration'), 'done_reason':result.get('done_reason')}

def unload(name):
    api('/api/generate', {'model':name,'keep_alive':0,'stream':False}, timeout=60)

def loaded(name):
    return next((m for m in api('/api/ps',timeout=10).get('models',[]) if m.get('name')==name or m.get('model')==name), None)

def sha256(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def write_json(path, data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp'); tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8'); tmp.replace(path)

def cli(args, log, cwd):
    exe=shutil.which('ollama')
    if not exe: raise FileNotFoundError('Ollama CLI not on PATH. Reopen Anaconda Prompt after installing.')
    env=dict(os.environ, OLLAMA_HOST='127.0.0.1:11434', OLLAMA_NO_CLOUD='1')
    with Path(log).open('w',encoding='utf-8') as f:
        p=subprocess.run([exe,*map(str,args)],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
    if p.returncode: raise RuntimeError(f'Ollama create failed; inspect {log}')

"""MedClarify restricted local research UI. Python standard library only."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from contextlib import closing
from html.parser import HTMLParser
import re
import sys
import argparse, base64, binascii, hashlib, importlib.util, json, os, shutil, sqlite3, subprocess, tempfile, threading, time, webbrowser

from response_logic import resolve_task, explain_abbreviation, document_review, improve_rewrite
from bengali_support import handle as handle_bengali
from translation_engine import LocalTranslator, LANGS
from multilingual import pipeline

HERE = Path(__file__).resolve().parent
FRONTEND = HERE.parent / 'frontend'
STATIC = FRONTEND / 'static'
PREFIX = 'Rewrite in plain English without adding information: '
MAX_IMAGE = 5 * 1024 * 1024
TASKS = {'abbreviation', 'report_qa', 'reference_qa', 'simplification', 'document_review', 'auto', 'translation'}

def sha(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for part in iter(lambda: f.read(1024 * 1024), b''): h.update(part)
    return h.hexdigest()

def read(path): return json.loads(path.read_text(encoding='utf-8-sig'))

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

def find_tesseract():
    for item in (os.environ.get('TESSERACT_CMD'), shutil.which('tesseract'), str(Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Tesseract-OCR/tesseract.exe')):
        if item and Path(item).is_file(): return str(Path(item).resolve())
    return None

def prepare_image(path):
    """Optional image-only preprocessing; no inferred or corrected text."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return path
    try:
        with Image.open(path) as im:
            if im.width * im.height > 20_000_000:
                raise ValueError('Image dimensions too large. Use a smaller printed sample.')
            im = ImageOps.exif_transpose(im)
            im = ImageOps.autocontrast(ImageOps.grayscale(im))
            if max(im.size) <= 1800:
                im = im.resize((im.width*2, im.height*2), Image.Resampling.LANCZOS)
            out = path.with_name('prepared.png')
            im.save(out)
            return out
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError('Cannot decode image. Choose a valid PNG or JPEG.') from exc

def ocr_image(data, executable, layout="auto"):
    if layout not in ("auto", "block", "sparse"): raise ValueError("Unsupported OCR layout.")
    psm = {"auto":"3", "block":"6", "sparse":"11"}[layout]
    if not executable: raise ValueError('Tesseract not available. Install locally and restart, or set TESSERACT_CMD.')
    if not isinstance(data, str) or len(data) > (MAX_IMAGE * 4 // 3 + 8): raise ValueError('Maximum image size: 5 MiB.')
    try: raw = base64.b64decode(data, validate=True)
    except (ValueError, binascii.Error): raise ValueError('Invalid image encoding.')
    if not raw or len(raw) > MAX_IMAGE: raise ValueError('Maximum image size: 5 MiB.')
    if raw.startswith(b'\x89PNG\r\n\x1a\n'): ext = '.png'
    elif raw.startswith(b'\xff\xd8\xff'): ext = '.jpg'
    else: raise ValueError('Only PNG and JPEG images are supported.')
    with tempfile.TemporaryDirectory(prefix='medclarify_ocr_') as folder:
        path = Path(folder) / ('sample' + ext); path.write_bytes(raw)
        path = prepare_image(path)
        try:
            p = subprocess.run([executable, str(path), 'stdout', '-l', 'eng', '--psm', psm], capture_output=True, timeout=25, check=False)
        except subprocess.TimeoutExpired: raise ValueError('OCR timed out. Try a smaller, clear printed sample.')
        except OSError as exc: raise ValueError('Cannot launch Tesseract. Check installation and permissions.') from exc
        if p.returncode: raise ValueError('OCR failed. Check Tesseract and English language data.')
        text = p.stdout.decode('utf-8', errors='replace').strip()
        if len(text) > 20000: raise ValueError('Extracted text exceeds size limit.')
        return text

def setup(root):
    report = read(root / 'results/research_en/19_final_rag_evaluation.json')
    if report.get('ready_for_research_app_integration') is not True or report.get('language_mode') != 'english_only': raise RuntimeError('Notebook 19 readiness is missing.')
    if report.get('upstream_unchanged') is not True or report.get('database_integrity') is not True: raise RuntimeError('Notebook 19 integrity check did not pass.')
    expected = report.get('upstream_sha256', {})
    paths = ['datasets/knowledge_base_research_en/medical_knowledge.db','results/reference/sources_manifest.json','research_demo/research_runtime.py','research_demo/research_rag_runtime.py','research_demo/research_evidence_runtime.py'] + [f'results/research_en/{n}' for n in ('15_rag_retrieval_evaluation.json','16_offline_rag_model_integration.json','17_rag_answer_citation_evaluation.json','18_rag_evidence_selection.json')]
    for rel in paths:
        if not expected.get(rel) or sha(root/rel) != expected[rel]: raise RuntimeError('File missing or changed since Notebook 19: '+rel)
    rag = load('research_rag_runtime', root / paths[3]); ev = load('research_evidence_runtime', root / paths[4]); runtime = rag.load_runtime(root / paths[2]); eng = rag.Engine(root / paths[0], read(root / paths[1]), runtime)
    with closing(eng.connect()) as con:
        count = con.execute('SELECT COUNT(*) FROM documents').fetchone()[0]
        if con.execute('PRAGMA integrity_check').fetchone()[0] != 'ok' or count != report.get('documents'): raise RuntimeError('Database integrity or count mismatch.')
    return ev.EvidenceEngine(eng, rag), report, runtime


class ReferenceText(HTMLParser):
    """Presentation-only conversion: no HTML is ever executed in the browser."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]; self.skip=[]
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style','template','iframe','object','svg'):
            self.skip.append(tag); return
        if self.skip: return
        if tag in ('p','div','section','article','h1','h2','h3','h4','h5','h6','ul','ol','table','tr','blockquote'):
            self.parts.append('\n\n')
        elif tag=='li': self.parts.append('\n• ')
        elif tag=='br': self.parts.append('\n')
        elif tag in ('td','th'): self.parts.append(' | ')
    def handle_endtag(self, tag):
        if self.skip:
            if tag==self.skip[-1]: self.skip.pop()
            return
        if tag in ('p','div','section','article','h1','h2','h3','h4','h5','h6','ul','ol','table','tr','blockquote'): self.parts.append('\n\n')
        elif tag=='li': self.parts.append('\n')
    def handle_data(self, data):
        if not self.skip: self.parts.append(re.sub(r'\s+', ' ', data))
    def text(self):
        return re.sub(r'\n{3,}', '\n\n', '\n'.join(line.strip() for line in ''.join(self.parts).splitlines())).strip()

def presentation(result, question=None):
    """Keep raw answer/citations/evidence intact; add display-only fields."""
    result=dict(result)
    if result.get('status')!='ok': return result
    answer=result.get('answer','')
    if result.get('route')=='selected_verbatim_reference':
        citations=result.get('citations') or []
        source=citations[0].get('source') if citations else None
        if source=='medlineplus':
            parser=ReferenceText(); parser.feed(answer); parser.close()
            result['display_answer']=parser.text()
            result['display_note']='Stored MedlinePlus reference, formatted for readability. Not a personalised answer.'
            # Only shorten an explicit definition request if the matching definition is a
            # complete heading-bounded section; retain raw answer and citations unchanged.
            if question:
                m=re.fullmatch(r'what is (.{1,100})[?]?\s*', question.strip(), re.I)
                if m:
                    topic=m[1].rstrip('?').strip().casefold()
                    # Locate headings in source HTML, then convert the complete first section.
                    headings=list(re.finditer(r'<h([1-6])\b[^>]*>(.*?)</h\1\s*>',answer,re.I|re.S))
                    if len(headings)>1:
                        first=headings[0]
                        hp=ReferenceText(); hp.feed(first[2]); hp.close()
                        title=hp.text().casefold().rstrip('?').strip()
                        if title in ('what is '+topic, topic):
                            ep=ReferenceText(); ep.feed(answer[first.start():headings[1].start()]); ep.close()
                            excerpt=ep.text()
                            if len(excerpt)>len(hp.text())+30:
                                result['display_answer']=excerpt
                                result['display_note']='Complete introductory section from stored MedlinePlus reference. For the full stored article, ask Explain '+topic+'. Not personalised advice.' 
        elif source=='rxnorm':
            result['display_answer']=answer
            result['display_note']='RxNorm terminology match only. This record identifies a medicine name; it does not provide a definition, uses, dosage, or treatment advice.'
    elif result.get('route')=='educational_glossary':
        result['display_answer']=answer[:1].upper()+answer[1:]
        result['display_note']='Educational glossary; context may change an abbreviation’s meaning.'
    return result

class State:
    def __init__(self, engine, report, runtime, tesseract, root=None):
        self.engine=engine; self.report=report; self.runtime=runtime; self.tesseract=tesseract; self.lock=threading.Lock(); self.ocr_lock=threading.Lock()
        self.translation_lock=threading.Lock(); self.translator=LocalTranslator(runtime,report,root or HERE.parent)
    def rewrite_available(self):
        if self.report.get('rewrite_demo_enabled') is not True: return False
        try:
            tags={m.get('name',m.get('model')):m.get('digest') for m in self.runtime.local_json('/api/tags').get('models',[])}
            expected=self.report.get('model_digests',{}).get('qwen3:0.6b')
            return bool(expected and tags.get('qwen3:0.6b')==expected)
        except Exception: return False
    def status(self): return {'research_only':True,'documents':self.report['documents'],'source_counts':self.report.get('source_counts',{}),'rewrite_available':self.rewrite_available(),'ocr_available':bool(self.tesseract),'ocr_verified':False,'translation':self.translator.status(),'clinical_validated':False,'public_deployment_ready':False}
    def chat(self, body):
        task=body.get('task'); text=body.get('text'); source=body.get('source') or None
        if task not in TASKS or not isinstance(text,str) or not text.strip() or len(text)>5000: raise ValueError('Choose a supported mode and enter 1–5000 characters.')
        if source not in (None,'medlineplus','rxnorm'): raise ValueError('Unsupported source.')
        if 'response_language' in body:
            if body['response_language'] not in LANGS: raise ValueError('Unsupported response language.')
            with self.translation_lock:
                return pipeline(body, self._chat_english, self.translator)
        with self.lock:
            bilingual=handle_bengali(text, getattr(self.runtime, "local_json", None), self.report.get("model_digests", {}).get("qwen3:0.6b"), os.environ.get("MEDCLARIFY_BN_DRAFT") == "1")
        if bilingual is not None: return bilingual
        return self._chat_english(body)
    def _chat_english(self, body):
        task=body['task']; text=body['text']; source=body.get('source') or None
        if task=='translation': raise ValueError('Select a response language for translation.')
        original_task=task
        task=resolve_task(task,text)
        if task == 'document_review': return document_review(text)
        if task == 'abbreviation':
            local=explain_abbreviation(text)
            if local is not None:
                if original_task!=task: local['display_note']+=' Automatically routed to abbreviation lookup.'
                return local
        if task != 'reference_qa': source=None
        if task=='simplification':
            if not self.rewrite_available(): return {'status':'abstained','answer':'','detail':'Fictional rewrite is unavailable: checked model is offline or changed.','citations':[]}
            if not text.startswith(PREFIX): text=PREFIX+text.strip()
        with self.lock:
            result=self.engine.route(task,text,source=source)
        # Engine errors may contain filesystem details. Do not send them to browser.
        if result.get('status')=='error': return {'status':'error','answer':'','detail':'Local engine error. Check Ollama and rerun Notebook 19 if files changed.','citations':[]}
        result=improve_rewrite(presentation(result,text),text)
        if original_task!=task and result.get('status')=='ok':
            result['display_note']=(result.get('display_note','')+' Automatically routed to '+task.replace('_',' ')+'.').strip()
        return result

class Handler(BaseHTTPRequestHandler):
    server_version='MedClarify/2.0'
    def log_message(self,*args): pass  # Do not log query or OCR content.
    def send_bytes(self, status, data, content_type):
        self.send_response(status); self.send_header('Content-Type',content_type); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY'); self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(data)
    def send_json(self,status,obj): self.send_bytes(status,json.dumps(obj,ensure_ascii=False).encode('utf-8'),'application/json; charset=utf-8')
    def valid_host(self): return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
    def do_GET(self):
        if not self.valid_host(): return self.send_json(403,{'error':'Local access only.'})
        path=urlsplit(self.path).path
        if path=='/api/status': return self.send_json(200,self.server.state.status())
        asset={'/':(FRONTEND/'index.html','text/html; charset=utf-8'),'/static/css/style.css':(STATIC/'css/style.css','text/css; charset=utf-8'),'/static/js/app.js':(STATIC/'js/app.js','text/javascript; charset=utf-8'),'/static/img/logo.svg':(STATIC/'img/logo.svg','image/svg+xml'),'/static/img/icons.svg':(STATIC/'img/icons.svg','image/svg+xml')}.get(path)
        if not asset: return self.send_json(404,{'error':'Not found.'})
        self.send_bytes(200,asset[0].read_bytes(),asset[1])
    def do_POST(self):
        host=self.headers.get('Host'); origin=self.headers.get('Origin')
        if not self.valid_host() or origin!=f'http://{host}': return self.send_json(403,{'error':'Same-origin local access required.'})
        if self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.send_json(415,{'error':'JSON required.'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=7*1024*1024: raise ValueError('Request too large or empty.')
            body=json.loads(self.rfile.read(n));
            if not isinstance(body,dict): raise ValueError('Expected JSON object.')
            if self.path=='/api/chat': return self.send_json(200,self.server.state.chat(body))
            if self.path=='/api/ocr':
                with self.server.state.ocr_lock: text=ocr_image(body.get('image'),self.server.state.tesseract,body.get('layout','auto'))
                return self.send_json(200,{'text':text,'verified':False,'note':'Unverified OCR text. Inspect manually; not sent to the chat engine.', 'layout':body.get('layout','auto')})
            return self.send_json(404,{'error':'Not found.'})
        except (ValueError,UnicodeError) as exc: return self.send_json(400,{'error':str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            print('Local request connection closed.',file=sys.stderr,flush=True)
        except Exception as exc:
            print('Local processing error:',type(exc).__name__,file=sys.stderr,flush=True)
            return self.send_json(500,{'error':'Local processing failed. Check the backend terminal.'})

def default_root():
    # Support both the original direct-root layout and the nested update layout.
    for candidate in (HERE.parent, HERE.parent.parent):
        if (candidate / 'results/research_en/19_final_rag_evaluation.json').is_file():
            return candidate
    return HERE.parent

def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',type=Path,default=default_root()); p.add_argument('--port',type=int,default=8765); p.add_argument('--no-browser',action='store_true'); args=p.parse_args()
    try: engine, report, runtime=setup(args.root.resolve())
    except Exception as exc: raise SystemExit('Startup blocked: '+str(exc))
    state=State(engine,report,runtime,find_tesseract(),args.root.resolve()); server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler); server.state=state
    url=f'http://127.0.0.1:{server.server_port}/'; print('MedClarify local assistant:',url,flush=True); print('OCR executable:',state.tesseract or 'not found','| Ctrl+C to stop',flush=True)
    if not args.no_browser: webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
if __name__=='__main__': main()

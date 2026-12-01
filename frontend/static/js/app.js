'use strict';
// Local-only workspace. No external assets, telemetry or persistent chat storage.
const $ = id => document.getElementById(id);
const labels={auto:'Auto',abbreviation:'Abbreviation',reference_qa:'Reference search',report_qa:'Fictional report Q&A',document_review:'Fictional document review',simplification:'Fictional rewrite',translation:'Translate text'};
const examples={abbr:{message:'CBC',task:'abbreviation'},rewrite:{message:'The fictional box contains 7 cards.',task:'simplification'},reference:{message:'What is asthma?',task:'reference_qa'}};
let sessions = [], current = null, busy = false, health = null, checking = false;
let serial = 0, toastTimer;
let scopeAccepted = false;
try { scopeAccepted = sessionStorage.getItem("medclarify-scope-v2") === "yes"; } catch {}
function make(tag, cls, text) {const el=document.createElement(tag); if(cls)el.className=cls; if(text!==undefined)el.textContent=text; return el;}
function icon(name){const s=document.createElementNS('http://www.w3.org/2000/svg','svg'); const u=document.createElementNS('http://www.w3.org/2000/svg','use');u.setAttribute('href','/static/img/icons.svg#'+name);s.append(u);s.setAttribute('aria-hidden','true');return s;}
function btn(label, symbol, fn){const b=make('button','',label);b.type='button';b.prepend(icon(symbol));b.addEventListener('click',fn);return b;}
function showToast(text){$('toast').textContent=text;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,3000);}
function error(text=''){ $('form-error').textContent=text;$('form-error').hidden=!text; }
async function api(path, options={}){
  const response=await fetch('/api/'+path,{cache:'no-store',...options});
  let data;try{data=await response.json();}catch{throw new Error('The local server returned an unexpected response.');}
  if(!response.ok)throw new Error(data.error||`Local request failed (${response.status}).`);
  return data;
}
function setHealth(){
  const ready=health?.research_only===true;
  $('health-text').textContent=checking?'Checking…':ready?'Local engine ready':'Not ready';
  $('health-dot').className='status-dot '+(checking?'checking':ready?'':'offline');
  $('side-model').textContent=ready?health.documents.toLocaleString()+' reference documents':'Engine unavailable';
  const rows=$('health-details');rows.replaceChildren();
  const entries=ready?[
    ['Local reference engine','Ready'],['Reference documents',health.documents.toLocaleString()],['MedlinePlus',String(health.source_counts?.medlineplus??'Not reported')],['RxNorm',String(health.source_counts?.rxnorm??'Not reported')],['Qwen3 fictional rewrite',health.rewrite_available?'Available':'Unavailable'],['Local OCR',health.ocr_available?'Executable detected · not validated':'Tesseract not found'],['Configured languages','English / বাংলা / हिन्दी'],['Translation validation','Not established'],['Translation provider',health.translation?.provider||'Unavailable'],['Clinical validation','Not established'],['Public deployment','Not permitted']
  ]:[['Connection',checking?'Checking local server…':health?.message||'Start the Python backend.']];
  for(const [key,value] of entries){const row=make('div','health-row');row.append(make('span','',key),make('span','',value));rows.append(row);}
  $('refresh-health').disabled=checking;
}
async function refreshHealth(){if(checking)return;checking=true;setHealth();try{health=await api('status');}catch(e){health={message:e.message};}finally{checking=false;setHealth();}}
function nav(open){const mobile=matchMedia('(max-width:760px)').matches;const visible=open&&mobile;document.querySelector('.shell').classList.toggle('nav-open',visible);$('scrim').hidden=!visible;$('open-sidebar').setAttribute('aria-expanded',String(mobile?visible:!document.querySelector('.shell').classList.contains('sidebar-collapsed')));if(visible)$('close-sidebar').focus();}
function toggleNav(){const shell=document.querySelector('.shell');if(matchMedia('(max-width:760px)').matches){nav(!shell.classList.contains('nav-open'));}else{const collapsed=shell.classList.toggle('sidebar-collapsed');$('open-sidebar').setAttribute('aria-expanded',String(!collapsed));$('open-sidebar').setAttribute('aria-label',collapsed?'Open navigation':'Collapse navigation');}}
function dialog(id){nav(false);const d=$(id);if(!d.open)d.showModal();}
function renderHistory(){const h=$('history');h.replaceChildren();if(!sessions.length){h.append(make('p','history-empty','Your chats appear here.'));return;}
  for(const s of [...sessions].reverse()){const b=make('button','history-item'+(s===current?' active':''));b.type='button';b.append(icon('chat'),make('span','',s.title));b.title=s.title;b.disabled=busy;b.addEventListener('click',()=>{current=s;render();nav(false);scrollEnd();});h.append(b);}}
function scrollEnd(){requestAnimationFrame(()=>{$('scroll-area').scrollTop=$('scroll-area').scrollHeight;});}
function count(){const text=$('source').value.trim();const n=$('source').value.length;const long=[...text].length>320||(text?text.split(/\s+/u).length:0)>50;$('byte-count').textContent=`${long?'English only · ':''}${n} / 5000 chars`;$('byte-count').classList.toggle('over',n>5000);return n;}
function resetForm(){ $('source').value='';error();count(); }
function newChat(){if(busy)return;current=null;resetForm();render();nav(false);$('source').focus();}
function determineTask(text,selected){
  if(selected!=='auto')return selected;
  if(/^Fictional report:/i.test(text)&&!text.includes('\n'))return 'report_qa';
  if(/\bfictional\b|for testing only/i.test(text)&&(/\n/.test(text)||/medical test report/i.test(text)))return 'document_review';
  if(/^(?:Expand\s+)?(?:CBC|ECG|MRI|CT|EEG)[?.]?$/i.test(text)||/^[A-Z][A-Z0-9]{1,9}[?.]?$/.test(text))return 'abbreviation';
  if(/^Rewrite in plain English without adding information: /i.test(text)||/^The (?:fictional )?(?:box|document)\b/.test(text)||/^The (?:package weighs|delivery might be delayed)\b/.test(text))return 'simplification';
  return 'reference_qa';
}
function modeChange(){const m=$('mode').value;$('source-filter-wrap').hidden=!['auto','reference_qa'].includes(m);$('source').placeholder={auto:'Ask a reference question or try a fictional example…',reference_qa:'What is asthma?',abbreviation:'Enter CBC, ECG, MRI, CT or EEG',document_review:'Paste fictional document text, or add Find: Hb on the first line…',report_qa:'Fictional report: Sample ID B91; status ready; page count 8. How many pages?',simplification:'The fictional box contains 7 cards.',translation:'Translate a short fictional sample; long text is English only…'}[m];}
function addMessage(turn,type){
  const user=type==='user';const item=make('article','message '+(user?'user':'assistant'));
  const avatar=make('div','avatar');if(user){avatar.textContent='You';}else{const img=make('img');img.src='/static/img/logo.svg';img.alt='';avatar.append(img);}
  const body=make('div','message-body');const label=make('div','message-label',user?'You':'MedClarify');label.append(make('span','',labels[turn.request.task]||''));body.append(label);
  if(user){body.append(make('p','message-text',turn.request.text));}
  else if(turn.pending){const dots=make('div','typing');dots.setAttribute('aria-label','Processing locally');dots.append(make('i'),make('i'),make('i'));body.append(dots,make('p','message-note','Processing locally…'));}
  else if(turn.error){body.append(make('p','message-text error-box',turn.error));const actions=make('div','message-actions');actions.append(btn('Edit & retry','refresh',()=>fill({message:turn.request.text,task:turn.request.task,source:turn.request.source,response_language:turn.request.response_language})));body.append(actions);}
  else {const r=turn.result||{};const ok=r.status==='ok';const text=ok?(r.display_answer??r.answer??''):(r.status==='abstained'?(r.localized_refusal||'I cannot answer this within the supported scope.')+'\n'+(r.detail||'No supported evidence.'):r.detail||'Local processing failed.');
    if(!ok)body.append(make('div','draft-label',r.translation_status==='failed'?'TRANSLATION UNAVAILABLE':r.status==='abstained'?'OUTSIDE SUPPORTED SCOPE':'LOCAL ERROR'));
    body.append(make('div','message-text'+(r.route==='selected_verbatim_reference'?' reference-text':''),text||'No readable text available.'));
    if(r.english_fallback){const d=make('details','');d.append(make('summary','','English source (translation unavailable)'),make('div','message-text',r.english_fallback));body.append(d);}if(r.english_answer){const d=make('details','');d.append(make('summary','','English answer'),make('div','message-text',r.english_answer));body.append(d);}if(r.display_note)body.append(make('p','message-note',r.display_note));
    if(r.route==='qwen3_guarded'&&ok)body.append(make('p','message-note',r.answer===turn.request.text?'Accepted unchanged fictional sentence; not a simplification improvement.':'Allowlisted fictional rewrite only.'));
    if(Array.isArray(r.citations)&&r.citations.length){const refs=make('div','rag-references');refs.append(make('strong','','Source references'));
      for(const ref of r.citations){const block=make('div','rag-ref');block.append(make('span','',(ref.title||'')+' · '+(ref.source_name||'')),make('small','',(ref.locator||'')+' · '+(ref.version||'')));
        try{const url=new URL(ref.source_url);if(['http:','https:'].includes(url.protocol)&&['medlineplus.gov','download.nlm.nih.gov'].includes(url.hostname)){const a=make('a','','Original source (opens online)');a.href=url.href;a.target='_blank';a.rel='noopener noreferrer';block.append(a);}}catch{}refs.append(block);
      }body.append(refs);
    }
    const actions=make('div','message-actions');if(ok)actions.append(btn('Copy answer','copy',async()=>{try{await navigator.clipboard.writeText(text);showToast('Answer copied.');}catch{showToast('Clipboard unavailable. Select the text to copy.');}}));
    if(Number.isFinite(r.seconds))actions.append(make('span','metric',r.seconds.toFixed(3)+' s · local engine'));if(actions.childNodes.length)body.append(actions);
  }
  item.append(avatar,body);return item;
}
function render(){renderHistory();const messages=$('messages');messages.replaceChildren();const has=Boolean(current?.turns.length);$('welcome').hidden=has;messages.hidden=!has;if(has)for(const turn of current.turns)messages.append(addMessage(turn,'user'),addMessage(turn,'assistant'));}
function fill(data){if(busy)return;$('mode').value=data.task||'auto';if(data.response_language)$('response-language').value=data.response_language;$('source-filter').value=data.source||'';modeChange();$('source').value=data.message;error();count();$('source').focus();}
function lockForm(lock){busy=lock;for(const id of ['mode','source-filter','response-language','source','send','new-chat','clear-history'])$(id).disabled=lock;for(const b of document.querySelectorAll('.example'))b.disabled=lock;render();}
$('chat-form').addEventListener('submit',async ev=>{ev.preventDefault();if(busy)return;error();const message=$('source').value.trim();
  if(!message){error('Enter a message.');$('source').focus();return;}if(count()>5000){error('Message exceeds 5000 characters.');return;}if(!scopeAccepted){dialog('welcome-dialog');return;}
  const task=$('mode').value;const text=task==='abbreviation'?message.replace(/^(?:expand\s+)?([a-z][a-z0-9]{1,9})([?.]?)$/i,(_,abbr,punct)=>abbr.toUpperCase()+punct):message;
  const payload={task,text,source:['auto','reference_qa'].includes(task)?$('source-filter').value:'',response_language:$('response-language').value};
  if(!current){current={id:++serial,title:message.slice(0,60),turns:[]};sessions.push(current);}const turn={request:payload,pending:true};current.turns.push(turn);resetForm();lockForm(true);scrollEnd();
  try{turn.result=await api('chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});}catch(e){turn.error=e.message;}finally{turn.pending=false;lockForm(false);scrollEnd();$('source').focus();}
});
let extracting=false,ocrReady=false;
function ocrButtons(){const ready=ocrReady&&!extracting&&Boolean($('ocr-result').value.trim());$('copy-ocr').hidden=!ready;$('review-ocr').hidden=!ready;}
$('open-ocr').onclick=()=>{dialog('ocr-dialog');$('extract').disabled=extracting||!health?.ocr_available;if(!health?.ocr_available)$('ocr-note').textContent='Tesseract executable unavailable. Install it locally with English language data, then restart the backend.';};
$('extract').onclick=async()=>{if(extracting)return;const file=$('image').files[0];if(!file){$('ocr-note').textContent='Choose an image first.';return;}if(file.size>5*1024*1024){$('ocr-note').textContent='Maximum 5 MiB.';return;}extracting=true;ocrReady=false;$('extract').disabled=true;$('ocr-layout').disabled=true;$('ocr-result').readOnly=true;ocrButtons();$('ocr-result').value='';$('ocr-note').textContent='Extracting locally…';try{const image=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;reader.readAsDataURL(file);});const r=await api('ocr',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({image,layout:$('ocr-layout').value})});$('ocr-result').value=r.text||'';ocrReady=Boolean(r.text);$('ocr-note').textContent=ocrReady?'Unverified text. Compare against the image before using it. Try a different page layout if columns are mixed.':'No text detected.';}catch(e){$('ocr-note').textContent=e.message;}finally{extracting=false;$('extract').disabled=!health?.ocr_available;$('ocr-layout').disabled=false;$('ocr-result').readOnly=false;ocrButtons();}};
$('ocr-result').addEventListener('input',ocrButtons);
$('copy-ocr').onclick=async()=>{try{await navigator.clipboard.writeText($('ocr-result').value);showToast('OCR text copied. Check it manually.');}catch{showToast('Select and copy manually.');}};
$('review-ocr').onclick=()=>{if(busy||!ocrReady)return;const text=$('ocr-result').value.trim();if(!text||text.length>5000){$('ocr-note').textContent='Review up to 5000 characters. Shorten the text without changing its meaning.';return;}if(!/\bfictional\b|for testing only/i.test(text)){$('ocr-note').textContent='Only fictional test documents are supported. Do not submit real patient data.';return;}$('ocr-dialog').close();fill({message:text,task:'document_review'});showToast('Document mode selected. Check the text and press Send.');};
$('source').addEventListener('input',()=>{count();error();});$('source').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&e.keyCode!==229&&!matchMedia('(pointer:coarse)').matches){e.preventDefault();$('chat-form').requestSubmit();}});
$('mode').addEventListener('change',()=>{modeChange();error();});
for(const b of document.querySelectorAll('[data-example]'))b.addEventListener('click',()=>fill(examples[b.dataset.example],true));
$('new-chat').addEventListener('click',newChat);$('workspace').addEventListener('click',()=>{nav(false);$('source').focus();});
$('clear-history').addEventListener('click',()=>{if(!busy&&confirm('Clear all chats from this tab? ')){sessions=[];newChat();showToast('Tab history cleared.');}});
$('open-sidebar').addEventListener('click',toggleNav);$('close-sidebar').addEventListener('click',()=>{nav(false);$('open-sidebar').focus();});$('scrim').addEventListener('click',()=>nav(false));document.addEventListener('keydown',e=>{if(e.key==='Escape')nav(false);});window.addEventListener('resize',()=>{if(!matchMedia('(max-width:760px)').matches)nav(false);});
for(const id of ['open-info','top-info','health-button'])$(id).addEventListener('click',()=>{dialog('info-dialog');refreshHealth();});$('refresh-health').addEventListener('click',refreshHealth);
for(const b of document.querySelectorAll('[data-close]'))b.addEventListener('click',()=>$(b.dataset.close).close());
function theme(value){document.documentElement.dataset.theme=value;$('theme-icon').setAttribute('href','/static/img/icons.svg#'+(value==='dark'?'sun':'moon'));$('theme-label').textContent=value==='dark'?'Light appearance':'Dark appearance';try{localStorage.setItem('medclarify-theme',value);}catch{}}
let initial='dark';try{initial=localStorage.getItem('medclarify-theme')||'dark';}catch{}theme(initial==='dark'?'dark':'light');$('theme').addEventListener('click',()=>theme(document.documentElement.dataset.theme==='dark'?'light':'dark'));
$('accept-scope').addEventListener('click',()=>{scopeAccepted=true;try{sessionStorage.setItem('medclarify-scope-v2','yes');}catch{}$('welcome-dialog').close();$('source').focus();});
$('welcome-dialog').addEventListener('cancel',e=>e.preventDefault());
try{$('response-language').value=localStorage.getItem('medclarify-language')||'en';}catch{}if(!$('response-language').value)$('response-language').value='en';$('response-language').addEventListener('change',()=>{try{localStorage.setItem('medclarify-language',$('response-language').value);}catch{} });nav(false);modeChange();count();render();refreshHealth();if(!scopeAccepted)dialog('welcome-dialog');

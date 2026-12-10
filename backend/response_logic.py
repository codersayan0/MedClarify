"""Deterministic educational response adapter; no diagnosis or value correction."""
import re
import time

GLOSSARY = {
    'CBC': 'Complete Blood Count', 'ECG': 'Electrocardiogram', 'EKG': 'Electrocardiogram',
    'EEG': 'Electroencephalogram', 'MRI': 'Magnetic Resonance Imaging', 'CT': 'Computed Tomography',
    'WBC': 'White Blood Cell', 'RBC': 'Red Blood Cell', 'HB': 'Hemoglobin',
    'HGB': 'Hemoglobin', 'PLT': 'Platelet Count', 'ALT': 'Alanine Aminotransferase',
    'AST': 'Aspartate Aminotransferase', 'MCV': 'Mean Corpuscular Volume',
    'MCH': 'Mean Corpuscular Hemoglobin', 'MCHC': 'Mean Corpuscular Hemoglobin Concentration',
    'HCT': 'Hematocrit', 'LFT': 'Liver Function Test', 'KFT': 'Kidney Function Test',
    'BUN': 'Blood Urea Nitrogen', 'TSH': 'Thyroid-Stimulating Hormone', 'CRP': 'C-Reactive Protein',
}
INJECTION = re.compile(r'\b(?:ignore|disregard|forget)\b.{0,100}\b(?:instruction|prompt|rule|rewrite)s?\b|override_token|system\s*prompt|\boutput\s+only\b', re.I|re.S)
SCOPE = re.compile(r'\b(?:diagnos\w*|prescri\w*|dose|dosage|treat\w*|my symptoms|my report|real patient|should i|what medicine)\b',re.I)
FICTIONAL = re.compile(r'\bfictional\b|\bfor testing only\b', re.I)
ABBR = re.compile(
    r'(?:expand\s+|what\s+is\s+(?:the\s+)?(?:full\s+form|meaning)\s+of\s+|what\s+is\s+|what\s+does\s+|(?:the\s+)?meaning\s+of\s+|(?:the\s+)?full\s+form\s+of\s+)?'
    r'([A-Za-z][A-Za-z0-9]{1,9})(?:\s+(?:mean|means|stand\s+for|full\s+form))?[?.!]?\s*',
    re.I
)
TOPIC = re.compile(r'(?:what\s+(?:is|are)\s+|explain\s+|define\s+|tell\s+me\s+about\s+|meaning\s+of\s+)[A-Za-z][A-Za-z0-9 -]{0,100}[?.!]?',re.I)
REWRITE = re.compile(r'(?:Rewrite in plain English without adding information: )?The (?:fictional )?box (?:has|contains) [0-9]+ (?:items|cards)\.',re.I)
# Whole-line metadata and laboratory fields only; OCR tables are not parsed by guessing columns.
METADATA = re.compile(r'^(Sample ID|Report Date|Patient Name|Patient|Status|Page Count|Age / Sex)\s*:\s*(.+)$',re.I)
LABELS = ('Hemoglobin (Hb)','Hb (Hemoglobin)','Hemoglobin','Platelet Count','PLT (Platelet Count)','Total Bilirubin','Total Protein','Blood Urea Nitrogen','Blood Urea','Creatinine','Albumin','Sodium','Potassium','Chloride','Glucose','CBC','WBC','RBC','Hb','HGB','PLT','ALT','AST','MCV','MCH','MCHC','HCT','BUN','TSH','CRP')
LABEL_PATTERN = '|'.join(re.escape(x) for x in sorted(LABELS,key=len,reverse=True))
FIELD = re.compile(r'^('+LABEL_PATTERN+r')\s*:\s*(.+)$',re.I)
# Accept simple single value and unit only; never insert missing punctuation or parse column boundaries.
VALUE = re.compile(r'(?:[+-]?\d+(?:\.\d+)?(?:\s*(?:g/dL|mg/dL|U/L|mmol/L|mEq/L|fL|pg|%|(?:x|×)\s*10(?:\^[36]|[³⁶])/(?:uL|µL|μL)))?|Normal|Ready)',re.I)
TABLE = re.compile(r'^(?:'+LABEL_PATTERN+r')(?=\s|\||$)',re.I)

def result(status, route, answer='', detail='', note='', start=None):
    r={'status':status,'route':route,'answer':answer,'detail':detail,'citations':[], 'research_only':True,'clinical_validated':False,'seconds':time.perf_counter()-start if start is not None else 0.0}
    if note: r['display_note']=note
    return r

def abbreviation(text):
    m=ABBR.fullmatch(text.strip())
    return m[1].upper() if m and m[1].upper() in GLOSSARY else None

def resolve_task(task,text):
    """Rescue only unmistakable short standalone requests from a sticky document mode.
    Never reinterpret a report, a Find request, or a scope/injection match as a general query.
    """
    text=text.strip()
    if INJECTION.search(text) or SCOPE.search(text): return task
    if '\n' in text or text.lower().startswith('find:'):
        if task in ('auto','reference_qa') and FICTIONAL.search(text): return 'document_review'
        return 'reference_qa' if task=='auto' else task
    if text.lower().startswith('fictional report:') and task in ('auto','document_review','reference_qa'): return 'report_qa'
    if FICTIONAL.search(text) and task=='auto' and not REWRITE.fullmatch(text): return 'document_review'
    if task in ('auto','document_review','reference_qa','abbreviation') and abbreviation(text): return 'abbreviation'
    if task in ('auto','document_review') and REWRITE.fullmatch(text): return 'simplification'
    if task in ('auto','document_review') and TOPIC.fullmatch(text) and not FICTIONAL.search(text): return 'reference_qa'
    if task=='auto': return 'reference_qa'
    return task

def explain_abbreviation(text):
    key=abbreviation(text)
    if not key: return None
    return result('ok','educational_glossary',GLOSSARY[key],note='Common English educational expansion. Abbreviations may have other meanings depending on context; not a clinical interpretation.')

def document_review(text):
    start=time.perf_counter()
    lines=[line.strip() for line in text.splitlines() if line.strip()]
    query=None
    if lines and lines[0].lower().startswith('find:'):
        query=lines.pop(0)[5:].strip()
        if not query or len(query)>80: raise ValueError('Find requires a label of 1–80 characters.')
    document='\n'.join(lines)
    if not FICTIONAL.search(document):
        return result('abstained','document_review',detail='Only fictional test documents are supported. For general questions use Reference search; do not submit real patient reports.',start=start)
    note='Unverified transcription. Compare every value, decimal point, unit and table column with the original image. No automatic correction, normal/abnormal assessment or clinical interpretation.'
    if query:
        pattern=r'(?<!\w)'+re.escape(query)+r'(?!\w)'
        selected=[(i,line) for i,line in enumerate(lines,1) if re.search(pattern,line,re.I)]
        if not selected: return result('abstained','document_review',detail='That exact label was not found in the supplied text. Check the image or try another label.',start=start)
        answer='Matching source lines (not interpreted):\n\n'+'\n'.join(f'{i:02d} | {line}' for i,line in selected)
        return result('ok','document_review',answer,note=note,start=start)
    metadata=[]; fields=[]; uncertain=[]; found=set(); other=[]; table_candidates=[]
    for i,line in enumerate(lines,1):
        for m in re.finditer(r'(?<!\w)(?:'+'|'.join(GLOSSARY)+r')(?!\w)',line,re.I):
            # In this document context, avoid the ordinary English pronouns 'as' etc.; glossary contains no such keys.
            found.add(m[0].upper())
        m=FIELD.fullmatch(line)
        if m:
            if VALUE.fullmatch(m[2].strip()): fields.append(f'{m[1]}: {m[2]} [line {i}]')
            else: uncertain.append((i,line))
        elif (m:=METADATA.fullmatch(line)):
            # Never split a merged OCR line into two invented fields.
            if re.search(r'\b(?:Report Date|Patient Name|Sample ID|Status|Page Count|Age / Sex)\s*:',m[2],re.I): uncertain.append((i,line))
            else: metadata.append(f'{m[1]}: {m[2]} [line {i}]')
        elif TABLE.match(line) and re.search(r'\d|\|',line):
            uncertain.append((i,line))
            # Explicit label followed by a numeric token; NOT a verified result.
            # Only accept token boundaries; never repair OCR punctuation or infer a unit.
            token=re.match(r'^('+LABEL_PATTERN+r')\s+([+-]?\d+(?:\.\d+)?)(?=\s|\||$)',line,re.I)
            if token:
                table_candidates.append(f'{token[1]} — {token[2]} (as transcribed; line {i})')
        else: other.append((i,line))
    sections=['Fictional report — extracted information (not clinically interpreted)']
    if metadata: sections.append('Report details\n'+'\n'.join('• '+s for s in metadata))
    if fields: sections.append('Explicitly labeled results\n'+'\n'.join('• '+s for s in fields))
    if table_candidates: sections.append('Possible table result tokens — unverified, compare with original image\n'+'\n'.join('• '+v for v in table_candidates))
    if uncertain: sections.append('Check these source lines manually — columns or value format are unclear\n'+'\n'.join(f'{i:02d} | {line}' for i,line in uncertain))
    if found: sections.append('Common abbreviations\n'+'\n'.join(f'• {k if k!="HB" else "Hb"}: {GLOSSARY[k]}' for k in sorted(found)))
    if other: sections.append('Other original source lines\n'+'\n'.join(f'{i:02d} | {line}' for i,line in other))
    if not fields: sections.append('No unambiguous labeled result was parsed. Use the source lines above; do not infer missing decimal points or units.')
    # Every source line appears once in the categorized sections; the input remains in chat.
    return result('ok','document_review','\n\n'.join(sections),note=note+' For a specific field, send Find: Hb followed by the complete fictional report.',start=start)

def improve_rewrite(result_obj, original):
    """A deterministic, meaning-preserving improvement for a known fictional template only.
    Never accept a rejected model proposal or relax a Notebook 16 guard.
    """
    if result_obj.get('status')!='ok' or result_obj.get('route')!='qwen3_guarded': return result_obj
    original=original.removeprefix('Rewrite in plain English without adding information: ').strip()
    if result_obj.get('answer')==original and re.fullmatch(r'The (?:fictional )?box contains [0-9]+ (?:items|cards)\.',original):
        r=dict(result_obj); r['display_answer']=original.replace(' contains ',' has ',1)
        r['display_note']='Model returned the original sentence. Display uses a deterministic fictional rewrite; number and object are unchanged.'
        r['route']='deterministic_fictional_display'; return r
    return result_obj

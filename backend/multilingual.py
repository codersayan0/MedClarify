"""Independent response language selection around the existing English engine."""
import re, time
from translation_engine import LANGS, MARKER, OVERRIDE, PERSONAL, TranslationError, detect_language
from response_logic import result, INJECTION, abbreviation, FICTIONAL, TOPIC, REWRITE
from localization import english_query, localize_document, localize_glossary, DOCUMENT_NOTE
from bengali_support import handle as controlled_bengali
from language_policy import is_long, reference_excerpt, EXACT_TRANSLATIONS, MAX_CHARS, MAX_WORDS

REFUSALS={'en':'Unable to process this request safely.','bn':'এই অনুরোধটি নিরাপদভাবে প্রক্রিয়া করা যায়নি।','hi':'इस अनुरोध को सुरक्षित रूप से पूरा नहीं किया जा सका।'}
NOTES={'en':'Local translation; compare against the original. Not clinically validated.', 'bn':'স্থানীয় অনুবাদ; মূল লেখার সঙ্গে মিলিয়ে দেখুন। চিকিৎসাগতভাবে যাচাই করা হয়নি।','hi':'स्थानीय अनुवाद; मूल पाठ से मिलाकर देखें। चिकित्सकीय रूप से सत्यापित नहीं है।'}
REQUEST=re.compile(r'^(?:translate\s+(?:the following\s+)?(?:fictional\s+)?(?:medical\s+)?(?:report|paragraph|text|discharge summary|discharge instructions|instructions)?\s*(?:into|to)\s+(?:simple\s+)?(?:Bengali|Bangla|Hindi|English)\s*[:：]|(?:Bengali|Bangla|Hindi|English|বাংলা|हिन्दी|हिंदी)\s*[:：])\s*',re.I)

def _pipeline(body, core, translator):
    start=time.perf_counter(); text=body['text'].strip(); target=body.get('response_language','en'); task=body['task']; source=body.get('source')
    def refusal(detail,english=None):
        r=result('abstained','language_guard',detail=detail,note=NOTES[target],start=start)
        r.update(response_language=target,localized_refusal=REFUSALS[target],translation_verified=False)
        if english: r['english_fallback']=english
        return r
    if target not in LANGS: raise ValueError('Unsupported response language.')
    if OVERRIDE.search(text) or INJECTION.search(text) or PERSONAL.search(text): return refusal('Request outside supported documentation scope. Seek qualified medical care for personal health concerns.')
    original=text
    requested_task=task
    explicit=REQUEST.match(text)
    if explicit:
        text=text[explicit.end():].strip()
        if not text: return refusal('Enter text to translate.')
        task='abbreviation' if abbreviation(text) else 'translation'
    try:
        input_lang=detect_language(text)
        if task=='auto' and not MARKER.search(text) and len(text)>220 and re.search(r'\b(?:patient|report|discharge|laboratory)\b',text,re.I):
            return refusal('For document processing, use a clearly marked fictional sample. Do not submit real patient data.')
        if task in ('document_review','report_qa','simplification','translation') and task!='simplification' and not MARKER.search(text):
            # Only an explicit source marker, not a marker introduced by translation, authorizes fictional documents.
            # Stale mode can still be rescued by the existing core for short questions.
            if task=='translation' or (task in ('document_review','report_qa') and ('\n' in text or len(text)>160)):
                return refusal('Only fictional or permitted educational examples are supported. Do not enter real patient data.')
        alias=english_query(text,input_lang) if task!='translation' else None
        english=alias or (translator.translate(text,input_lang,'en') if input_lang!='en' else text)
        if len(english)>5000: return refusal('Translated input exceeds 5000 characters.')
        if OVERRIDE.search(english) or INJECTION.search(english) or PERSONAL.search(english): return refusal('Request outside supported documentation scope. Seek qualified medical care for personal health concerns.')
        if MARKER.search(english) and not MARKER.search(text): return refusal('The translated text introduced a fictional marker not present in the source.')
        # Recover short standalone queries from sticky document modes; keep marked reports separate.
        if task in ('auto','document_review','reference_qa') and not MARKER.search(text):
            if abbreviation(english): task='abbreviation'
            elif TOPIC.fullmatch(english.strip()): task='reference_qa'
        if task in ('auto','reference_qa') and MARKER.search(text) and FICTIONAL.search(english) and not REWRITE.fullmatch(english) and not re.match(r'^fictional report:.*\?\s*$',english,re.I):
            task='document_review' if not re.match(r'^fictional discharge instructions\b',english,re.I) else task
        # Preserve original content for explicit translation, never confuse it with a model answer.
        if task=='translation':
            if not MARKER.search(text): return refusal('Use fictional sample text only.')
            r=result('ok','source_translation',english,note='Source translation only; no clinical interpretation or medical simplification.')
        elif re.match(r'^fictional discharge instructions\b',english,re.I) and task in ('auto','document_review','simplification'):
            controlled=controlled_bengali('Bengali:\n'+english)
            if controlled and controlled.get('status')=='ok' and controlled.get('instruction_pairs'):
                plain='\n'.join(p['english'] for p in controlled['instruction_pairs'])
                r=result('ok','controlled_instruction_rewrite',plain,note='Controlled plain-English rewriting; compare every instruction with the original.')
                # Reviewed code templates are a deterministic alternative to free-form generation.
                if target=='bn':
                    r['display_answer']='\n'.join(p['bengali'] for p in controlled['instruction_pairs'])
                    r.update(english_answer=plain,original_input=original,input_language=input_lang,response_language=target,translation_method='controlled_templates',translation_verified=False,seconds=time.perf_counter()-start)
                    r['display_note']+=' '+NOTES[target]
                    return r
            else: return refusal('One or more instructions are outside the supported rewriting patterns. For short fictional text, choose Translate text for source-only translation, not simplification.')
        else:
            r=core({'task':task,'text':english,'source':source})
        r=dict(r); r.update(input_language=input_lang,response_language=target,original_input=original,translation_verified=False)
        if r.get('status')!='ok':
            r['localized_refusal']=REFUSALS[target]; return r
        plain=r.get('display_answer',r.get('answer',''))
        if target!='en':
            if r.get('route')=='document_review':
                r.update(display_answer=localize_document(plain,target),english_answer=plain,display_note=DOCUMENT_NOTE[target],translation_method='localized_document_headings',translation_status='partial_localization',seconds=time.perf_counter()-start)
                # Clean marked prose in Auto mode: offer a full source translation, while the
                # actual English extraction is retained separately. Never translate noisy OCR
                # columns automatically or claim source translation is clinical simplification.
                if requested_task=='auto' and not is_long(english) and len(english)>180 and len(english.splitlines())<=3 and english.count('. ')>=2 and '|' not in english:
                    try:
                        translated=translator.translate(english,'en',target)
                        r.update(display_answer=translated,translation_method=translator.provider,translation_status='unverified_translation',display_note=NOTES[target]+' Source text translation, not medical interpretation or simplification. English extraction is available below.',seconds=time.perf_counter()-start)
                    except TranslationError as exc:
                        r['display_note']+=' '+str(exc)
                        r['seconds']=time.perf_counter()-start
                return r
            glossary=localize_glossary(plain,target) if r.get('route')=='educational_glossary' else None
            if glossary:
                r.update(display_answer=glossary,english_answer=plain,translation_method='local_glossary',translation_status='glossary',display_note=NOTES[target],seconds=time.perf_counter()-start)
                return r
            # A short question should not trigger translation of an entire article.
            # Keep complete English evidence and citations available in the UI.
            excerpt = None
            if r.get('route') == 'selected_verbatim_reference':
                if any(c.get('source') == 'medlineplus' for c in r.get('citations', [])):
                    excerpt = reference_excerpt(plain)
                if excerpt is None and is_long(plain):
                    failed=refusal('This reference is too long for multilingual output. Select English to read the complete source.',plain)
                    failed['citations']=r.get('citations',[]); failed['translation_status']='failed'; return failed
            elif is_long(plain):
                r.update(response_language='en', translation_status='english_only', translation_method='none',
                         display_note=(r.get('display_note','')+' Long answers are shown in English.').strip(), seconds=time.perf_counter()-start)
                return r
            to_translate = excerpt or plain
            exact = EXACT_TRANSLATIONS.get(to_translate, {}).get(target) if excerpt else None
            if exact:
                r['display_answer']=exact
            else:
                try: r['display_answer']=translator.translate(to_translate,'en',target)
                except TranslationError as exc:
                    failed=refusal(str(exc),plain); failed['citations']=r.get('citations',[]); failed['translation_status']='failed'; return failed
            r['english_answer']=plain
            if excerpt:
                r['display_note']='Short opening excerpt from the stored reference, translated for readability. Complete English answer is available below. Not a full article translation.'
            if exact:
                r['display_note']+=' Exact-source local translation.'
                r['translation_method']='exact_source_glossary'
            r['display_note']=(r.get('display_note','')+' '+NOTES[target]).strip()
        elif input_lang!='en':
            r['display_note']=(r.get('display_note','')+' '+NOTES[target]).strip()
        r.setdefault('translation_method',translator.provider if input_lang!='en' or target!='en' else 'none')
        r['translation_status']='unverified_translation' if target!='en' or input_lang!='en' else 'not_needed'
        r['seconds']=time.perf_counter()-start
        return r
    except TranslationError as exc:
        r=refusal(str(exc)); r['translation_status']='failed'; return r


def pipeline(body, core, translator):
    """Long inputs accept English only; the original scope guards still apply."""
    text=body['text'].strip()
    requested=body.get('response_language','en')
    if requested not in LANGS:
        raise ValueError('Unsupported response language.')
    prefix=REQUEST.match(text)
    content=text[prefix.end():].strip() if prefix else text
    if not is_long(content):
        return _pipeline(body,core,translator)
    start=time.perf_counter()
    try:
        lang=detect_language(content)
    except TranslationError:
        lang='mixed'
    if lang!='en':
        r=result('abstained','language_guard',detail='Long text is supported in English only. Please submit an English version. Short questions can use English, Bengali or Hindi.',start=start)
        r.update(response_language='en',requested_language=requested,input_language=lang,localized_refusal=REFUSALS['en'],translation_status='english_only',translation_verified=False)
        return r
    # Explicit long translation is converted to document review; never invent a
    # fictional marker or send an unmarked clinical report around the safeguards.
    task=body['task']
    if prefix or task=='translation':
        task='document_review'
    r=_pipeline(dict(body,text=content,task=task,response_language='en'),core,translator)
    r['original_input']=text
    r['requested_language']=requested
    r['response_language']='en'
    r['translation_status']='english_only'
    r['display_note']=(r.get('display_note','')+f' Long text is processed and displayed in English only (over {MAX_WORDS} words or {MAX_CHARS} characters).').strip()
    return r

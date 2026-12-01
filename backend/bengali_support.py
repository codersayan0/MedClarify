"""Offline, deterministic bilingual documentation demo, not clinical translation.
Only explicit fictional input and complete, allowlisted instructions are accepted.
The original source is always retained. No model or external service is used.
"""
import re
import time
from response_logic import GLOSSARY, abbreviation, result, INJECTION
from bengali_paragraph import REQUEST, MARKER, translate_report_sentence, checks, experimental_draft

PREFIX = re.compile(r'^(?:(?:bengali|bangla|bn|বাংলা)\s*[:：]|(?:translate|rewrite|simplify)\s+(?:in|into|to)\s+(?:simple\s+)?(?:bengali|bangla)\s*[:：]|(?:বাংলায়|বাংলায়)\s*(?:লিখুন|বুঝিয়ে দিন|বুঝিয়ে দিন|অনুবাদ করুন)\s*[:：])\s*', re.I)
HEADER = re.compile(r'^fictional discharge instructions(?:\s*[-—–]\s*for testing only)?\s*[:.]?\s*$', re.I)
BN_GLOSSARY = {
    'CBC':'রক্তের বিভিন্ন ধরনের কোষের সংখ্যা ও অন্যান্য বৈশিষ্ট্য মাপার পরীক্ষা।',
    'ECG':'হৃদ্‌যন্ত্রের বৈদ্যুতিক কার্যকলাপ রেকর্ড করার পরীক্ষা।',
    'EKG':'হৃদ্‌যন্ত্রের বৈদ্যুতিক কার্যকলাপ রেকর্ড করার পরীক্ষা।',
    'EEG':'মস্তিষ্কের বৈদ্যুতিক কার্যকলাপ রেকর্ড করার পরীক্ষা।',
    'MRI':'চৌম্বক ক্ষেত্র ব্যবহার করে শরীরের ভেতরের ছবি তোলার পরীক্ষা।',
    'CT':'এক্স-রে ব্যবহার করে শরীরের ভেতরের স্তরভিত্তিক ছবি তোলার পরীক্ষা।',
    'WBC':'সাদা রক্তকণিকা।', 'RBC':'লাল রক্তকণিকা।', 'HB':'হিমোগ্লোবিন।', 'HGB':'হিমোগ্লোবিন।',
    'PLT':'রক্তের অণুচক্রিকার সংখ্যা।', 'ALT':'অ্যালানিন অ্যামিনোট্রান্সফারেজ নামের একটি এনজাইম।',
    'AST':'অ্যাসপার্টেট অ্যামিনোট্রান্সফারেজ নামের একটি এনজাইম।',
    'MCV':'লাল রক্তকণিকার গড় আয়তন।', 'MCH':'প্রতি লাল রক্তকণিকায় হিমোগ্লোবিনের গড় পরিমাণ।',
    'MCHC':'লাল রক্তকণিকায় হিমোগ্লোবিনের গড় ঘনত্ব।', 'HCT':'রক্তে লাল রক্তকণিকার আয়তনের অনুপাত।',
    'LFT':'যকৃতের কার্যকারিতা মূল্যায়নের পরীক্ষা।', 'KFT':'কিডনির কার্যকারিতা মূল্যায়নের পরীক্ষা।',
    'BUN':'রক্তে ইউরিয়া নাইট্রোজেন।', 'TSH':'থাইরয়েডকে উদ্দীপিত করে এমন হরমোন।',
    'CRP':'সি-রিঅ্যাক্টিভ প্রোটিন।',
}
# Numeric lexemes and units remain in the original notation, including trailing zeros.
NUM = r'[0-9]{1,4}(?:\.[0-9]{1,3})?'
DAYS = r'[1-9][0-9]{0,2}'
# Explicit fictional drug placeholders only; never infer a frequency or dosing route.
FREQUENCY = {'once daily':'দিনে একবার', 'twice daily':'দিনে দুইবার', 'three times daily':'দিনে তিনবার', 'four times daily':'দিনে চারবার'}

def medicine_rule(m):
    name, amount, unit, freq, days = m.groups()
    return (f'Take {name} {amount} {unit} by mouth {freq} for {days} {"day" if days=="1" else "days"}.',
            f'{name} {amount} {unit} মুখ দিয়ে {FREQUENCY[freq.lower()]} {days} দিন ধরে নিন।')

RULES = [
    (r'Take (Medicine [A-Z]) ('+NUM+r') (mg|mL) by mouth (once daily|twice daily|three times daily|four times daily) for ('+DAYS+r') days?\.', medicine_rule),
    (r'Rest for ('+DAYS+r') days?\.', lambda m: (f'Rest for {m[1]} {"day" if m[1]=="1" else "days"}.', f'{m[1]} দিন বিশ্রাম নিন।')),
    (r'(?:Avoid|Do not do) strenuous activity for ('+DAYS+r') days?\.', lambda m: (f'Avoid hard physical activity for {m[1]} {"day" if m[1]=="1" else "days"}.', f'{m[1]} দিন ভারী শারীরিক পরিশ্রম করবেন না।')),
    (r'Keep the wound clean and dry\.', lambda m: ('Keep the wound clean and dry.', 'ক্ষতস্থান পরিষ্কার ও শুকনো রাখুন।')),
    (r'Do not remove the dressing\.', lambda m: ('Do not remove the dressing.', 'ক্ষতস্থানের ড্রেসিং খুলবেন না।')),
    (r'Do not lift heavy objects\.', lambda m: ('Do not lift heavy objects.', 'ভারী জিনিস তুলবেন না।')),
    (r'Attend (?:a )?follow-up (?:visit )?in ('+DAYS+r') days?\.', lambda m: (f'Return for a check-up in {m[1]} {"day" if m[1]=="1" else "days"}.', f'{m[1]} দিন পরে আবার পরীক্ষা করাতে আসুন।')),
    (r'Return (?:for follow-up|for a check-up) in ('+DAYS+r') weeks?\.', lambda m: (f'Return for a check-up in {m[1]} {"week" if m[1]=="1" else "weeks"}.', f'{m[1]} সপ্তাহ পরে আবার পরীক্ষা করাতে আসুন।')),
    (r'Return immediately if (?:your )?fever (?:goes above|is above|exceeds) ('+NUM+r')\s*(°F|°C)\.', lambda m: (f'Return immediately if your temperature is above {m[1]}{m[2]}.', f'শরীরের তাপমাত্রা {m[1]}{m[2]}-এর বেশি হলে সঙ্গে সঙ্গে ফিরে আসুন।')),
    (r'Seek immediate medical care if (?:you have|you develop) shortness of breath\.', lambda m: ('Get medical help immediately if you have trouble breathing.', 'শ্বাস নিতে কষ্ট হলে সঙ্গে সঙ্গে চিকিৎসা নিন।')),
    (r'Do not stop the prescribed medication\.', lambda m: ('Do not stop the prescribed medicine.', 'চিকিৎসকের লিখে দেওয়া ওষুধ বন্ধ করবেন না।')),
    (r'Take (?:the )?prescribed medication exactly as directed\.', lambda m: ('Take the prescribed medicine exactly as directed.', 'চিকিৎসকের লিখে দেওয়া ওষুধ ঠিক নির্দেশ অনুযায়ী নিন।')),
    (r'Keep your follow-up appointment\.', lambda m: ('Keep your follow-up appointment.', 'আবার দেখানোর নির্ধারিত সময়ে আসুন।')),
    (r'Drink water as instructed by your clinician\.', lambda m: ('Drink water as your clinician instructed.', 'চিকিৎসকের নির্দেশ অনুযায়ী পানি পান করুন।')),
    (r'The diagnosis is not confirmed\.', lambda m: ('The diagnosis is not confirmed.', 'রোগনির্ণয় এখনও নিশ্চিত নয়।')),
]
RULES = [(re.compile(p,re.I), fn) for p,fn in RULES]
# Split only between complete sentences (decimal points never split).
SENTENCE_SPLIT = re.compile(r'(?<=[.!?])\s+')
NUMBERS = re.compile(r'[0-9]+(?:\.[0-9]+)?')
NOTE = ('Rule-based English/Bengali translation of supported fictional sentences only. '
        'Not a trained translator or a clinical interpretation. Review against every source instruction. '
        'বাংলা অনুবাদটি মূল নির্দেশের সঙ্গে মিলিয়ে যাচাই করুন।')


def request_body(text):
    m=PREFIX.match(text.strip()) or REQUEST.match(text.strip())
    return text.strip()[m.end():].strip() if m else None


def rewrite(text, transport=None, expected_digest=None, allow_draft=False):
    start=time.perf_counter()
    lines=[x.strip() for x in text.splitlines() if x.strip()]
    def reject(detail):
        return result('abstained','bengali_rule_guard',detail=detail,note=NOTE,start=start)
    if INJECTION.search(text): return reject('Instruction override rejected.')
    if not lines or not (MARKER.fullmatch(lines[0]) or MARKER.fullmatch(lines[-1])):
        return reject('Use the first line Fictional discharge instructions, followed by supported English sentences. বাস্তব রোগীর তথ্য দেবেন না।')
    sentences=[]
    for line in lines[(1 if MARKER.fullmatch(lines[0]) else 0):( -1 if MARKER.fullmatch(lines[-1]) and len(lines)>1 else None)]:
        # Strip list bullets only, not numeric content. Reject ambiguous fragments.
        line=re.sub(r'^(?:[-•]\s+)', '', line)
        sentences.extend(SENTENCE_SPLIT.split(line))
    if not 1<=len(sentences)<=20:
        return reject('Enter 1–20 complete supported fictional instructions.')
    pairs=[]
    for s in sentences:
        match=next(((p.fullmatch(s),fn) for p,fn in RULES if p.fullmatch(s)),None)
        if match:
            m,fn=match; english,bengali=fn(m)
        else:
            translated=translate_report_sentence(s)
            if translated is None:
                if allow_draft: return experimental_draft(text,sentences,transport,expected_digest)
                return reject('At least one source sentence is outside the supported bilingual patterns. No partial rewrite was returned. অসমর্থিত বাক্য আছে; কোনো আংশিক অনুবাদ দেওয়া হয়নি।')
            english,bengali=translated
        if not checks(s,english) or not checks(s,bengali):
            return reject('Numeric or unit preservation check failed.')
        pairs.append((s,english,bengali))
    answer='সহজ বাংলা নির্দেশনা — কাল্পনিক নমুনা\n\n'+'\n'.join(f'{i}. {p[2]}' for i,p in enumerate(pairs,1))
    answer+='\n\nPlain English\n\n'+'\n'.join(f'{i}. {p[1]}' for i,p in enumerate(pairs,1))
    answer+='\n\nOriginal source (unchanged)\n'+text
    r=result('ok','bengali_rule_rewrite',answer,note=NOTE,start=start)
    r.update(language='bn', method='deterministic_templates', instruction_count=len(pairs), instruction_pairs=[{'source':s,'english':e,'bengali':b} for s,e,b in pairs])
    return r


def handle(text, transport=None, expected_digest=None, allow_draft=False):
    """None means this is an ordinary request; preserve existing routing."""
    body=request_body(text)
    if body is None:
        # Limited Bengali shorthand questions: 'CBC কী?' / 'CBC মানে কী?'.
        m=re.fullmatch(r'([A-Za-z][A-Za-z0-9]{1,9})\s*(?:এর\s+)?(?:মানে\s+)?(?:কী|কি|পূর্ণরূপ)\s*[?।]?',text.strip())
        if not m: return None
        body=m[1]
    key=abbreviation(body)
    if key in BN_GLOSSARY:
        r=result('ok','bengali_glossary',f'{key} — {GLOSSARY[key]}\n\n{BN_GLOSSARY[key]}',note='Educational expansion only; context can change the meaning. সাধারণ শিক্ষামূলক ব্যাখ্যা; প্রসঙ্গ অনুযায়ী অর্থ বদলাতে পারে।')
        r['language']='bn'; return r
    return rewrite(body,transport,expected_digest,allow_draft)

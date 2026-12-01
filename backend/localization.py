"""Exact short-question routing and source-preserving document localization."""
import re
from response_logic import GLOSSARY
from bengali_support import BN_GLOSSARY

# Only exact educational question forms, not arbitrary medical sentences.
TOPICS = {
 'bn': {'ডায়াবেটিস':'diabetes','ডায়াবেটিস':'diabetes','মধুমেহ':'diabetes','হাঁপানি':'asthma','অ্যাজমা':'asthma','উচ্চ রক্তচাপ':'hypertension','রক্তচাপ':'blood pressure','রক্তাল্পতা':'anemia','অ্যানিমিয়া':'anemia','নিউমোনিয়া':'pneumonia','মাইগ্রেন':'migraine'},
 'hi': {'मधुमेह':'diabetes','डायबिटीज':'diabetes','अस्थमा':'asthma','दमा':'asthma','उच्च रक्तचाप':'hypertension','रक्तचाप':'blood pressure','एनीमिया':'anemia','निमोनिया':'pneumonia','माइग्रेन':'migraine'},
}

def english_query(text, lang):
    if lang not in TOPICS: return None
    q=' '.join(text.strip().rstrip('?।!').split())
    tail=r'\s*(?:কী|কি|মানে কী|মানে কি|এর পূর্ণরূপ কী|এর সম্পূর্ণ নাম কী)' if lang=='bn' else r'\s*(?:क्या है|का मतलब क्या है|का पूरा नाम क्या है)'
    for term,eng in TOPICS[lang].items():
        if re.fullmatch(re.escape(term)+tail,q): return 'What is '+eng+'?'
    match=re.fullmatch(r'([A-Za-z][A-Za-z0-9]{1,9})\s*[-–]?'+tail,q)
    if match and match[1].upper() in GLOSSARY: return match[1].upper()
    return None

HEADINGS={
 'Fictional report — extracted information (not clinically interpreted)': ('কাল্পনিক রিপোর্ট — সংগৃহীত তথ্য (চিকিৎসাগত ব্যাখ্যা নয়)','काल्पनिक रिपोर्ट — निकाली गई जानकारी (चिकित्सकीय व्याख्या नहीं)'),
 'Report details': ('রিপোর্টের বিবরণ','रिपोर्ट का विवरण'),
 'Explicitly labeled results': ('স্পষ্টভাবে লেখা পরীক্ষার ফল','स्पष्ट रूप से लिखे गए परीक्षण परिणाम'),
 'Possible table result tokens — unverified, compare with original image': ('টেবিলের সম্ভাব্য ফল — যাচাই করা হয়নি, মূল ছবির সঙ্গে মিলিয়ে দেখুন','तालिका के संभावित परिणाम — अप्रमाणित, मूल चित्र से मिलाएँ'),
 'Check these source lines manually — columns or value format are unclear': ('এই মূল লাইনগুলি নিজে যাচাই করুন — কলাম বা মানের বিন্যাস অস্পষ্ট','इन मूल पंक्तियों को स्वयं जाँचें — कॉलम या मान का प्रारूप अस्पष्ट है'),
 'Common abbreviations': ('প্রচলিত সংক্ষিপ্ত রূপ','सामान्य संक्षिप्त रूप'),
 'Other original source lines': ('মূল লেখার অন্যান্য লাইন','मूल पाठ की अन्य पंक्तियाँ'),
 'No unambiguous labeled result was parsed. Use the source lines above; do not infer missing decimal points or units.': ('কোনো দ্ব্যর্থহীন ফল আলাদা করা যায়নি। ওপরের মূল লাইনগুলি দেখুন; অনুপস্থিত দশমিক বা একক অনুমান করবেন না।','कोई स्पष्ट परिणाम अलग नहीं किया गया। ऊपर मूल पंक्तियाँ देखें; दशमलव या इकाई का अनुमान न लगाएँ।'),
 'Matching source lines (not interpreted):': ('মিলে যাওয়া মূল লাইন (ব্যাখ্যা করা হয়নি):','मिलती हुई मूल पंक्तियाँ (व्याख्या नहीं की गई):'),
}
DOCUMENT_NOTE={'bn':'শিরোনাম বাংলায়; মূল OCR লাইন, সংখ্যাগুলি ও একক অপরিবর্তিত ইংরেজিতে রাখা হয়েছে। এটি সম্পূর্ণ অনুবাদ নয়। মূল ছবির সঙ্গে যাচাই করুন। শুধু ছোট কাল্পনিক লেখার অনুবাদের জন্য Translate text নির্বাচন করুন।','hi':'शीर्षक हिंदी में हैं; मूल OCR पंक्तियाँ, संख्याएँ और इकाइयाँ अंग्रेज़ी में अपरिवर्तित हैं। यह पूर्ण अनुवाद नहीं है। मूल चित्र से जाँचें। केवल छोटे काल्पनिक पाठ के अनुवाद के लिए Translate text चुनें।'}

def localize_document(text,lang):
    # Only generated headings; never replace a source line or any field value.
    idx=0 if lang=='bn' else 1
    return '\n'.join(HEADINGS[line][idx] if line in HEADINGS else line for line in text.split('\n'))

HI_GLOSSARY={'CBC':'पूर्ण रक्त गणना','ECG':'विद्युत हृदयलेख','EKG':'विद्युत हृदयलेख','EEG':'मस्तिष्क की विद्युत गतिविधि दर्ज करने की जाँच','MRI':'चुंबकीय अनुनाद इमेजिंग','CT':'कंप्यूटेड टोमोग्राफी','WBC':'श्वेत रक्त कोशिका','RBC':'लाल रक्त कोशिका','HB':'हीमोग्लोबिन','HGB':'हीमोग्लोबिन','PLT':'प्लेटलेट गणना'}

def localize_glossary(english,lang):
    matches=[k for k,v in GLOSSARY.items() if v.casefold()==english.strip().casefold()]
    if not matches: return None
    key=matches[0]; value=(BN_GLOSSARY if lang=='bn' else HI_GLOSSARY).get(key)
    return english+'\n\n'+value if value else None

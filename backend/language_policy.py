"""Bound multilingual processing to short requests; retain English evidence."""
import re

MAX_WORDS = 50
MAX_CHARS = 320


def is_long(text):
    text = text.strip()
    return len(text) > MAX_CHARS or len(text.split()) > MAX_WORDS


# Exact translations of complete introductory sentences observed in the app's
# MedlinePlus reference output. Used only when the source sentence matches.
# These are educational translations, not independent clinical validation.
EXACT_TRANSLATIONS = {
    'Diabetes, also known as diabetes mellitus, is a disease in which your blood glucose, or blood sugar, levels are too high.': {
        'bn': 'ডায়াবেটিস, যা ডায়াবেটিস মেলিটাস নামেও পরিচিত, এমন একটি রোগ যাতে রক্তে গ্লুকোজ বা রক্তে শর্করার মাত্রা খুব বেশি থাকে।',
        'hi': 'मधुमेह, जिसे डायबिटीज मेलिटस भी कहा जाता है, एक ऐसी बीमारी है जिसमें रक्त में ग्लूकोज़ या रक्त शर्करा का स्तर बहुत अधिक होता है।',
    },
    'Asthma is a chronic (long-term) lung disease.': {
        'bn': 'হাঁপানি ফুসফুসের একটি দীর্ঘস্থায়ী রোগ।',
        'hi': 'अस्थमा फेफड़ों की एक दीर्घकालिक बीमारी है।',
    },
}


def reference_excerpt(text):
    """Extract one complete opening sentence, never cut a numeric value.

    Restrict to an introductory question heading or an exact known opening.
    Never extract medication instructions or a sentence from the middle of a
    report. The caller retains the full source and citation separately.
    """
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    if not lines:
        return None
    if re.fullmatch(r'(?:What (?:is|are) .+\?|.+ overview)', lines[0], re.I):
        lines.pop(0)
    elif not any(lines[0].startswith(k) for k in EXACT_TRANSLATIONS):
        return None
    if not lines:
        return None
    first = re.split(r'(?<=[.!?])\s+', lines[0], maxsplit=1)[0]
    if not first.endswith('.') or is_long(first):
        return None
    if re.search(r'\b(?:dose|dosage|take|inject|prescribed|mg|mL|treatment|treatments)\b', first, re.I):
        return None
    return first

"""
Language registry for the 22 official Indian languages + English.

Each entry contains:
    code   : short ISO-style code used inside super-nova ('hi', 'ta', ...)
    name   : English display name
    native : self-name in the native script
    script : human-readable script name
    it2    : IndicTrans2 language tag (e.g. 'hin_Deva')

Lookups in `get_language` accept short code, English name, or native name
(case-insensitive).
"""

from typing import Optional, Dict, List


LANGUAGES: Dict[str, Dict[str, str]] = {
    "en":  {"name": "English",   "native": "English",      "script": "Latin",      "it2": "eng_Latn"},
    "hi":  {"name": "Hindi",     "native": "हिन्दी",         "script": "Devanagari", "it2": "hin_Deva"},
    "bn":  {"name": "Bengali",   "native": "বাংলা",         "script": "Bengali",    "it2": "ben_Beng"},
    "ta":  {"name": "Tamil",     "native": "தமிழ்",         "script": "Tamil",      "it2": "tam_Taml"},
    "te":  {"name": "Telugu",    "native": "తెలుగు",         "script": "Telugu",     "it2": "tel_Telu"},
    "kn":  {"name": "Kannada",   "native": "ಕನ್ನಡ",         "script": "Kannada",    "it2": "kan_Knda"},
    "ml":  {"name": "Malayalam", "native": "മലയാളം",       "script": "Malayalam",  "it2": "mal_Mlym"},
    "mr":  {"name": "Marathi",   "native": "मराठी",         "script": "Devanagari", "it2": "mar_Deva"},
    "gu":  {"name": "Gujarati",  "native": "ગુજરાતી",       "script": "Gujarati",   "it2": "guj_Gujr"},
    "pa":  {"name": "Punjabi",   "native": "ਪੰਜਾਬੀ",        "script": "Gurmukhi",   "it2": "pan_Guru"},
    "or":  {"name": "Odia",      "native": "ଓଡ଼ିଆ",         "script": "Odia",       "it2": "ory_Orya"},
    "as":  {"name": "Assamese",  "native": "অসমীয়া",       "script": "Bengali",    "it2": "asm_Beng"},
    "ur":  {"name": "Urdu",      "native": "اردو",         "script": "Arabic",     "it2": "urd_Arab"},
    "ne":  {"name": "Nepali",    "native": "नेपाली",         "script": "Devanagari", "it2": "npi_Deva"},
    "sd":  {"name": "Sindhi",    "native": "سنڌي",         "script": "Arabic",     "it2": "snd_Arab"},
    "ks":  {"name": "Kashmiri",  "native": "کٲشُر",        "script": "Arabic",     "it2": "kas_Arab"},
    "sa":  {"name": "Sanskrit",  "native": "संस्कृतम्",      "script": "Devanagari", "it2": "san_Deva"},
    "mai": {"name": "Maithili",  "native": "मैथिली",         "script": "Devanagari", "it2": "mai_Deva"},
    "kok": {"name": "Konkani",   "native": "कोंकणी",        "script": "Devanagari", "it2": "gom_Deva"},
    "doi": {"name": "Dogri",     "native": "डोगरी",         "script": "Devanagari", "it2": "doi_Deva"},
    "brx": {"name": "Bodo",      "native": "बड़ो",          "script": "Devanagari", "it2": "brx_Deva"},
    "mni": {"name": "Manipuri",  "native": "ꯃꯩꯇꯩꯂꯣꯟ",     "script": "Meetei",     "it2": "mni_Mtei"},
    "sat": {"name": "Santali",   "native": "ᱥᱟᱱᱛᱟᱲᱤ",      "script": "Ol Chiki",   "it2": "sat_Olck"},
}


# Reverse indices for fast lookup
_BY_NAME = {v["name"].lower(): k for k, v in LANGUAGES.items()}
_BY_NATIVE = {v["native"].lower(): k for k, v in LANGUAGES.items()}
_BY_IT2 = {v["it2"].lower(): k for k, v in LANGUAGES.items()}


def get_language(code_or_name: str) -> Optional[Dict[str, str]]:
    """Resolve a language by short code, English name, native name, or it2 tag.

    Returns the language dict augmented with its 'code' key, or None if unknown.
    """
    if not code_or_name:
        return None
    key = str(code_or_name).strip().lower()

    if key in LANGUAGES:
        out = dict(LANGUAGES[key])
        out["code"] = key
        return out

    for table in (_BY_NAME, _BY_NATIVE, _BY_IT2):
        if key in table:
            code = table[key]
            out = dict(LANGUAGES[code])
            out["code"] = code
            return out

    return None


def list_languages() -> str:
    """Return a human-readable formatted table of all supported languages."""
    lines = []
    header = f"{'Code':<5} {'Name':<12} {'Native':<14} {'Script':<12} {'IT2 tag'}"
    lines.append(header)
    lines.append("-" * len(header))
    for code, info in LANGUAGES.items():
        lines.append(
            f"{code:<5} {info['name']:<12} {info['native']:<14} "
            f"{info['script']:<12} {info['it2']}"
        )
    return "\n".join(lines)


def supported_codes() -> List[str]:
    """Return the list of supported short language codes."""
    return list(LANGUAGES.keys())


def to_it2(code: str) -> Optional[str]:
    """Short code -> IndicTrans2 tag, e.g. 'hi' -> 'hin_Deva'."""
    info = get_language(code)
    return info["it2"] if info else None

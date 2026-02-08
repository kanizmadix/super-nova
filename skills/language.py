"""
Language-aware skill helpers: greetings, currency, time-by-city, number→words.

These are pure-Python and don't require the heavy indic stack. Functions
soft-import indic helpers when available; otherwise they fall back to
sensible English defaults.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional


# -----------------------------------------------------------------------------
# Greetings
# -----------------------------------------------------------------------------
# Hand-curated friendly greetings for the languages we have script support for.
_GREETINGS = {
    "en":  "Hello! How can I help you?",
    "hi":  "नमस्ते! मैं आपकी कैसे मदद कर सकती हूँ?",
    "bn":  "নমস্কার! আমি কীভাবে সাহায্য করতে পারি?",
    "ta":  "வணக்கம்! நான் எப்படி உதவ முடியும்?",
    "te":  "నమస్కారం! నేను మీకు ఎలా సహాయం చేయగలను?",
    "kn":  "ನಮಸ್ಕಾರ! ನಾನು ಹೇಗೆ ಸಹಾಯ ಮಾಡಬಹುದು?",
    "ml":  "നമസ്കാരം! എനിക്ക് നിങ്ങളെ എങ്ങനെ സഹായിക്കാം?",
    "mr":  "नमस्कार! मी तुमची कशी मदत करू शकते?",
    "gu":  "નમસ્તે! હું તમારી કેવી રીતે મદદ કરી શકું?",
    "pa":  "ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਤੁਹਾਡੀ ਕਿਵੇਂ ਮਦਦ ਕਰ ਸਕਦੀ ਹਾਂ?",
    "or":  "ନମସ୍କାର! ମୁଁ କିପରି ସାହାଯ୍ୟ କରିପାରିବି?",
    "as":  "নমস্কাৰ! মই কেনেকৈ সহায় কৰিব পাৰোঁ?",
    "ur":  "السلام علیکم! میں آپ کی کیسے مدد کر سکتی ہوں؟",
    "ne":  "नमस्ते! म कसरी सहायता गर्न सक्छु?",
    "sa":  "नमो नमः! कथं साहाय्यं करोमि?",
}


def multilingual_greeting(language: Optional[str] = None) -> str:
    """Return a greeting in the given language code.

    If language is None, reads the active language from skills.multilingual.
    Falls back to English when the language is unknown.
    """
    if not language:
        try:
            from skills.multilingual import get_active_language
            language = get_active_language()
        except Exception:
            language = "en"
    code = (language or "en").strip().lower()
    return _GREETINGS.get(code, _GREETINGS["en"])


# -----------------------------------------------------------------------------
# Currency conversion
# -----------------------------------------------------------------------------
# Approximate static rates relative to USD.
# Last updated: 2024-09-15. These are NOT live FX rates — for indicative use only.
_CURRENCY_RATES_USD = {
    "USD": 1.0,
    "INR": 83.50,
    "EUR": 0.91,
    "GBP": 0.77,
    "JPY": 147.0,
}

_CURRENCY_RATES_DATE = "2024-09-15"

_CURRENCY_ALIASES = {
    "USD": "USD", "DOLLAR": "USD", "DOLLARS": "USD", "$": "USD",
    "INR": "INR", "RUPEE": "INR", "RUPEES": "INR", "RS": "INR", "₹": "INR",
    "EUR": "EUR", "EURO": "EUR", "EUROS": "EUR", "€": "EUR",
    "GBP": "GBP", "POUND": "GBP", "POUNDS": "GBP", "£": "GBP",
    "JPY": "JPY", "YEN": "JPY", "¥": "JPY",
}


def _normalize_currency(c: str) -> Optional[str]:
    if not c:
        return None
    return _CURRENCY_ALIASES.get(str(c).strip().upper())


def currency_convert(amount: float, from_curr: str, to_curr: str) -> str:
    """Convert amount from one currency to another using static rates.

    Note: Rates are hard-coded approximations dated _CURRENCY_RATES_DATE.
    """
    try:
        amt = float(amount)
    except (TypeError, ValueError):
        return "I need a numeric amount to convert."
    src = _normalize_currency(from_curr)
    dst = _normalize_currency(to_curr)
    if not src:
        return f"I don't recognize the currency {from_curr}."
    if not dst:
        return f"I don't recognize the currency {to_curr}."
    if src == dst:
        return f"{amt:.2f} {src} is {amt:.2f} {dst}."

    usd = amt / _CURRENCY_RATES_USD[src]
    out = usd * _CURRENCY_RATES_USD[dst]
    return (
        f"{amt:.2f} {src} is approximately {out:,.2f} {dst} "
        f"(rate as of {_CURRENCY_RATES_DATE})."
    )


# -----------------------------------------------------------------------------
# Time in city
# -----------------------------------------------------------------------------
# Common city -> IANA timezone map. Falls through to pytz lookup.
_CITY_TZ = {
    "mumbai": "Asia/Kolkata",
    "delhi": "Asia/Kolkata",
    "bangalore": "Asia/Kolkata",
    "bengaluru": "Asia/Kolkata",
    "chennai": "Asia/Kolkata",
    "kolkata": "Asia/Kolkata",
    "hyderabad": "Asia/Kolkata",
    "pune": "Asia/Kolkata",
    "new york": "America/New_York",
    "nyc": "America/New_York",
    "san francisco": "America/Los_Angeles",
    "los angeles": "America/Los_Angeles",
    "london": "Europe/London",
    "paris": "Europe/Paris",
    "berlin": "Europe/Berlin",
    "tokyo": "Asia/Tokyo",
    "singapore": "Asia/Singapore",
    "dubai": "Asia/Dubai",
    "sydney": "Australia/Sydney",
    "moscow": "Europe/Moscow",
    "beijing": "Asia/Shanghai",
    "shanghai": "Asia/Shanghai",
    "hong kong": "Asia/Hong_Kong",
    "toronto": "America/Toronto",
    "chicago": "America/Chicago",
}


def time_in_city(city: str) -> str:
    """Return current time in the named city using pytz."""
    if not city:
        return "Which city's time would you like?"
    key = city.strip().lower()
    tz_name = _CITY_TZ.get(key)
    try:
        import pytz  # type: ignore
    except ImportError:
        return (
            "I need pytz to look up city times. "
            "Run: pip install pytz"
        )

    if tz_name is None:
        # Try a direct match against pytz timezone names.
        for name in pytz.all_timezones:
            if name.lower().endswith("/" + key.replace(" ", "_")):
                tz_name = name
                break

    if tz_name is None:
        return f"I don't know the timezone for {city}."

    try:
        tz = pytz.timezone(tz_name)
        now = datetime.now(tz)
        return f"It's {now.strftime('%I:%M %p')} in {city.title()} ({tz_name})."
    except Exception as e:
        return f"Could not get time for {city}: {e}"


# -----------------------------------------------------------------------------
# Number to words
# -----------------------------------------------------------------------------
_EN_ONES = [
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
    "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
    "sixteen", "seventeen", "eighteen", "nineteen",
]
_EN_TENS = [
    "", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
    "eighty", "ninety",
]


def _en_below_thousand(n: int) -> str:
    if n < 20:
        return _EN_ONES[n]
    if n < 100:
        t, o = divmod(n, 10)
        return _EN_TENS[t] + ("" if o == 0 else " " + _EN_ONES[o])
    h, rest = divmod(n, 100)
    s = _EN_ONES[h] + " hundred"
    if rest:
        s += " " + _en_below_thousand(rest)
    return s


def _en_number(n: int) -> str:
    if n == 0:
        return "zero"
    sign = ""
    if n < 0:
        sign = "negative "
        n = -n
    parts = []
    # Use the short scale: thousand, million, billion, trillion.
    scales = [
        (1_000_000_000_000, "trillion"),
        (1_000_000_000, "billion"),
        (1_000_000, "million"),
        (1_000, "thousand"),
    ]
    for value, name in scales:
        if n >= value:
            count, n = divmod(n, value)
            parts.append(_en_below_thousand(count) + " " + name)
    if n > 0:
        parts.append(_en_below_thousand(n))
    return sign + " ".join(parts)


# Hindi: very small lookup for the units used most in commands.
_HI_BELOW_100 = {
    0: "शून्य", 1: "एक", 2: "दो", 3: "तीन", 4: "चार", 5: "पाँच", 6: "छह",
    7: "सात", 8: "आठ", 9: "नौ", 10: "दस", 11: "ग्यारह", 12: "बारह",
    13: "तेरह", 14: "चौदह", 15: "पंद्रह", 16: "सोलह", 17: "सत्रह",
    18: "अठारह", 19: "उन्नीस", 20: "बीस", 30: "तीस", 40: "चालीस",
    50: "पचास", 60: "साठ", 70: "सत्तर", 80: "अस्सी", 90: "नब्बे",
    100: "सौ",
}


def _hi_number(n: int) -> str:
    if n < 0:
        return "ऋण " + _hi_number(-n)
    if n in _HI_BELOW_100:
        return _HI_BELOW_100[n]
    if n < 100:
        # Approximate: tens + ones (formal compound forms vary; this is readable)
        t = (n // 10) * 10
        o = n % 10
        return _HI_BELOW_100.get(t, str(t)) + " " + _HI_BELOW_100.get(o, str(o))
    if n < 1000:
        h, rest = divmod(n, 100)
        prefix = _HI_BELOW_100.get(h, str(h)) + " सौ"
        return prefix if rest == 0 else prefix + " " + _hi_number(rest)
    # Indian numbering: thousand (हज़ार), lakh (लाख), crore (करोड़)
    if n < 100_000:
        k, rest = divmod(n, 1000)
        prefix = _hi_number(k) + " हज़ार"
        return prefix if rest == 0 else prefix + " " + _hi_number(rest)
    if n < 10_000_000:
        l, rest = divmod(n, 100_000)
        prefix = _hi_number(l) + " लाख"
        return prefix if rest == 0 else prefix + " " + _hi_number(rest)
    c, rest = divmod(n, 10_000_000)
    prefix = _hi_number(c) + " करोड़"
    return prefix if rest == 0 else prefix + " " + _hi_number(rest)


def number_to_words(n, language: str = "en") -> str:
    """Convert an integer-like value to spoken words in the chosen language.

    Supported languages: 'en' (English) and 'hi' (Hindi). Anything else
    falls back to English with a notice.
    """
    try:
        n_int = int(str(n).strip())
    except Exception:
        return "I need an integer to convert to words."

    code = (language or "en").strip().lower()
    if code == "hi":
        return _hi_number(n_int)
    if code == "en":
        return _en_number(n_int)
    # Unsupported — fall back to English with a friendly notice.
    return _en_number(n_int) + f"  (number-to-words for {code} not yet supported)"

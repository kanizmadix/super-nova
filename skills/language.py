"""Language conveniences: numbers, currency, time."""


def number_to_words(n, lang="en"):
    return str(n)


def format_currency(amount, lang="en"):
    return f"{amount}"


def format_time(t, lang="en"):
    return t.strftime("%H:%M")

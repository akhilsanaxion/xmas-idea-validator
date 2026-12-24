"""Checks on a finished report, made by plain Python and not by the model. Ready-made: you do not need to change this file."""
import re

SHORT_FORMS = ("rs.", "dr.", "mr.", "ms.", "no.", "vs.", "e.g.", "i.e.", "approx.", "st.", "etc.")


def same_page(url):
    """One form for one address, so that http/https, www and a last slash do not matter."""
    address = str(url).split("#")[0].strip()
    return re.sub(r"^https?://(www\.)?", "", address, flags=re.I).rstrip("/")


def links_in(page):
    """Every address written in the text of a page."""
    return {same_page(address.rstrip(".,;:!?")) for address in re.findall(r"https?://[^\s<>()\[\]\"'|]+", str(page))}


def first_sentences(text, most=3):
    """The model sometimes writes more sentences than it was asked for."""
    sentences = []
    for piece in re.split(r"(?<=[.!?])\s+", str(text).strip()):
        if sentences and (sentences[-1].lower().endswith(SHORT_FORMS) or piece[:1].islower()):
            sentences[-1] += " " + piece  # "Rs. 500" is not the end of a sentence
        else:
            sentences.append(piece)
    return " ".join(sentences[:most])


def _parts(text):
    """ "Galaxy M35" and "galaxy m 35" give the same parts."""
    return re.findall(r"[a-z]+|\d+", str(text).lower())


def names_product(name, text):
    """True when the text names this product: every number in the name and most of its words."""
    wanted, there = _parts(re.split(r"[(,|]", str(name))[0]), set(_parts(text))
    letters = [part for part in wanted if not part.isdigit()]
    if not wanted or any(part.isdigit() and part not in there for part in wanted):
        return False
    return not letters or sum(part in there for part in letters) >= 0.7 * len(letters)


def prices(text):
    """The prices in a line, as plain numbers: "₹59,400" gives "59400"."""
    found = re.findall(r"(?:₹|\brs\.?|\binr)\s*([\d,]*\d)", str(text), re.I) + re.findall(r"([\d,]*\d)\s*rupees", str(text), re.I)
    return list(dict.fromkeys(price.replace(",", "") for price in found))


def missing_prices(facts, page):
    """The prices in the facts that the page does not show."""
    there = {number.replace(",", "") for number in re.findall(r"\d[\d,]*", str(page))}
    return [price for price in prices(facts) if price not in there]


def around(name, page, size=1800):
    """The part of a long page where the product is named most closely."""
    page, words = str(page), [w for w in re.split(r"[(,|]", str(name))[0].split() if w]
    for many in range(len(words), 0, -1):
        at = page.lower().find(" ".join(words[:many]).lower())
        if at >= 0:
            return page[max(0, at - 200): at + size]
    return page[:size]

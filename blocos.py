"""How a Writings-Database file is split into blocks, and how each block is hashed.

A block is the visible text between two block-level tags (paragraph breaks, headings, list items,
footnote lines). The hash covers only that text: tags removed, entities decoded, Unicode NFC,
whitespace collapsed. A change in markup alone does not change any hash.
"""
import re, html, hashlib, unicodedata

QUEBRA = re.compile(r'<(?:/?(?:p|br|div|h[1-6]|li|ul|ol|section|article|hr|blockquote|tr|td|th|table|center|pre|dd|dt|dl)\b)[^>]*>', re.I)
FORA = re.compile(r'<(script|style|head)\b.*?</\1\s*>|<!--.*?-->|<!\w[^>]*>', re.I | re.S)
NOTA = re.compile(r'<sup\b[^>]*>.*?</sup\s*>', re.I | re.S)   # footnote calls are numbers, not text


def blocos(doc):
    doc = NOTA.sub('', FORA.sub(' ', doc))
    out = []
    for parte in QUEBRA.split(doc):
        t = html.unescape(re.sub(r'<[^>]*>', '', parte))
        t = re.sub(r'\s+', ' ', unicodedata.normalize('NFC', t).replace('\xa0', ' ')).strip()
        if re.search(r'\w', t): out.append(t)
    return out


def hash_bloco(t):
    return hashlib.sha256(t.encode('utf8')).hexdigest()[:12]

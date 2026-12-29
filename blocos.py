"""How a Writings-Database file is split into blocks, and how each block is hashed.

A block is the visible text between two block-level tags (paragraph breaks, headings, list items,
footnote lines). The hash covers only that text: tags removed, entities decoded, Unicode NFC,
whitespace collapsed. A change in markup alone does not change any hash.

Footnotes: a call (<sup>) is hashed as CALL without its number, so adding, deleting or moving a call
is seen. A note's own number is left out, so inserting one note does not flag every later note.
"""
import re, html, hashlib, unicodedata

QUEBRA = re.compile(r'<(?:/?(?:p|br|div|h[1-6]|li|ul|ol|section|article|hr|blockquote|tr|td|th|table|center|pre|dd|dt|dl)\b)[^>]*>', re.I)
FORA = re.compile(r'<(script|style|head)\b.*?</\1\s*>|<!--.*?-->|<!\w[^>]*>', re.I | re.S)
NOTA = re.compile(r'<sup\b[^>]*>.*?</sup\s*>', re.I | re.S)                             # footnote call
NUMERO = re.compile(r'<a\b[^>]*href="#r\d+(?:-\d+)?"[^>]*>[^<]*</a>', re.I)              # a note's own number
CALL = '\u203b'
# Present only in the Portuguese file, so ignored when the two files are compared.
AVISO = re.compile(r'\s*<i class="pt-note">.*?</i>\s*<br\s*/?>\s*<br\s*/?>', re.I | re.S)


def _apaga(m):                       # same length, so positions in the file stay valid
    return ' ' * len(m[0])


def _texto(parte):
    t = NUMERO.sub('', NOTA.sub(CALL, parte))
    t = html.unescape(re.sub(r'<[^>]*>', '', t))
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', t).replace('\xa0', ' ')).strip()


def segmentos(doc):
    """[(start, end, text)] for every block: doc[start:end] is its HTML."""
    limpo = FORA.sub(_apaga, AVISO.sub(_apaga, doc))
    cortes = [0] + [p for m in QUEBRA.finditer(limpo) for p in m.span()] + [len(limpo)]
    out = []
    for a, b in zip(cortes[::2], cortes[1::2]):
        t = _texto(limpo[a:b])
        if re.search(r'\w', t): out.append((a, b, t))
    return out


def blocos(doc):
    return [t for _, _, t in segmentos(doc)]


def hash_bloco(t):
    return hashlib.sha256(t.encode('utf8')).hexdigest()[:12]


def etiquetas(doc):
    """The sequence of tags. The Portuguese file must have the same one as the English."""
    doc = re.sub(r'(<article\b[^>]*?)\s+lang="[^"]*"', r'\1', AVISO.sub('', doc))
    return re.findall(r'<[^>]+>', doc)

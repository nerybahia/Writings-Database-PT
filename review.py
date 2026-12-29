"""AI review of a Portuguese file against the English, in rounds. No model is called here: this script
prepares what the reviewer reads and applies its fixes safely. The steps are in REVIEW.md.

  python review.py lint   "Didache/Didache.html"             free checks (names, omissions, leftovers)
  python review.py bundle "Didache/Didache.html" --round 1   write the bundles for the reviewers
  python review.py check  "Didache/Didache.html" --round 1   check the findings files, change nothing
  python review.py apply  "Didache/Didache.html" --round 1   apply the fixes that are safe

All take --en ../Writings-Database (otherwise the English comes from GitHub). Work files go to review/,
which git ignores. Adapted from validate.py in HistoricalChristianFaith/Translation-Tools (CC0).
"""
import argparse, collections, csv, glob, html, json, os, re, sys
RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
from blocos import AVISO, segmentos, etiquetas
from ingles import ler, conferir_clone
from sync import rotular

CHAMADA = re.compile(r'<sup><a href="#fn([\d-]+)" id="r([\d-]+)">([^<]*)</a></sup>')
CURTA = re.compile(r'\[\^([\d-]+)\]')
ROTULO = re.compile(r'<a href="#r(\d+)(?:-\d+)?"')
CATEGORIAS = {'omission', 'addition', 'mistranslation', 'name', 'term', 'untranslated', 'grammar', 'inconsistency'}
GRAVIDADES = {'significant', 'moderate', 'minor'}
PALAVRAS = 2200                                  # English body words per bundle


# --- Reading the two files -------------------------------------------------------------

def mostrar(h):
    """Block HTML as the reviewer sees it: footnote calls as [^5], everything else as it is."""
    return CHAMADA.sub(lambda m: f'[^{m[1]}]' if m[1] == m[2] == m[3] else m[0], h).strip()


def voltar(t):
    return CURTA.sub(r'<sup><a href="#fn\1" id="r\1">\1</a></sup>', t)


def limpo(h):
    return html.unescape(re.sub(r'<[^>]*>', '', CURTA.sub('', mostrar(h)))).replace('\xa0', ' ').strip()


def abrir(rel, local):
    if not os.path.exists(os.path.join(RAIZ, rel + '.sync.json')): sys.exit('no manifest yet: run sync.py with --commit first')
    man = json.load(open(os.path.join(RAIZ, rel + '.sync.json'), encoding='utf8'))
    en = ler(rel, local, man['commit'])
    pt = AVISO.sub('', open(os.path.join(RAIZ, rel), encoding='utf8', newline='').read())   # the reader note is not reviewed
    if en is None: sys.exit(f'no English file at commit {man["commit"]}')
    a, b = [en[i:j] for i, j, _ in segmentos(en)], [pt[i:j] for i, j, _ in segmentos(pt)]
    if len(a) != len(b): sys.exit(f'{rel}: {len(b)} blocks, the English has {len(a)}')
    return en, pt, a, b, man.get('review')


def glossario():
    with open(os.path.join(RAIZ, 'glossary.tsv'), encoding='utf8') as f:
        return list(csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t'))


def numeros(t):
    """Every number, with Roman chapter numbers (lviii.) read as Arabic, since styles differ."""
    def arabico(m):
        v = [dict(i=1, v=5, x=10, l=50, c=100)[c] for c in m[1].lower()]
        return ' %d ' % sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))
    return sorted(re.findall(r'\d+', re.sub(r'(?<![\w.])([IVXLC]{2,}(?!\w)|(?:[ivxlc]{2,}|[ivx](?!\.e))(?=[.,;:)]))', arabico, t)))


# --- Free checks -----------------------------------------------------------------------

def lint(a, b):
    """[(block, check, message)]. These are places to look at, not proven errors."""
    out = []
    nomes = [(re.compile(g['english']), re.compile(g['accepted'], re.I), g) for g in glossario() if g['check'] == 'yes']
    vistos = collections.defaultdict(dict)
    for n, (x, y) in enumerate(zip(a, b), 1):
        ex, py = limpo(x), limpo(y)
        for en, pt, g in nomes:
            i, j = len(en.findall(ex)), len(pt.findall(py))
            if i > j: out.append((n, 'glossary', f'{g["english"]} x{i} in the English, "{g["portuguese"]}" x{j} in the Portuguese'))
        if len(ex) > 80 and not 0.75 <= len(py) / len(ex) <= 1.45:
            out.append((n, 'length', f'Portuguese is {len(py) / len(ex):.2f}x the English'))
        for f1, f2 in ('[]', '()'):
            if py.count(f1) != py.count(f2) and ex.count(f1) == ex.count(f2): out.append((n, 'brackets', f'unbalanced {f1}{f2}'))
        if ex.count('[') != py.count('['): out.append((n, 'brackets', f'{ex.count("[")} [ in the English, {py.count("[")} here'))
        if numeros(ex) != numeros(py): out.append((n, 'numbers', 'the numerals differ from the English'))
        for w in sorted(set(re.findall(r'\b[a-z]*(?:ingly|edly|tion|ness|ance|ship|ght|ould|ing)\b', py))):
            if re.search(rf'\b{w}\b', ex) and w not in ('chance', 'performance'): out.append((n, 'english', f'"{w}" left in English'))
        for w in re.findall(r'\b[a-zà-ú]+[A-ZÀ-Ú]{2,}\w*', py): out.append((n, 'debris', f'"{w}"'))
        if '*' in py and '*' not in ex: out.append((n, 'debris', 'Markdown asterisks'))
        if '\u00ad' in y and '\u00ad' not in x: out.append((n, 'debris', 'soft hyphen'))
        if re.search(r'\w\[\^[\d-]+\]\w', mostrar(y)) and not re.search(r'\w\[\^[\d-]+\]\w', mostrar(x)): out.append((n, 'debris', 'footnote call inside a word'))
        if re.search(r'<i>\s*</i>', y) and not re.search(r'<i>\s*</i>', x): out.append((n, 'debris', 'empty <i></i>'))
        chave = re.sub(r'\W+', ' ', ex).strip().lower()
        if len(chave) > 12: vistos[chave].setdefault(re.sub(r'\W+', ' ', py).strip().lower(), n)
    for formas in vistos.values():
        if len(formas) > 1: out.append((min(formas.values()), 'repeat', f'same English, different Portuguese: blocks {sorted(formas.values())}'))
    return sorted(out)


# --- Bundles ---------------------------------------------------------------------------

def pacotes(a):
    """Runs of body blocks, each with the notes it calls, so a note is read next to its text."""
    nota = {m[1]: i for i, x in enumerate(a) if (m := ROTULO.search(x))}
    corpo = [i for i in range(len(a)) if i not in nota.values()]
    grupos, atual, peso = [], [], 0
    for i in corpo:
        p = len(limpo(a[i]).split())
        if atual and peso + p > PALAVRAS: grupos.append(atual); atual, peso = [], 0
        atual.append(i); peso += p
    if atual: grupos.append(atual)
    out, usados = [], set()
    for g in grupos:
        ns = [nota[c] for i in g for c in CURTA.findall(mostrar(a[i])) if c in nota and nota[c] not in usados]
        ns = list(dict.fromkeys(ns)); usados |= set(ns); out.append((g, ns))
    out[-1][1].extend(i for i in nota.values() if i not in usados)
    return out


def pasta(rel, rodada):
    return os.path.join(RAIZ, 'review', os.path.splitext(rel)[0], f'round{rodada}')


def pendente(rel, k, rodada):
    """Does part k need this round? Everyone gets two; after that, only while serious findings remain."""
    if rodada <= 2: return True
    for r in range(rodada - 1, 0, -1):
        p = os.path.join(pasta(rel, r), f'part{k}.json')
        if os.path.exists(p):
            return any(x.get('severity') != 'minor' for x in json.load(open(p, encoding='utf8'))['findings'])
    return True


def bundle(rel, rodada, a, b):
    if rodada > 1 and not os.path.exists(os.path.join(pasta(rel, rodada - 1), 'applied')):
        sys.exit(f'apply round {rodada - 1} first')
    d = pasta(rel, rodada); os.makedirs(d, exist_ok=True)
    if glob.glob(os.path.join(d, '*.json')): sys.exit(f'{d} already has findings: use the next round number')
    regras = open(os.path.join(RAIZ, 'REVIEW.md'), encoding='utf8').read().split('<!-- reviewer -->')[1].strip()
    todos, avisos = ' '.join(map(limpo, a)), collections.defaultdict(list)
    for n, c, m in lint(a, b): avisos[n].append(f'{c}: {m}')
    termos = [f'- {g["english"]} -> {g["portuguese"]}' + (f' ({g["note"]})' if g['note'] else '')
              for g in glossario() if re.search(g['english'], todos)]
    escritos = 0
    for k, (corpo, notas) in enumerate(pacotes(a), 1):
        if not pendente(rel, k, rodada): print(f'part{k}: done, no serious finding last time'); continue
        escritos += 1
        linhas = [regras, '', '## Glossary', *termos, '', f'## Text: {rel}, part {k}', f'Write your findings to: {os.path.join(d, f"part{k}.json")}']
        for titulo, grupo in (('Body', corpo), ('Notes', notas)):
            linhas += ['', f'### {titulo}']
            for i in grupo:
                linhas += ['', f'@@ {i + 1} @@', 'EN: ' + mostrar(a[i]), 'PT: ' + mostrar(b[i])]
                linhas += [f'CHECK: {m}' for m in avisos[i + 1]]
        p = os.path.join(d, f'part{k}.md'); open(p, 'w', encoding='utf8').write('\n'.join(linhas) + '\n'); print(p)
    if not escritos: print(f'review finished: run sync.py "{rel}" --review ai --rounds {rodada - 1}')


# --- Findings --------------------------------------------------------------------------

def achados(rel, rodada):
    fs = sorted(glob.glob(os.path.join(glob.escape(pasta(rel, rodada)), 'part*.md')))
    if not fs: sys.exit('no bundles for this round')
    erros, itens = [], []
    for f in fs:
        p = f[:-3] + '.json'; nome = os.path.basename(p)
        permitidos = set(map(int, re.findall(r'^@@ (\d+) @@$', open(f, encoding='utf8').read(), re.M)))
        try: lista = json.load(open(p, encoding='utf8'))['findings']
        except FileNotFoundError: erros.append(f'{nome}: missing'); continue
        except (ValueError, KeyError, TypeError) as e: erros.append(f'{nome}: not valid ({e})'); continue
        if not isinstance(lista, list): erros.append(f'{nome}: "findings" is not a list'); continue
        for k, x in enumerate(lista, 1):
            onde = f'{nome} finding {k}'
            if not isinstance(x, dict) or x.get('block') not in permitidos: erros.append(f'{onde}: block is not in this part'); continue
            if x.get('severity') not in GRAVIDADES or x.get('category') not in CATEGORIAS: erros.append(f'{onde}: wrong severity or category'); continue
            fix = x.get('fix')
            if fix and not (isinstance(fix, dict) and all(isinstance(fix.get(c), str) and fix[c].strip() for c in ('old', 'new'))):
                erros.append(f'{onde}: "fix" needs "old" and "new", both non-empty text'); continue
            itens.append((onde, x))
    return erros, itens


def aplicar(en, pt, itens):
    """Applies every fix that is safe. A fix must match once in its block and keep every tag."""
    feitos, recusados = [], []
    for onde, x in itens:
        fix = x.get('fix')
        if not fix: recusados.append((onde, x, 'no fix given: decide by hand')); continue
        i, j, _ = segmentos(pt)[x['block'] - 1]
        h = pt[i:j]; vista = CHAMADA.sub(lambda m: f'[^{m[1]}]' if m[1] == m[2] == m[3] else m[0], h)
        old, new = fix['old'], fix['new']
        if not old or vista.count(old) != 1: recusados.append((onde, x, f'"old" found {vista.count(old) if old else 0} times in the block')); continue
        if len(limpo(new)) < 0.6 * len(limpo(old)) - 15: recusados.append((onde, x, 'removes a lot of text')); continue
        novo = pt[:i] + voltar(vista.replace(old, new)) + pt[j:]
        if etiquetas(novo) != etiquetas(en) or len(segmentos(novo)) != len(segmentos(pt)):
            recusados.append((onde, x, 'would change the tags, footnote calls or blocks')); continue
        pt = novo; feitos.append((onde, x))
    return pt, feitos, recusados


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('acao', choices=('lint', 'bundle', 'check', 'apply')); a.add_argument('file')
    a.add_argument('--round', type=int); a.add_argument('--en')
    args = a.parse_args(); conferir_clone(args.en)
    if args.acao != 'lint' and not args.round: a.error('give --round')
    args.file = os.path.normpath(args.file).replace(os.sep, '/')
    en, pt, x, y, quem = abrir(args.file, args.en)
    if args.acao == 'lint':
        ls = lint(x, y)
        for n, c, m in ls: print(f'block {n}: {c}: {m}')
        print(f'{len(ls)} place(s) to look at'); return 0
    if args.acao == 'bundle': bundle(args.file, args.round, x, y); return 0
    erros, itens = achados(args.file, args.round)
    novo, feitos, recusados = aplicar(en, pt, itens)
    for e in erros: print('ERROR  ', e)
    for onde, f, motivo in recusados: print(f'BY HAND {onde}, block {f["block"]} ({f["severity"]}): {motivo}. {f.get("issue", "")}')
    if args.acao == 'apply':
        if erros: print('nothing applied: fix the errors above first'); return 1
        feito = os.path.join(pasta(args.file, args.round), 'applied')
        if os.path.exists(feito): print('this round was already applied'); return 1
        open(os.path.join(RAIZ, args.file), 'w', encoding='utf8', newline='').write(rotular(novo, quem)); open(feito, 'w').close()
    soma = collections.Counter(f['severity'] for _, f in itens)
    print(f'{len(itens)} finding(s): {soma["significant"]} significant, {soma["moderate"]} moderate, {soma["minor"]} minor; '
          f'{len(feitos)} fix(es) {"applied" if args.acao == "apply" else "ready"}, {len(recusados)} by hand')
    return 1 if erros else 0


if __name__ == '__main__':
    sys.exit(main())

"""Check which Portuguese translations are out of date with the English Writings-Database, and that
every Portuguese file still matches the English it was translated from.

  python check.py                             compares with the master branch on GitHub
  python check.py --en ../Writings-Database   compares with a local clone (faster)
  python check.py --text                      also prints the old and new English of each changed block

CHANGED   the English text changed: retranslate those blocks, then run sync.py
MOVED     the English file has a new path (only found with --en)
GONE      the English file is no longer there
BROKEN    the Portuguese file is missing, or its blocks or tags do not match the English
Exit code: 0 all fine, 1 something listed, 2 wrong usage.
"""
import argparse, difflib, glob, json, os, re, subprocess, sys
RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
from blocos import blocos, hash_bloco, etiquetas
from ingles import ler, conferir_clone


def tipo(a, b):
    """What kind of change this is, so that small ones can be handled quickly."""
    letras = lambda t: re.sub(r'[\W_]+', '', t).lower()
    return 'punctuation, spacing or footnote call' if letras(a) == letras(b) else 'wording'


def problema_pt(pt, en):
    """Why the Portuguese file does not match the English it was made from, or None."""
    if not os.path.exists(pt): return 'the Portuguese file is missing'
    doc = open(pt, encoding='utf8', newline='').read()
    a, b = len(blocos(en)), len(blocos(doc))
    if a != b: return f'{b} blocks, the English has {a}'
    if etiquetas(en) != etiquetas(doc): return 'its tags differ from the English'


def mudou_de_lugar(rel, commit, local):
    if not local: return None
    r = subprocess.run(['git', '-C', local, 'diff', '-M', '--diff-filter=R', '--name-status', '-z', commit, 'HEAD'], capture_output=True)
    p = r.stdout.decode('utf8').split('\0')
    return dict(zip(p[1::3], p[2::3])).get(rel)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--en', help='path to a local clone of Writings-Database')
    a.add_argument('--text', action='store_true', help='print the old and new English of each changed block')
    args = a.parse_args()
    conferir_clone(args.en)
    n = dict.fromkeys(('ok', 'CHANGED', 'MOVED', 'GONE', 'BROKEN'), 0)
    for m in sorted(glob.glob(os.path.join(RAIZ, '*', '**', '*.sync.json'), recursive=True)):
        man = json.load(open(m, encoding='utf8'))
        rel, antes, ok = man['source'], man['blocks'], True
        if args.en and subprocess.run(['git', '-C', args.en, 'cat-file', '-e', man['commit'] + '^{commit}'], capture_output=True).returncode:
            print(f"your clone does not have commit {man['commit']}: run git pull there (git fetch --unshallow if it is shallow)", file=sys.stderr); return 2
        velho = ler(rel, args.en, man['commit'])
        erro = 'the English is not in that commit' if velho is None else problema_pt(m[:-len('.sync.json')], velho)
        if erro:
            ok = False; n['BROKEN'] += 1; print(f'BROKEN   {rel}: {erro}')
        doc = ler(rel, args.en)
        if doc is None:
            novo = mudou_de_lugar(rel, man['commit'], args.en); k = 'MOVED' if novo else 'GONE'
            n[k] += 1; print(f'{k:8} {rel}' + (f' -> {novo}' if novo else '')); continue
        textos = blocos(doc); agora = [hash_bloco(b) for b in textos]
        if antes != agora:
            ok = False; n['CHANGED'] += 1; print(f'CHANGED  {rel}')
            antigos = blocos(velho) if velho else []
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, antes, agora, autojunk=False).get_opcodes():
                if op == 'equal': continue
                if op == 'replace' and i2 - i1 == j2 - j1 and antigos:
                    for i, j in zip(range(i1, i2), range(j1, j2)):
                        print(f'         block {i + 1}: {tipo(antigos[i], textos[j])}')
                        if args.text: print(f'           - {antigos[i]}\n           + {textos[j]}')
                    continue
                lugar = f'blocks {i1 + 1}-{i2}' if i2 > i1 else f'after block {i1}'
                print(f'         {op} {lugar} (English now has {j2 - j1} block(s) there)')
                if args.text:
                    for t in antigos[i1:i2]: print(f'           - {t}')
                    for t in textos[j1:j2]: print(f'           + {t}')
        n['ok'] += ok
    print(f"\n{n['ok']} up to date, {n['CHANGED']} changed, {n['MOVED']} moved, {n['GONE']} gone, {n['BROKEN']} broken")
    return 1 if sum(n.values()) != n['ok'] else 0


if __name__ == '__main__':
    try: sys.exit(main())
    except OSError as e: print(f'could not read the English: {e}', file=sys.stderr); sys.exit(2)

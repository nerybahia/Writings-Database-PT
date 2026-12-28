"""Check which Portuguese translations are out of date with the English Writings-Database.

Each translated file has a manifest next to it (<file>.html.sync.json) with the commit of
HistoricalChristianFaith/Writings-Database it was translated from and the hash of every English
block, in order. This script splits the current English file the same way and lists, per file,
the blocks that are new, changed or gone. Only those need a new translation.

  python check.py                       compares with the master branch on GitHub
  python check.py --en ../Writings-Database   compares with a local clone (faster)
"""
import os, sys, json, glob, difflib, argparse, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blocos import blocos, hash_bloco

RAW = 'https://raw.githubusercontent.com/HistoricalChristianFaith/Writings-Database/master/'


def ingles(rel, local):
    if local:
        p = os.path.join(local, rel)
        return open(p, encoding='utf8').read() if os.path.exists(p) else None
    try:
        return urllib.request.urlopen(RAW + urllib.parse.quote(rel), timeout=60).read().decode('utf8')
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        raise


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--en', help='path to a local clone of Writings-Database')
    args = a.parse_args()
    raiz = os.path.dirname(os.path.abspath(__file__))
    em_dia = mudou = sumiu = 0
    for m in sorted(glob.glob(os.path.join(raiz, '**', '*.sync.json'), recursive=True)):
        man = json.load(open(m, encoding='utf8'))
        doc = ingles(man['source'], args.en)
        if doc is None:
            sumiu += 1; print(f'GONE     {man["source"]}'); continue
        antes, agora = man['blocks'], [hash_bloco(b) for b in blocos(doc)]
        if antes == agora:
            em_dia += 1; continue
        mudou += 1; print(f'CHANGED  {man["source"]}')
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, antes, agora, autojunk=False).get_opcodes():
            if op == 'equal': continue
            lugar = f'blocks {i1 + 1}-{i2}' if i2 > i1 else f'after block {i1}'
            print(f'         {op:8} {lugar} (English now has {j2 - j1} block(s) there)')
    print(f'\n{em_dia} up to date, {mudou} changed, {sumiu} gone')


if __name__ == '__main__':
    main()

"""Write the manifest of a translated file: run it after translating or retranslating.

  python sync.py "Didache/Didache.html" --commit <hash> --en ../Writings-Database
  python sync.py --all                      rebuild every manifest at the commit it already has

--commit must be the English version you really translated, as a full hash. It refuses to write if the Portuguese does
not have the same blocks and tags as that English, or if an English block changed since the last
manifest and its Portuguese is still the same as when the manifest was last committed
(--accept if that is right, e.g. a comma). A changed text goes back to rounds 0, not reviewed.
It also adds lang="pt-BR" and the note telling readers what the text is.
"""
import argparse, glob, json, os, re, subprocess, sys
RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
from blocos import AVISO, blocos, hash_bloco
from check import problema_pt
from ingles import ler, conferir_clone

NOTA_PT = ('<i class="pt-note">Tradução de Papiros da Verdade, feita com inteligência artificial a partir da '
           'tradução inglesa{por}. Dedicada ao domínio público (CC0 1.0).</i><br/><br/>')
POR = {None: '', 'ai': ' e revisada também por inteligência artificial', 'human': ' e revisada por uma pessoa'}


def rotular(doc, review):
    doc = AVISO.sub('', doc)
    if not re.search(r'<article\b[^>]*\slang=', doc):
        doc = re.sub(r'<article\b', '<article lang="pt-BR"', doc, count=1)
    return re.sub(r'(</h1>(?:\s*<sup\b.*?</sup>)*)', lambda m: m[1] + '\n' + NOTA_PT.format(por=POR[review]), doc, count=1, flags=re.S)


def um(rel, commit, review, rounds, local, accept):
    pt = os.path.join(RAIZ, rel); arq = pt + '.sync.json'
    man = json.load(open(arq, encoding='utf8')) if os.path.exists(arq) else {}
    commit, review = commit or man.get('commit'), review or man.get('review')
    rounds = man.get('rounds', 0) if rounds is None else rounds
    if not commit: return 'give --commit'
    if local:
        r = subprocess.run(['git', '-C', local, 'rev-parse', '--verify', '--quiet', commit + '^{commit}'], capture_output=True, text=True)
        commit = r.stdout.strip() or commit
    if not re.fullmatch('[0-9a-f]{40}', commit): return f'{commit}: give the full commit hash'
    en = ler(rel, local, commit)
    if en is None: return f'no such English file at {commit}'
    erro = problema_pt(pt, en)
    if erro: return erro
    doc = open(pt, encoding='utf8', newline='').read()
    if man and man['commit'] != commit and not accept:
        velho, pt_velho = ler(man['source'], local, man['commit']), None
        for f in (rel, man['source']):           # the Portuguese as it was when this manifest was last committed
            c = subprocess.run(['git', '-C', RAIZ, 'log', '-1', '--format=%H', '--', f + '.sync.json'], capture_output=True, text=True).stdout.strip()
            if c and pt_velho is None: pt_velho = ler(f, RAIZ, c)
        if not velho or not pt_velho: return 'cannot compare with the previous version (--accept to skip that)'
        pares = set(zip(blocos(velho), blocos(pt_velho)))
        antes = {p: e for e, p in pares}
        parados = [i + 1 for i, (e, p) in enumerate(zip(blocos(en), blocos(doc))) if p in antes and (e, p) not in pares]
        if parados: return f'the English changed but the Portuguese did not, blocks {parados} (--accept if right)'
    if man and rounds == man.get('rounds') and man['blocks'] != [hash_bloco(b) for b in blocos(en)]:
        rounds, review = 0, review if review != man.get('review') else None       # new text, not reviewed yet
    rotulado = rotular(doc, review)
    if rotulado != doc: open(pt, 'w', encoding='utf8', newline='').write(rotulado)
    man = {'source': rel, 'commit': commit, **({'review': review} if review else {}), 'rounds': rounds, 'blocks': [hash_bloco(b) for b in blocos(en)]}
    open(arq, 'w', encoding='utf8').write(json.dumps(man, ensure_ascii=False, indent=1) + '\n')


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('file', nargs='?'); a.add_argument('--all', action='store_true')
    a.add_argument('--commit'); a.add_argument('--en'); a.add_argument('--accept', action='store_true')
    a.add_argument('--review', choices=['ai', 'human'], help='who reviewed it last; the reader note says so'); a.add_argument('--rounds', type=int, help='AI review rounds done')
    args = a.parse_args(); conferir_clone(args.en)
    if bool(args.file) == args.all or (args.all and args.commit): a.error('give one file, or --all without --commit')
    todos = sorted(glob.glob(os.path.join(RAIZ, '*', '**', '*.sync.json'), recursive=True))
    rels = [os.path.relpath(m, RAIZ)[:-len('.sync.json')] for m in todos] if args.all else [args.file]
    ruim = 0
    for rel in rels:
        erro = um(os.path.normpath(rel).replace(os.sep, '/'), args.commit, args.review, args.rounds, args.en, args.accept)
        ruim += bool(erro); print(f'REFUSED  {rel}: {erro}' if erro else f'ok       {rel}')
    return 1 if ruim else 0


if __name__ == '__main__':
    sys.exit(main())

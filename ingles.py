"""Reads the English files: from a local clone (--en) or from GitHub, now or at a given commit."""
import os, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')      # Windows pipes use cp1252

RAW = 'https://raw.githubusercontent.com/HistoricalChristianFaith/Writings-Database/'


def ler(rel, local=None, commit=None):
    """The text of the English file, or None if it does not exist there."""
    if local:
        if not commit:
            p = os.path.join(local, rel)
            return open(p, encoding='utf8', newline='').read() if os.path.exists(p) else None
        r = subprocess.run(['git', '-C', local, 'show', f'{commit}:{rel}'], capture_output=True)
        return r.stdout.decode('utf8') if r.returncode == 0 else None
    url = RAW + (commit or 'master') + '/' + urllib.parse.quote(rel)
    for espera in (2, 5, None):
        try:
            return urllib.request.urlopen(url, timeout=60).read().decode('utf8')
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if espera is None: raise
        except OSError:
            if espera is None: raise
        time.sleep(espera)


def conferir_clone(local):
    if local and not os.path.exists(os.path.join(local, '.git')):
        print(f'not a git clone: {local}', file=sys.stderr); sys.exit(2)

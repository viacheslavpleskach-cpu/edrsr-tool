#!/usr/bin/env python3
"""Публікує зібраний плагін у клоні репозиторію sudova-praktyka: нова версія — лише коли вміст змінився.

Автор: В'ячеслав Плескач. 24.12.2026.

  python3 -I vitryna/zbyrach/opublikuvaty.py --klon ТЕКА --edrsr ТЕКА --sdi ТЕКА --espl ТЕКА [--lyshe-versiia] [--bez-push]

Теку .github клону (процес збірки) не змінює. --lyshe-versiia — підняти версію без зміни вмісту (перевірка автооновлення).
Код: 0 — опубліковано або змін немає; 3 — заборонена згадка, нічого не опубліковано.
"""
import argparse
import filecmp
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zibraty as Z                         # noqa: E402

PLUGIN_JSON = os.path.join('plugins', Z.PLAHIN, '.claude-plugin', 'plugin.json')
AVTOR = ("В'ячеслав Плескач", f'{Z.AKAUNT}@users.noreply.github.com')


def git(klon, *a):
    r = subprocess.run(['git', '-C', klon, *a], capture_output=True, text=True, env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
    if r.returncode:
        sys.exit(f'git {a[0]}: {r.stderr.strip()[-600:]}')
    return r.stdout.strip()


def faily(t):
    """Файли теки, крім .git і .github."""
    zn = set()
    for d, dd, ff in os.walk(t):
        if d == t:
            dd[:] = [x for x in dd if x not in ('.git', '.github')]
        zn |= {os.path.relpath(os.path.join(d, f), t) for f in ff}
    return zn


def zmineno(nove, chynne):
    a, b = faily(nove), faily(chynne)
    return sorted((a ^ b) | {f for f in a & b if not filecmp.cmp(os.path.join(nove, f), os.path.join(chynne, f), shallow=False)})


def nastupna(v):
    a, b, c = (int(x) for x in v.split('.'))
    return f'{a}.{b}.{c + 1}'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ('--klon', '--edrsr', '--sdi', '--espl'):
        ap.add_argument(x, required=True)
    ap.add_argument('--lyshe-versiia', action='store_true')
    ap.add_argument('--bez-push', action='store_true')
    a = ap.parse_args()
    rob = tempfile.mkdtemp(prefix='vitryna-')
    nove = os.path.join(rob, 'nove')
    try:
        ye = os.path.exists(os.path.join(a.klon, PLUGIN_JSON))
        versiia = json.loads(Z.chytaty(a.klon, PLUGIN_JSON))['version'] if ye else None

        def zbir(v):
            pop = []
            Z.zibraty(a.edrsr, a.sdi, a.espl, nove, v, pop)
            return pop
        for p in zbir(versiia or '1.0.0'):
            print('УВАГА:', p)
        zn = Z.pereviryty(nove)
        if zn:
            print(f'ЗУПИНЕНО: недозволених згадок {len(zn)}, нічого не опубліковано:')
            for rel, i, g, v in zn[:60]:
                print(f'  {rel}:{i} [{g}] …{v}…')
            sys.exit(3)
        zm = zmineno(nove, a.klon)
        if ye and not zm and not a.lyshe_versiia:
            print(f'Змін немає, чинна версія {versiia}')
            return
        nova = nastupna(versiia) if ye else '1.0.0'
        zbir(nova)
        for f in faily(a.klon):
            os.remove(os.path.join(a.klon, f))
        shutil.copytree(nove, a.klon, dirs_exist_ok=True)
        git(a.klon, 'add', '-A')
        git(a.klon, '-c', f'user.name={AVTOR[0]}', '-c', f'user.email={AVTOR[1]}', 'commit', '-q', '-m', f'Версія {nova}')
        print(f"Версія {versiia or '—'} → {nova}; змінено файлів: {len(zm)}" + (f" ({', '.join(zm[:8])})" if zm else ' (лише номер версії)'))
        if a.bez_push:
            print('Без push')
        else:
            git(a.klon, 'push', '-q', 'origin', 'HEAD:main')
            print('Опубліковано')
    finally:
        shutil.rmtree(rob, ignore_errors=True)


if __name__ == '__main__':
    main()

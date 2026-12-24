#!/usr/bin/env python3
"""Збирає плагін «Судова практика» (пошук рішень ЄДРСР і практика ЄСПЛ) з репозиторіїв-джерел.

Автор: В'ячеслав Плескач. 24.12.2026.

  python3 -I vitryna/zbyrach/zibraty.py --edrsr ТЕКА --sdi ТЕКА --espl ТЕКА --vykhid ТЕКА [--versiia 1.0.0]

Джерела — клони edrsr-tool, sdi-tools (скіл praktyka-espl з його копією hudoc.py) і espl-hudoc (картки позицій).
Код: 0 — зібрано; 3 — у готових файлах є заборонена згадка чи справжній номер справи (теку --vykhid вилучено).
"""
import argparse
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kod            # noqa: E402
import pravyla as P   # noqa: E402

KORIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AKAUNT, PLAHIN = 'viacheslavpleskach-cpu', 'sudova-praktyka'
VERSIIA_NEVIDOMA = '0.0.0'


def chytaty(*sh):
    with open(os.path.join(*sh), encoding='utf-8') as f:
        return f.read()


def pysaty(tekst, *sh):
    p = os.path.join(*sh)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(tekst)


def pidstanovky(versiia):
    return {'AKAUNT': AKAUNT, 'PLAHIN': PLAHIN, 'VERSIIA': versiia,
            'PLAHIN_URL': f'https://github.com/{AKAUNT}/{PLAHIN}',
            'PLAHIN_RAW': f'https://raw.githubusercontent.com/{AKAUNT}/{PLAHIN}/main',
            'ONOVLENNIA': 'Дані оновлюються самі. Якщо скрипт пише «Є нова версія плагіна», передай це користувачу дослівно й продовжуй роботу.'}


def skrypt(kod_dzherela, skorotyty, zaminy, pidst, pop, de):
    """Скрипт без коментарів, описів функцій та історії версій, з адресами вітрини й перевіркою версії."""
    c = kod.bez_komentariv(kod_dzherela)
    if not kod.toi_samyi_kod(kod_dzherela, c):
        raise SystemExit(f'{de}: після вилучення коментарів змінилася логіка — збірку зупинено')
    c = kod.opys_modulia(c, skorotyty(kod.opys(c)))
    # {…} є і в самому коді, тож підстановки — лише у значеннях замін
    zam = []
    for nazva, vyraz, z in zaminy:
        for k, v in pidst.items():
            z = z.replace('{' + k + '}', v)
        zam.append((nazva, vyraz, z))
    c = P.zaminyty(c, zam, {}, pop, de)
    vstavka = chytaty(KORIN, 'shablony', 'versiia_vstavka.py').replace('{PLAHIN_RAW}', pidst['PLAHIN_RAW']).replace('{PLAHIN}', PLAHIN)
    vstavka = kod.bez_komentariv(vstavka).strip('\n')
    holovna = list(re.finditer(r"^if __name__ == ['\"]__main__['\"]:\n", c, re.M))
    if len(holovna) != 1:
        raise SystemExit(f'{de}: не знайдено рядка запуску — перевірку версії не вставлено')
    m = holovna[0]
    c = c[:m.start()] + vstavka + '\n\n\n' + m.group() + '    _pereviryty_versiiu()\n' + c[m.end():]
    compile(c, de, 'exec')
    return c


def zibraty(edrsr, sdi, espl, vykhid, versiia, pop):
    pidst = pidstanovky(versiia)
    if os.path.exists(vykhid):
        shutil.rmtree(vykhid)
    pl = os.path.join(vykhid, 'plugins', PLAHIN)
    dz_e = os.path.join(edrsr, 'plugins', 'edrsr-court-decisions', 'skills', 'edrsr-court-decisions')
    dz_h = os.path.join(sdi, 'skills', 'praktyka-espl')
    vy_e, vy_h = os.path.join(pl, 'skills', 'edrsr-court-decisions'), os.path.join(pl, 'skills', 'praktyka-espl')

    for dzh, vy, prav in ((os.path.join(dz_e, 'SKILL.md'), os.path.join(vy_e, 'SKILL.md'), P.SKILL_EDRSR),
                          (os.path.join(dz_e, 'reference', 'dzherela.md'), os.path.join(vy_e, 'reference', 'dzherela.md'), P.DOV_DZHERELA),
                          (os.path.join(dz_e, 'reference', 'kody.md'), os.path.join(vy_e, 'reference', 'kody.md'), P.DOV_KODY),
                          (os.path.join(dz_h, 'SKILL.md'), os.path.join(vy_h, 'SKILL.md'), P.SKILL_ESPL)):
        t = chytaty(dzh)
        for _, vyraz, z in P.SPILNI:
            t = vyraz.sub(z, t)
        pysaty(P.zaminyty(t, prav, pidst, pop, os.path.relpath(vy, pl)), vy)

    pysaty(skrypt(chytaty(dz_e, 'scripts', 'edrsr.py'), kod.skorotyty_opys_edrsr, P.KOD_EDRSR, pidst, pop, 'edrsr.py'), vy_e, 'scripts', 'edrsr.py')
    pysaty(skrypt(chytaty(dz_h, 'scripts', 'hudoc.py'), kod.skorotyty_opys_hudoc, P.KOD_HUDOC, pidst, pop, 'hudoc.py'), vy_h, 'scripts', 'hudoc.py')
    pysaty(chytaty(espl, 'pozytsii', 'pozytsii.csv'), vy_h, 'scripts', 'pozytsii', 'pozytsii.csv')

    def shablon(nazva, *kudy):
        t = chytaty(KORIN, 'shablony', nazva)
        for k, v in pidst.items():
            t = t.replace('{' + k + '}', v)
        pysaty(t, vykhid, *kudy)
    shablon('README.md', 'README.md')
    shablon('marketplace.json', '.claude-plugin', 'marketplace.json')
    shablon('plugin.json', 'plugins', PLAHIN, '.claude-plugin', 'plugin.json')
    for f in (('.claude-plugin', 'marketplace.json'), ('plugins', PLAHIN, '.claude-plugin', 'plugin.json')):
        json.loads(chytaty(vykhid, *f))


def pereviryty(vykhid):
    """Заборонені згадки й справжні номери в готових файлах (і в їхніх іменах)."""
    zn = []
    for d, _, ff in os.walk(vykhid):
        for f in sorted(ff):
            p = os.path.join(d, f)
            rel = os.path.relpath(p, vykhid)
            zn += [(rel, 0, g, v) for _, g, v in P.porushennia(rel)]
            zn += [(rel, i, g, v) for i, g, v in P.porushennia(chytaty(p), dani=f.endswith('.csv'))]
            m = re.search(r'\{(?:AKAUNT|PLAHIN\w*|VERSIIA|ONOVLENNIA)\}', chytaty(p))
            if m:
                zn.append((rel, 0, 'незаповнена підстановка', m.group()))
    return zn


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for a in ('--edrsr', '--sdi', '--espl', '--vykhid'):
        ap.add_argument(a, required=True)
    ap.add_argument('--versiia', default=VERSIIA_NEVIDOMA)
    a = ap.parse_args()
    pop = []
    zibraty(a.edrsr, a.sdi, a.espl, a.vykhid, a.versiia, pop)
    for p in pop:
        print('УВАГА:', p)
    zn = pereviryty(a.vykhid)
    if zn:
        shutil.rmtree(a.vykhid)
        print(f'ЗУПИНЕНО: у плагіні {len(zn)} недозволених згадок, нічого не опубліковано:')
        for rel, i, g, v in zn[:60]:
            print(f'  {rel}:{i} [{g}] …{v}…')
        sys.exit(3)
    print(f'Зібрано: {a.vykhid}, версія {a.versiia}, попереджень {len(pop)}')


if __name__ == '__main__':
    main()

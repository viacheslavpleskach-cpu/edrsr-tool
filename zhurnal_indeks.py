#!/usr/bin/env python3
"""Журнал появи й відкриття записів ЄДРСР: коли рядок уперше з'явився в наборі ДСА і коли змінився його статус.

Автор: В'ячеслав Плескач. Версія 1.0.0 (24.12.2026; реєстр пропозицій СДІ № 375).

Навіщо. У наборі ЄДРСР є дата надходження (receipt_date), але немає дати, коли рядок з'явився в самому наборі, і дати, коли
документ зі status 0 отримав загальний доступ. Після кожної збірки поточної частини індексу (минулий і поточний рік) цей скрипт
порівнює її з попереднім зрізом і дописує події. Дані ДСА не змінюються; минулі події відновити неможливо — журнал діє від
базового зрізу. Точність — проміжок між двома зрізами (зазвичай доба).

Файли релізу z-… (репозиторій edrsr-indeks), опис чинного — zhurnal_meta.json у main:
  podii.parquet  — doc_id, zriz (номер зрізу), podiia: 0 з'явився без загального доступу, 1 з'явився відкритим, 2 відкрито
                   (status 0 → 1), 3 закрито (1 → 0), 4 зник із набору; повторна поява після «зник» — знову 0 або 1;
  stan.parquet   — doc_id, rik (рік архіву), s (останній відомий status; -1 — зник): лише для наступного порівняння;
  zhurnal.json   — опис: bazovyi й ostannii зріз, zrizy (лише зрізи з подіями: n, zibrano, poperednii, novi_do, кількість подій).
Подія зрізу n сталася між його poperednii і zibrano.

Команди:
  onovyty   --ix ТЕКА --out ТЕКА [--baza auto|ТЕКА] [--repo …]   — порівняти збірку (chastyna.json, sud_*.parquet) з журналом;
            [--pochaty] — створити журнал (лише коли його ще немає); [--pochaty-auto] — те саме, якщо немає ні опису, ні релізів z-…
            (для щоденної збірки); [--dozvolyty-velyki-zminy] — після ручної перевірки
  perevir   --dir ТЕКА                                           — цілісність журналу
  publikuj  --dir ТЕКА [--repo …] [--zalyshyty 7] [--lokalno ТЕКА]
Без подій реліз не публікується — у zhurnal_meta.json оновлюється лише ostannii.

Захист (журнал не можна перебудувати): журналу немає — зупинка без --pochaty; опису немає, а релізи z-… є — зупинка; опис чи файли недоступні або sha256 не збігається —
зупинка; зріз старіший за останній — пропуск; зникло понад 0,2 % документів, понад 1,5 млн нових чи понад 300 тис. змін статусу —
зупинка (неповний архів), чинний журнал лишається без змін.
"""
import argparse
import base64
import importlib.util
import json
import os
import shutil
import sys
import urllib.error
import urllib.request

VERSION = '1.0.0'
FORMAT = 1
PREF, META = 'z', 'zhurnal_meta.json'
REPO = 'viacheslavpleskach-cpu/edrsr-indeks'
FAILY = ('podii.parquet', 'stan.parquet')
MEZHA_ZNYKLO, MEZHA_NOVYKH, MEZHA_STATUSIV = 0.002, 1_500_000, 300_000
HERE = os.path.dirname(os.path.abspath(__file__))


def load(nazva):
    spec = importlib.util.spec_from_file_location(nazva, os.path.join(HERE, nazva + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


I = load('edrsr_indeks')
E, log = I.E, I.log


class Zupynka(Exception):
    """Порівняння неможливе чи підозріле: чинний журнал не змінюється."""


def zapys_json(p, d):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def chytaty_json(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def http(url, shliakh=None):
    """→ байти (або файл). 404 — None; решта збоїв — виняток."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': E.UA}), timeout=600, context=E.ssl_ctx()) as r:
            if not shliakh:
                return r.read()
            with open(shliakh, 'wb') as f:
                shutil.copyfileobj(r, f)
            return b''
    except urllib.error.HTTPError as e:
        if e.code == 404 and not shliakh:
            return None
        raise


def zavantazh_bazu(baza, repo, tmp):
    """→ (опис чинного журналу, тека з його файлами) або (None, None) — лише за підтвердженої відсутності журналу."""
    if baza != 'auto':
        p = os.path.join(baza, META)
        if not os.path.exists(p):
            return None, None
        meta, lok = chytaty_json(p), True
    else:
        r = http(f'https://raw.githubusercontent.com/{repo}/main/{META}')
        if r is None:
            return None, None
        meta, lok = json.loads(r), False
    if meta.get('format') != FORMAT:
        raise Zupynka(f"невідомий формат журналу {meta.get('format')}")
    os.makedirs(tmp, exist_ok=True)
    for n in FAILY:
        p = os.path.join(tmp, n)
        if lok:
            shutil.copy(os.path.join(baza, meta['tag'], n), p)
        else:
            http(f"https://github.com/{repo}/releases/download/{meta['tag']}/{n}", p)
        if I.sha256(p) != meta['files'][n]['sha256']:
            raise Zupynka(f"файл журналу {n} ({meta['tag']}): sha256 не збігається")
    return meta, tmp


def kopiia(con, sql, p):
    con.execute(f"COPY ({sql}) TO '{p}' (FORMAT parquet, COMPRESSION zstd, PARQUET_VERSION v2)")


def onovyty(ix, out, meta, baza, pochaty=False, velyki=False):
    """Порівняння збірки ix з журналом (meta, baza — його тека). → опис нового журналу (zhurnal.json), записаний у out."""
    ch = chytaty_json(os.path.join(ix, 'chastyna.json'))
    if ch.get('chastyna') != 'potochna':
        raise Zupynka(f"журнал ведеться лише за поточною частиною, а не «{ch.get('chastyna')}»")
    if meta is None and not pochaty:
        raise Zupynka('журналу ще немає (створити — --pochaty)')
    if meta is not None and pochaty:
        raise Zupynka('журнал уже є — --pochaty стер би його історію')
    os.makedirs(out, exist_ok=True)
    zriz = {'zibrano': ch['zibrano'], 'novi_do': ch.get('novi_do') or '', 'roky': ch['roky']}
    if meta:
        ost = meta['ostannii']
        if zriz['novi_do'] < ost['novi_do'] or zriz['zibrano'] < ost['zibrano']:
            log(f"::warning::Журнал: зріз {zriz['zibrano']} (дані до {zriz['novi_do']}) старіший за останній "
                f"{ost['zibrano']} (до {ost['novi_do']}) — пропущено")
            return None
    con = E.need('duckdb').connect()
    con.execute(f"""CREATE TABLE n AS SELECT TRY_CAST(doc_id AS BIGINT) AS doc_id, max(TRY_CAST(archive_year AS SMALLINT)) AS rik,
                    arg_max(CASE status WHEN '0' THEN 0 ELSE 1 END, archive_year)::TINYINT AS s
                    FROM read_parquet('{ix}/sud_*.parquet') WHERE TRY_CAST(doc_id AS BIGINT) IS NOT NULL GROUP BY 1""")
    vsoho = con.execute('SELECT count(*) FROM n').fetchone()[0]
    if not vsoho:
        raise Zupynka('у збірці немає документів')
    if not meta:
        con.execute('CREATE TABLE p (doc_id BIGINT, zriz INTEGER, podiia TINYINT)')
        opys = {'format': FORMAT, 'bazovyi': zriz, 'ostannii': zriz, 'zrizy': [], 'podii': 0}
        kopiia(con, 'SELECT * FROM n ORDER BY doc_id', os.path.join(out, 'stan.parquet'))
    else:
        opys = {k: meta[k] for k in ('format', 'bazovyi', 'zrizy', 'podii')}
        con.execute(f"CREATE TABLE st AS SELECT * FROM read_parquet('{baza}/stan.parquet')")
        con.execute(f"CREATE TABLE p AS SELECT * FROM read_parquet('{baza}/podii.parquet')")
        r1, r2 = zriz['roky'][0], zriz['roky'][-1]
        nyzhnii = ost['roky'][0]                 # давніший рік, якого журнал досі не охоплював, — не «нові» документи, а стан
        num = max([z['n'] for z in opys['zrizy']], default=0) + 1
        con.execute(f"""CREATE TABLE z AS
            SELECT n.doc_id, {num}::INTEGER AS zriz, (CASE WHEN st.s IS NULL OR st.s = -1 THEN n.s WHEN n.s = 1 THEN 2 ELSE 3 END)::TINYINT AS podiia
              FROM n LEFT JOIN st USING (doc_id) WHERE st.s IS DISTINCT FROM n.s AND (st.s IS NOT NULL OR n.rik >= {nyzhnii})
            UNION ALL
            SELECT st.doc_id, {num}, 4 FROM st ANTI JOIN n USING (doc_id) WHERE st.rik BETWEEN {r1} AND {r2} AND st.s <> -1""")
        k = dict(con.execute('SELECT podiia, count(*) FROM z GROUP BY 1').fetchall())
        bulo = con.execute(f'SELECT count(*) FROM st WHERE rik BETWEEN {r1} AND {r2}').fetchone()[0]
        novykh, statusiv, znyklo = k.get(0, 0) + k.get(1, 0), k.get(2, 0) + k.get(3, 0), k.get(4, 0)
        vady = [t for u, t in ((znyklo > max(1000, MEZHA_ZNYKLO * bulo), f'зникло {znyklo} з {bulo} документів'),
                               (novykh > MEZHA_NOVYKH, f'нових документів {novykh}'),
                               (statusiv > MEZHA_STATUSIV, f'змін статусу {statusiv}')) if u]
        if vady and not velyki:
            raise Zupynka('забагато змін між зрізами (' + '; '.join(vady) + ') — перевірити архів ДСА; якщо зміни справжні — '
                          '--dozvolyty-velyki-zminy')
        opys['ostannii'] = zriz
        if k:
            opys['zrizy'] = opys['zrizy'] + [{'n': num, 'zibrano': zriz['zibrano'], 'poperednii': ost['zibrano'], 'novi_do': zriz['novi_do'],
                                              'kilkist': {str(x): k[x] for x in sorted(k)}}]
            con.execute('INSERT INTO p SELECT * FROM z')
        # стан: чинна збірка + зниклі документи охоплених років (щоб повторна поява не стала «новим» документом)
        kopiia(con, f"""SELECT * FROM n UNION ALL SELECT doc_id, rik, (-1)::TINYINT FROM st ANTI JOIN n USING (doc_id)
                        WHERE rik BETWEEN {r1} AND {r2} ORDER BY doc_id""", os.path.join(out, 'stan.parquet'))
    kopiia(con, 'SELECT * FROM p ORDER BY doc_id, zriz, podiia', os.path.join(out, 'podii.parquet'))
    opys['podii'] = con.execute('SELECT count(*) FROM p').fetchone()[0]
    opys.update(zminy=bool(not meta or k), versiia=VERSION, avtor=E.AUTHOR, dokumentiv=vsoho,
                files={n: {'bytes': os.path.getsize(os.path.join(out, n)), 'sha256': I.sha256(os.path.join(out, n))} for n in FAILY})
    zapys_json(os.path.join(out, 'zhurnal.json'), opys)
    if meta:
        log(f"Журнал: {ost['zibrano']} → {zriz['zibrano']}: з'явилося {novykh} (без загального доступу {k.get(0, 0)}), відкрито {k.get(2, 0)}, "
            f"закрито {k.get(3, 0)}, зникло {znyklo}; усього подій {opys['podii']}")
    else:
        log(f"Журнал створено: базовий зріз {zriz['zibrano']}, дані до {zriz['novi_do']}, документів {vsoho}")
    return opys


def perevir(d):
    """→ список вад журналу в теці d."""
    o, vady = chytaty_json(os.path.join(d, 'zhurnal.json')), []
    for n in FAILY:
        if I.sha256(os.path.join(d, n)) != o['files'][n]['sha256']:
            vady.append(f'{n}: sha256 не збігається')
    con = E.need('duckdb').connect()
    P, S = (f"read_parquet('{d}/{n}')" for n in FAILY)
    q = lambda s: con.execute(s).fetchone()[0]
    ochik = {z['n']: sum(z['kilkist'].values()) for z in o['zrizy']}
    ye = dict(con.execute(f'SELECT zriz, count(*) FROM {P} GROUP BY 1').fetchall())
    if ye != ochik:
        vady.append('кількість подій за зрізами не збігається з описом')
    if [z['n'] for z in o['zrizy']] != list(range(1, len(o['zrizy']) + 1)):
        vady.append('номери зрізів не йдуть підряд')
    if any(not (z['poperednii'] < z['zibrano']) for z in o['zrizy']):
        vady.append('зріз не пізніший за попередній')
    if q(f'SELECT count(*) - count(DISTINCT (doc_id, zriz)) FROM {P}'):
        vady.append('кілька подій одного документа в одному зрізі')
    if q(f'SELECT count(*) - count(DISTINCT doc_id) FROM {S}'):
        vady.append('повтори doc_id у стані')
    # остання подія документа має відповідати його стану
    if q(f"""SELECT count(*) FROM (SELECT doc_id, arg_max(podiia, zriz) AS o FROM {P} GROUP BY 1) JOIN {S} USING (doc_id)
             WHERE s <> CASE o WHEN 0 THEN 0 WHEN 1 THEN 1 WHEN 2 THEN 1 WHEN 3 THEN 0 ELSE -1 END"""):
        vady.append('остання подія не відповідає стану документа')
    return vady


def relizy_zhurnalu(repo):
    tok = I.token()
    return [r['tag_name'] for r in I.api('GET', f'/repos/{repo}/releases?per_page=100', tok) if r['tag_name'].startswith(PREF + '-')]


def cmd_onovyty(a):
    out = os.path.abspath(a.out)
    if os.path.exists(out) and os.listdir(out):
        sys.exit(f'Тека {out} не порожня')
    try:
        meta, baza = zavantazh_bazu(a.baza, a.repo, out + '.baza')
        pochaty = a.pochaty
        if meta is None and a.pochaty_auto:
            relizy = [] if a.baza != 'auto' else relizy_zhurnalu(a.repo)
            if relizy:
                raise Zupynka(f'опису {META} немає, але є релізи журналу ({relizy[0]} …) — відновити опис із zhurnal.json релізу')
            pochaty = True
        onovyty(os.path.abspath(a.ix), out, meta, baza, pochaty, a.dozvolyty_velyki_zminy)
    except Zupynka as e:
        sys.exit(f'::error::Журнал не оновлено: {e}')


def cmd_perevir(a):
    if not os.path.exists(os.path.join(a.dir, 'zhurnal.json')):
        return log('Журнал: оновлення пропущено — перевіряти нічого')
    vady = perevir(os.path.abspath(a.dir))
    if vady:
        sys.exit('::error::Журнал: ' + '; '.join(vady))
    log('Журнал: перевірено, вад немає')


def cmd_publikuj(a):
    d = os.path.abspath(a.dir)
    if not os.path.exists(os.path.join(d, 'zhurnal.json')):
        return log('Журнал: оновлення пропущено — чинний лишається')
    o = chytaty_json(os.path.join(d, 'zhurnal.json'))
    tag = f"{PREF}-{o['ostannii']['zibrano'].replace('-', '').replace(':', '').replace('T', '-')}"
    names = [*FAILY, 'zhurnal.json']
    meta = {**{k: v for k, v in o.items() if k != 'zminy'}, 'repo': a.repo, 'tag': tag}
    if a.lokalno:
        root = os.path.abspath(a.lokalno)
        mp = os.path.join(root, META)
        if not o['zminy']:
            meta = {**chytaty_json(mp), 'ostannii': o['ostannii']}
        else:
            os.makedirs(os.path.join(root, tag), exist_ok=True)
            for n in names:
                shutil.copy(os.path.join(d, n), os.path.join(root, tag, n))
        zapys_json(mp, meta)
        return log(f"Журнал: {'опубліковано ' + tag if o['zminy'] else 'змін немає'} (локально)")
    tok = I.token()
    try:
        cur = I.api('GET', f'/repos/{a.repo}/contents/{META}', tok)
        stara, sha = json.loads(base64.b64decode(cur['content'])), cur['sha']
    except RuntimeError as e:
        if 'HTTP 404' not in str(e):
            raise
        stara, sha = None, None
    # журнал продовжує саме той опис, що чинний зараз: інакше паралельний запуск стер би чужі події
    if stara and (stara['bazovyi'] != o['bazovyi'] or stara['zrizy'] != o['zrizy'][:len(stara['zrizy'])]
                  or stara['ostannii']['zibrano'] > o['ostannii']['zibrano']):
        sys.exit('::error::Журнал не опубліковано: чинний опис змінився після порівняння — повторити запуск')
    if o['zminy']:
        rel = I.api('POST', f'/repos/{a.repo}/releases', tok, {
            'tag_name': tag, 'name': f"Журнал появи й відкриття записів ЄДРСР, зріз {o['ostannii']['zibrano']}", 'make_latest': 'false',
            'body': f"Автор: {E.AUTHOR}. Коли рядок з'явився в наборі ЄДРСР і коли змінився його статус (порівняння щоденних зрізів відкритих "
                    f"даних ДСА), з {o['bazovyi']['zibrano']}. zhurnal_indeks.py {VERSION}."})
        up = rel['upload_url'].split('{')[0]
        for n in names:
            with open(os.path.join(d, n), 'rb') as f:
                I.api('POST', f'{up}?name={n}', tok, raw=f.read(), ctype='application/json' if n.endswith('.json') else 'application/octet-stream')
    else:
        meta = {**stara, 'ostannii': o['ostannii']}
    I.api('PUT', f'/repos/{a.repo}/contents/{META}', tok, {
        'message': f'{META}: ' + (tag if o['zminy'] else f"зріз {o['ostannii']['zibrano']} (змін немає)"), **({'sha': sha} if sha else {}),
        'committer': {'name': E.AUTHOR, 'email': 'viacheslavpleskach-cpu@users.noreply.github.com'},
        'content': base64.b64encode(json.dumps(meta, ensure_ascii=False, indent=1).encode()).decode()})
    if o['zminy']:
        rels = sorted((r for r in I.api('GET', f'/repos/{a.repo}/releases?per_page=100', tok) if r['tag_name'].startswith(PREF + '-')),
                      key=lambda r: r['tag_name'], reverse=True)
        for r in rels[max(2, a.zalyshyty):]:
            I.api('DELETE', f"/repos/{a.repo}/releases/{r['id']}", tok)
            I.api('DELETE', f"/repos/{a.repo}/git/refs/tags/{r['tag_name']}", tok)
            log(f"  видалено старий реліз {r['tag_name']}")
    log(f"Журнал: {'опубліковано ' + tag if o['zminy'] else 'змін немає, реліз лишається'}; {META} оновлено")


def main():
    E.utf8_streams()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    o = sp.add_parser('onovyty')
    o.add_argument('--ix', required=True, help='тека збірки поточної частини (edrsr_indeks.py build)')
    o.add_argument('--out', required=True)
    o.add_argument('--baza', default='auto', help='auto — чинний журнал репозиторію; або тека з zhurnal_meta.json')
    o.add_argument('--repo', default=REPO)
    o.add_argument('--pochaty', action='store_true')
    o.add_argument('--pochaty-auto', action='store_true')
    o.add_argument('--dozvolyty-velyki-zminy', action='store_true')
    p = sp.add_parser('perevir')
    p.add_argument('--dir', required=True)
    u = sp.add_parser('publikuj')
    u.add_argument('--dir', required=True)
    u.add_argument('--repo', default=REPO)
    u.add_argument('--zalyshyty', type=int, default=7, help='скільки релізів журналу лишати (не менше 2)')
    u.add_argument('--lokalno')
    a = ap.parse_args()
    {'onovyty': cmd_onovyty, 'perevir': cmd_perevir, 'publikuj': cmd_publikuj}[a.cmd](a)


if __name__ == '__main__':
    main()

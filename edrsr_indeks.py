#!/usr/bin/env python3
"""Індекс метаданих ЄДРСР для швидких вибірок: збирання, перевірка, публікація в GitHub Releases.

Автор: В'ячеслав Плескач. Версія 1.0 (12.12.2026). 1.5.1 (01.01.2027): набору ЄДРСР за новий рік ще
немає (ДСА створює його в перші дні січня) — поточна частина лишається за два попередні роки, в описі — nemaie_naboru; раніше збірка
зупинялася щодня, доки набір не з'явиться. 1.5.0 (24.12.2026): sudy_prefiksy.parquet — суди за довідниками всіх років частини і
найчастіший префікс номера справи за кожен рік: edrsr.py courts бере їх з індексу, а не з річного архіву (≈38 с, 828 МБ пам'яті);
збій цієї таблиці збірки не зупиняє — попередження в описі частини, courts рахує по-старому. 1.4.1 (22.12.2026): «сьогодні» — за Києвом, а не за годинником сервера (UTC). 1.4.0 (21.12.2026; аудит ЄДРСР, рецензія R4, № 54): в описі частини —
dni_dzherela, дні оприлюднення прямо з річних рядків (до розбиття); не збігаються з розбиттям novi — збірку зупинено. 1.3.0 (20.12.2026; аудит ЄДРСР № 31, залишок): в описі частини — testy_zbiracha
(результат процесу «Тести edrsr.py» для коміту збирача; передає процес збірки змінною EDRSR_TESTY_ZBIRACHA) і
zapusk_zbirky (адреса запуску GitHub Actions). 1.2.0 (20.12.2026; аудит ЄДРСР № 16, залишок): perevir звіряє три
представлення частини за відбитком усіх полів, а не лише за кількістю (sprava_* ↔ sud_* за роками, doc_* ↔ sprava_*,
novi_* ↔ sprava_* від novi_vid), маршрутизацію sud_* і doc_* та день оприлюднення у файлах novi_*. 1.1.0 (20.12.2026; аудит ЄДРСР № 10): k і шарди — ключ справи
версії 2 (edrsr.py 4.5.0: тире нормалізуються), в описі частини — kliuch_versiia: 2; частини, зібрані раніше, edrsr.py
читає за шардами обох ключів до перебудови. 1.0.2 (20.12.2026; аудит ЄДРСР, раунд 1, № 16 і 31): meta.json
оновлюється з вмісту й SHA одного читання (onovyty_meta) — збій читання, крім підтвердженої відсутності (404),
перериває оновлення, конфлікт SHA — перечитування й повторне злиття; в описі частини — коміт збирача (zbirach_git)
і версії залежностей (zalezhnosti).

Індекс — ті самі річні архіви ЄДРСР (сайт ДСА / data.gov.ua), розкладені так, щоб типова вибірка завантажувала
один-два невеликі файли замість річних архівів по 300–380 МБ. Дві частини:
  * arkhiv   — роки до позаминулого включно (2006 … Р-2), перебудова щотижня;
  * potochna — минулий і поточний рік (Р-1, Р), перебудова щоночі; доки набору за поточний рік немає — Р-2 і Р-1 (рік Р-2
               до переходу є в обох частинах: архівну з ним збирають щонеділі, а читач бере рік з однієї).
Файли частини:
  sprava_NNN.parquet  — 128 шардів за ключем справи (md5(ключ)[:8] % 128; ключ — edrsr.case_key), сортування за ключем і датою;
  sud_NN.parquet      — 64 групи судів (court_code % 64), сортування за судом, суддею, датою;
  doc_NNNN.parquet    — покажчик doc_id → ключ справи, рік (doc_id // 500 000); рядок — у шарді справи;
  novi_РРРР-ММ-ДД.parquet — документи, оприлюднені (date_publ) того дня, за останні --novi-dniv днів;
  zvedennia_suddi.parquet — помісячно по судді й суду: документів за формами, вилучених, затримка надсилання;
  sudy_prefiksy.parquet — рік, код і назва суду за довідником року, інстанція, регіон, найчастіший префікс номера справи (n з tot);
  *.csv               — довідники найновішого року частини;
  chastyna.json       — опис частини (роки, джерела, кількість, межі doc_id, файли з sha256).
Колонки — як у річному архіві (рядки), плюс k (ключ справи) і archive_year.

Команди:
  build     --chastyna arkhiv|potochna --out ТЕКА [--roky 2006-2024] [--local ТЕКА] [--dzherelo auto|dsa|portal]
            [--memory 4GB] [--temp ТЕКА] [--novi-dniv 30]
  perevir   --dir ТЕКА                       — кількість за роками, повтори doc_id, наявність і sha256 файлів;
                                               з 1.2.0 — відбитки полів трьох представлень і маршрутизація
  publikuj  --dir ТЕКА --repo ВЛАСНИК/РЕПО   — реліз з файлами частини + meta.json у main; старі релізи частини
            [--zalyshyty 2] [--lokalno ТЕКА] — видаляються (лишається --zalyshyty); --lokalno — «публікація» в теку
                                               (для тестів і перевірки на ПК без GitHub)
Токен для publikuj — змінна GH_TOKEN або GITHUB_TOKEN (fine-grained, лише репозиторій індексу: Contents — Read and write).

Приклади (ПК або NAS; edrsr.py лежить поруч):
  python3 edrsr_indeks.py build --chastyna arkhiv --out indeks_arkhiv --memory 4GB --temp D:\\tmp
  python3 edrsr_indeks.py perevir --dir indeks_arkhiv
  python3 edrsr_indeks.py publikuj --dir indeks_arkhiv --repo viacheslavpleskach-cpu/edrsr-indeks
"""
import argparse, base64, datetime as dt, glob, hashlib, importlib.util, json, os, shutil, subprocess, sys, time, urllib.request, urllib.error

VERSION = '1.5.1'
FORMAT = 1
SHARDIV, GRUP, DOC_KROK = 128, 64, 500_000
HERE = os.path.dirname(os.path.abspath(__file__))


def load_edrsr():
    for p in (os.path.join(HERE, 'edrsr.py'), os.path.join(HERE, 'scripts', 'edrsr.py')):
        if os.path.exists(p):
            spec = importlib.util.spec_from_file_location('edrsr', p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m
    sys.exit('Немає edrsr.py поруч з edrsr_indeks.py (потрібна версія 3.11+).')


E = load_edrsr()
log = E.log


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def roky_chastyny(ch, roky=None, local=None):
    y = E.this_year()
    if roky:
        return E.parse_years(roky)
    if ch == 'potochna' and not local and E.naboru_shche_nemaie(y):
        log(f'::warning::Набору ЄДРСР за {y} рік ще немає — поточна частина лишається за {y - 2}–{y - 1} роки')
        return [y - 2, y - 1]
    return list(range(2006, y - 1)) if ch == 'arkhiv' else [y - 1, y]


SHARD_SQL = f"((('0x' || md5(k)[1:8])::UBIGINT) % {SHARDIV})::INT"


SUDY = 'sudy_prefiksy.parquet'


def sql_prefiksy(dzherelo):
    """Найчастіший перший сегмент номера справи («757/…») за судом: court_code, pre, n (з цим префіксом), tot (усіх із префіксом)."""
    return f"""SELECT court_code, pre, n, sum(n) OVER (PARTITION BY court_code) AS tot
                FROM (SELECT court_code, split_part(cause_num,'/',1) AS pre, count(*) AS n FROM {dzherelo}
                      WHERE regexp_matches(cause_num,'^\\d{{3}}/') GROUP BY 1,2)
                QUALIFY row_number() OVER (PARTITION BY court_code ORDER BY n DESC, pre)=1"""


def sudy_roku(con, d, y, shliakh):
    """1.5.0: суди року за його довідником з префіксом номерів справ; суд без такого номера чи без запису в довіднику — теж рядок."""
    con.execute(f"""COPY (SELECT '{y}' AS archive_year, court_code, trim(s.name) AS name, s.instance_code, s.region_code, m.pre, m.n, m.tot::BIGINT AS tot
                         FROM {E.rd(d, 'courts.csv')} s FULL JOIN ({sql_prefiksy('r')}) m USING (court_code))
                    TO '{shliakh}' (FORMAT parquet, COMPRESSION zstd)""")


# ---------------------------------------------------------------- build
def cmd_build(a):
    duckdb = E.need('duckdb')
    roky = roky_chastyny(a.chastyna, a.roky, a.local)
    E.SOURCE = a.dzherelo
    out = os.path.abspath(a.out)
    tmp = os.path.join(os.path.abspath(a.temp or out + '.tmp'), 'chastyny')
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    if os.path.exists(out) and os.listdir(out):
        sys.exit(f'Тека {out} не порожня — вкажіть нову (стару збірку видаляйте лише після перевірки нової).')
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    log(f'Частина {a.chastyna}: роки {roky[0]}–{roky[-1]}; підготовка архівів (паралельно до {E.ZAVANTAZH_PARALEL})…')
    E.prefetch(roky, a.local)
    con = duckdb.connect()
    con.execute(f"SET memory_limit='{a.memory}'")
    con.execute(f"SET temp_directory='{os.path.join(tmp, '_duckdb')}'")
    con.execute('SET preserve_insertion_order=false')
    dzherela, kilkist, mezhi, ostanni_publ = {}, {}, {}, []
    sjogodni = E.kyiv_now().date()          # 1.4.1: доба за Києвом, як у edrsr.py (сервер збірки працює за UTC)
    dni_dzherela = set()
    vid_novi = (sjogodni - dt.timedelta(days=a.novi_dniv)).isoformat()
    for y in roky:
        d, label = E.year_dir(y, a.local)
        dzherela[str(y)] = label.split('; версію в джерелі перевірено')[0]
        P = f"read_parquet('{d}/documents.parquet')"
        dop = E.zminni_roku(d)
        base = (f"SELECT *{dop}, {E.case_key_sql('cause_num')} AS k, '{y}' AS archive_year, "
                f"TRY_CAST(doc_id AS BIGINT) AS _id FROM {P}")
        t = time.time()
        con.execute(f"CREATE OR REPLACE TEMP VIEW r AS {base}")
        n, lo, hi, op = con.execute('SELECT count(*), min(_id), max(_id), max(substr(date_publ,1,10)) FROM r').fetchone()
        kilkist[str(y)], mezhi[str(y)] = n, [lo, hi]
        dni_dzherela.update(x[0] for x in con.execute(
            "SELECT DISTINCT substr(date_publ,1,10) FROM r WHERE substr(date_publ,1,10) >= ?", [vid_novi]).fetchall())
        if op:
            ostanni_publ.append(op)
        for vyd, part in (('sprava', SHARD_SQL), ('sud', f'(TRY_CAST(court_code AS INT) % {GRUP})')):
            con.execute(f"""COPY (SELECT * EXCLUDE (_id), {part} AS _p FROM r) TO '{tmp}/{vyd}_{y}'
                            (FORMAT parquet, COMPRESSION zstd, PARTITION_BY (_p), OVERWRITE_OR_IGNORE)""")
        # doc — лише покажчик doc_id → ключ справи і рік (сам рядок — у шарді справи)
        con.execute(f"""COPY (SELECT doc_id, k, archive_year, (_id // {DOC_KROK}) AS _p FROM r) TO '{tmp}/doc_{y}'
                        (FORMAT parquet, COMPRESSION zstd, PARTITION_BY (_p), OVERWRITE_OR_IGNORE)""")
        con.execute(f"""COPY (SELECT * EXCLUDE (_id), substr(date_publ,1,10) AS _p FROM r WHERE substr(date_publ,1,10) >= '{vid_novi}')
                        TO '{tmp}/novi_{y}' (FORMAT parquet, COMPRESSION zstd, PARTITION_BY (_p), OVERWRITE_OR_IGNORE)""")
        con.execute(f"""COPY (SELECT court_code, judge, substr(receipt_date,1,7) AS misiats, judgment_code,
                               count(*) AS dokumentiv, count(*) FILTER (WHERE status = '0') AS vylucheno,
                               median(datediff('day', TRY_CAST(substr(adjudication_date,1,10) AS DATE), TRY_CAST(substr(receipt_date,1,10) AS DATE)))
                                 FILTER (WHERE status <> '0') AS zatrymka_mediana,
                               quantile_cont(datediff('day', TRY_CAST(substr(adjudication_date,1,10) AS DATE), TRY_CAST(substr(receipt_date,1,10) AS DATE)), 0.9)
                                 FILTER (WHERE status <> '0') AS zatrymka_p90,
                               max(datediff('day', TRY_CAST(substr(adjudication_date,1,10) AS DATE), TRY_CAST(substr(receipt_date,1,10) AS DATE)))
                                 FILTER (WHERE status <> '0') AS zatrymka_max
                        FROM r GROUP BY ALL) TO '{tmp}/zv_{y}.parquet' (FORMAT parquet, COMPRESSION zstd)""")
        try:                                    # 1.5.0: допоміжна таблиця не має зупиняти збірку індексу
            sudy_roku(con, d, y, f'{tmp}/sudy_{y}.parquet')
        except Exception as e:
            E.uvaga(f'{SUDY}: рік {y} не зібрано ({str(e)[:120]})')
        log(f'[{y}] {n} документів розкладено за {time.time() - t:.0f} с')
    # злиття: кожен файл частини — з усіх років, по одному (пам'ять обмежена розміром файла)
    def zlyty(vyd, imia, order, keys):
        t = time.time()
        for p in keys:
            src = [f for y in roky for f in glob.glob(f'{tmp}/{vyd}_{y}/_p={p}/*.parquet')]
            if not src:
                continue
            lst = ','.join(E.sq(f) for f in src)
            con.execute(f"""COPY (SELECT * EXCLUDE (_p) FROM read_parquet([{lst}], union_by_name=true) ORDER BY {order})
                            TO '{out}/{imia(p)}' (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE 100000)""")
        log(f'  {vyd}: злито за {time.time() - t:.0f} с')
    zlyty('sprava', lambda p: f'sprava_{int(p):03d}.parquet', 'k, adjudication_date, doc_id', range(SHARDIV))
    zlyty('sud', lambda p: f'sud_{int(p):02d}.parquet', 'court_code, judge, adjudication_date, doc_id', range(GRUP))
    dk = sorted({os.path.basename(x)[3:] for y in roky for x in glob.glob(f'{tmp}/doc_{y}/_p=*')}, key=int)
    zlyty('doc', lambda p: f'doc_{int(p):04d}.parquet', 'doc_id', dk)
    dni = sorted({os.path.basename(x)[3:] for y in roky for x in glob.glob(f'{tmp}/novi_{y}/_p=*')})
    if sorted(dni_dzherela) != dni:
        sys.exit('Дні публікацій джерела не збігаються з розбиттям novi')
    zlyty('novi', lambda p: f'novi_{p}.parquet', 'k, doc_id', dni)
    # 1.0.2 (аудит ЄДРСР № 5, 6): легітимно порожні групи і вікно днів оприлюднення — в описі частини, щоб читач
    # відрізняв порожню групу від пошкодженого опису, а день без публікацій — від дня, якого немає в даних
    porozhni = [f'sprava_{p:03d}.parquet' for p in range(SHARDIV) if not os.path.exists(f'{out}/sprava_{p:03d}.parquet')]
    porozhni += [f'sud_{p:02d}.parquet' for p in range(GRUP) if not os.path.exists(f'{out}/sud_{p:02d}.parquet')]
    doc_bloky = [int(dk[0]), int(dk[-1])] if dk else None
    if dk:
        porozhni += [f'doc_{p:04d}.parquet' for p in range(int(dk[0]), int(dk[-1]) + 1) if str(p) not in dk]
    zv = ','.join(E.sq(f'{tmp}/zv_{y}.parquet') for y in roky)
    con.execute(f"COPY (SELECT * FROM read_parquet([{zv}], union_by_name=true)) TO '{out}/zvedennia_suddi.parquet' (FORMAT parquet, COMPRESSION zstd)")
    sudy = [f'{tmp}/sudy_{y}.parquet' for y in roky]
    if all(os.path.exists(f) for f in sudy):     # лише за всі роки: неповна таблиця виглядала б як «такого суду не було»
        con.execute(f"COPY (SELECT * FROM read_parquet([{','.join(E.sq(f) for f in sudy)}]) ORDER BY archive_year, court_code) "
                    f"TO '{out}/{SUDY}' (FORMAT parquet, COMPRESSION zstd)")
    d_new, _ = E.year_dir(roky[-1], a.local)
    for f in E.DICTS:
        if os.path.exists(os.path.join(d_new, f)):
            shutil.copy(os.path.join(d_new, f), os.path.join(out, f))
    shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)
    files = {}
    for p in sorted(os.listdir(out)):
        files[p] = {'sha256': sha256(os.path.join(out, p)), 'size': os.path.getsize(os.path.join(out, p))}
    ch = {'format': FORMAT, 'chastyna': a.chastyna, 'roky': roky, 'zibrano': E.kyiv_now().strftime('%Y-%m-%dT%H:%M'),
          'zibrano_utc': int(time.time()), 'edrsr_indeks': VERSION, 'edrsr': E.VERSION,
          'shardiv': SHARDIV, 'grup': GRUP, 'doc_krok': DOC_KROK, 'novi_dni': dni, 'dni_dzherela': sorted(dni_dzherela), 'dzherela': dzherela,
          'kliuch_versiia': E.KLIUCH_VERSIIA,   # 1.1.0 (аудит № 10): k і шарди — за ключем справи версії 2
          'kilkist': kilkist, 'mezhi': mezhi, 'files': files, 'poperedzhennia': list(E.UVAGA), **pokhodzhennia(),
          # 1.5.1: рік, за який набору ще не було (читач попереджає, що документів цього року не перевірено)
          'nemaie_naboru': [E.this_year()] if a.chastyna == 'potochna' and not a.roky and E.this_year() not in roky else [],
          'porozhni': porozhni, 'doc_bloky': doc_bloky, 'novi_vid': vid_novi,
          'novi_do': min(max(ostanni_publ), sjogodni.isoformat()) if ostanni_publ else None}
    json.dump(ch, open(os.path.join(out, 'chastyna.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    obsiah = sum(f['size'] for f in files.values())
    log(f'Готово: {len(files)} файлів, {obsiah / 2**30:.2f} ГБ, {sum(kilkist.values())} документів за {(time.time() - t0) / 60:.1f} хв → {out}')


def pokhodzhennia():
    """1.0.2 (аудит № 31): з якого коду й залежностей зібрано частину — коміт збирача, sha256 скриптів, версії пакетів."""
    r = {'zbirach_git': None, 'skrypty_sha256': {}, 'zalezhnosti': {'python': sys.version.split()[0]}}
    try:
        g = subprocess.run(['git', '-C', HERE, 'rev-parse', 'HEAD'], capture_output=True, text=True, timeout=10)
        if g.returncode == 0:
            r['zbirach_git'] = g.stdout.strip()
    except Exception:
        pass
    for n in ('edrsr_indeks.py', 'edrsr.py'):
        if os.path.exists(os.path.join(HERE, n)):
            r['skrypty_sha256'][n] = sha256(os.path.join(HERE, n))
    from importlib import metadata
    for pak in ('duckdb', 'striprtf', 'openpyxl', 'pypdf'):
        try:
            r['zalezhnosti'][pak] = metadata.version(pak)
        except Exception:
            pass
    # 1.3.0 / 1.8.0 (аудит ЄДРСР № 31, залишок): журнал тестів коміту збирача і запуск процесу збірки
    t = os.environ.get('EDRSR_TESTY_ZBIRACHA', '').strip()
    if t:
        try:
            r['testy_zbiracha'] = json.loads(t)
        except ValueError:
            r['testy_zbiracha'] = {'rezultat': 'невідомо (непридатний опис)', 'syryi': t[:200]}
    if os.environ.get('GITHUB_RUN_ID'):
        r['zapusk_zbirky'] = (f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/"
                              f"{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ['GITHUB_RUN_ID']}")
    return r


# ---------------------------------------------------------------- perevir
def zvirka_predstavlen(con, d, ch):
    """1.2.0 (аудит ЄДРСР № 16): двостороння звірка трьох представлень частини за відбитком полів, а не лише за
    кількістю: sprava_* і sud_* — той самий набір рядків з тими самими значеннями всіх полів (за роком: кількість,
    XOR і сума відбитків — порядок рядків не важить, пам'ять стала); doc_* — та сама множина (doc_id, k, archive_year),
    що й у sprava_*; маршрутизація sud_* (court_code % grup) і doc_* (doc_id // doc_krok); novi_* — ті самі рядки,
    що й у sprava_* з датою оприлюднення від novi_vid, файл дня — за датою оприлюднення. Повертає перелік помилок."""
    pom = []
    def koly(pat):
        return [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{d}/{pat}', union_by_name=true)").fetchall()]
    ks, kd = koly('sprava_*.parquet'), koly('sud_*.parquet')
    if set(ks) != set(kd):
        pom.append(f"sprava і sud мають різні колонки: {sorted(set(ks) ^ set(kd))}")
        return pom
    def vidbytok(cols):                 # hash() DuckDB — 64 біти, NULL відрізняється від порожнього рядка
        return 'hash(' + ', '.join(f'CAST("{c}" AS VARCHAR)' for c in sorted(cols)) + ')'
    def agr(pat, cols, de='1=1'):
        h = vidbytok(cols)
        return {r[0]: r[1:] for r in con.execute(
            f"SELECT archive_year, count(*), bit_xor(h), sum(h >> 20) FROM (SELECT archive_year, {h} AS h "
            f"FROM read_parquet('{d}/{pat}', union_by_name=true) WHERE {de}) GROUP BY 1").fetchall()}
    a_s, a_d = agr('sprava_*.parquet', ks), agr('sud_*.parquet', ks)
    for y in sorted(set(a_s) | set(a_d)):
        if a_s.get(y) != a_d.get(y):
            pom.append(f'рік {y}: рядки sprava_* і sud_* різняться за значеннями полів (відбитки не збігаються)')
    a_doc, a_sk = agr('doc_*.parquet', ['doc_id', 'k', 'archive_year']), agr('sprava_*.parquet', ['doc_id', 'k', 'archive_year'])
    for y in sorted(set(a_doc) | set(a_sk)):
        if a_doc.get(y) != a_sk.get(y):
            pom.append(f'рік {y}: покажчик doc_* не збігається з sprava_* (doc_id, ключ справи, рік)')
    bad = con.execute(f"SELECT count(*) FROM read_parquet('{d}/sud_*.parquet', filename=true) WHERE "
                      f"coalesce((TRY_CAST(court_code AS INT) % {ch['grup']}) <> CAST(regexp_extract(filename, 'sud_(\\d+)', 1) AS INT), true)").fetchone()[0]
    if bad:
        pom.append(f'sud: {bad} записів у чужій групі суду')
    bad = con.execute(f"SELECT count(*) FROM read_parquet('{d}/doc_*.parquet', filename=true) WHERE "
                      f"coalesce((TRY_CAST(doc_id AS BIGINT) // {ch.get('doc_krok', DOC_KROK)}) <> CAST(regexp_extract(filename, 'doc_(\\d+)', 1) AS BIGINT), true)").fetchone()[0]
    if bad:
        pom.append(f'doc: {bad} записів у чужому блоці doc_id')
    novi = glob.glob(os.path.join(d, 'novi_*.parquet'))
    if ch.get('novi_vid'):
        de = f"substr(date_publ,1,10) >= '{ch['novi_vid']}'"
        a_n = agr('novi_*.parquet', ks) if novi else {}
        a_sn = agr('sprava_*.parquet', ks, de)
        for y in sorted(set(a_n) | set(a_sn)):
            if a_n.get(y) != a_sn.get(y):
                pom.append(f'рік {y}: novi_* не збігаються з документами sprava_*, оприлюдненими від {ch["novi_vid"]}')
        if novi:
            bad = con.execute(f"SELECT count(*) FROM read_parquet('{d}/novi_*.parquet', filename=true) WHERE "
                              f"substr(date_publ,1,10) <> regexp_extract(filename, 'novi_(\\d{{4}}-\\d\\d-\\d\\d)', 1)").fetchone()[0]
            if bad:
                pom.append(f'novi: {bad} документів у файлі не свого дня оприлюднення')
    return pom


def zvirka_sudiv(con, d, ch):
    """1.5.0: таблиця судів — та сама, що дають файли sud_* частини: роки, суди, префікс і кількості. Таблиці немає — не помилка."""
    if SUDY not in ch['files']:
        log(f'{SUDY} у частині немає — edrsr.py courts рахуватиме префікси за річним архівом')
        return []
    T = f"read_parquet('{d}/{SUDY}')"
    pom = []
    roky = {r[0] for r in con.execute(f'SELECT DISTINCT archive_year FROM {T}').fetchall()}
    if roky != set(ch['kilkist']):
        pom.append(f'{SUDY}: роки {sorted(roky)} замість {sorted(ch["kilkist"])}')
    dup = con.execute(f'SELECT count(*) - count(DISTINCT (archive_year, court_code)) FROM {T}').fetchone()[0]
    if dup:
        pom.append(f'{SUDY}: {dup} повторів суду в межах року')
    for y in sorted(roky & set(ch['kilkist'])):
        dzh = f"(SELECT court_code, cause_num FROM read_parquet('{d}/sud_*.parquet') WHERE archive_year = '{y}')"
        rizn = con.execute(f"""SELECT count(*) FROM (SELECT court_code, pre, n, tot FROM {T} WHERE archive_year = '{y}' AND pre IS NOT NULL) a
                               FULL JOIN ({sql_prefiksy(dzh)}) b USING (court_code)
                               WHERE a.pre IS DISTINCT FROM b.pre OR a.n IS DISTINCT FROM b.n OR a.tot IS DISTINCT FROM b.tot""").fetchone()[0]
        if rizn:
            pom.append(f'{SUDY}: рік {y} — у {rizn} судів префікс чи кількість не збігається з файлами sud_*')
    return pom


def cmd_perevir(a):
    duckdb = E.need('duckdb')
    d = os.path.abspath(a.dir)
    ch = json.load(open(os.path.join(d, 'chastyna.json'), encoding='utf-8'))
    pomylky = []
    for name, info in ch['files'].items():
        p = os.path.join(d, name)
        if not os.path.exists(p):
            pomylky.append(f'немає файла {name}')
        elif a.sha and sha256(p) != info['sha256']:
            pomylky.append(f'sha256 не збігається: {name}')
    if 'porozhni' in ch:                   # 1.0.2: кожна група — або файл, або позначена порожньою (не обидва, не жодне)
        pr = set(ch['porozhni'])
        ochik = [f'sprava_{i:03d}.parquet' for i in range(ch['shardiv'])] + [f'sud_{i:02d}.parquet' for i in range(ch['grup'])]
        for n in ochik:
            if (n in ch['files']) == (n in pr):
                pomylky.append(f'група {n}: ' + ('і файл, і позначка порожньої' if n in pr else 'немає ні файла, ні позначки порожньої'))
    con = duckdb.connect()
    for vyd, pat in (('sprava', 'sprava_*.parquet'), ('sud', 'sud_*.parquet'), ('doc', 'doc_*.parquet')):
        F = f"read_parquet('{d}/{pat}')"
        rows = dict(con.execute(f'SELECT archive_year, count(*) FROM {F} GROUP BY 1').fetchall())
        for y, n in ch['kilkist'].items():
            if rows.get(y, 0) != n:
                pomylky.append(f'{vyd}: рік {y} — {rows.get(y, 0)} документів, в архіві {n}')
        dup = con.execute(f'SELECT count(*) - count(DISTINCT (doc_id, archive_year)) FROM {F}').fetchone()[0]
        if dup:
            pomylky.append(f'{vyd}: {dup} повторів doc_id у межах року')
    bad = con.execute(f"SELECT count(*) FROM read_parquet('{d}/sprava_*.parquet', filename=true) "
                      f"WHERE ((('0x' || md5(k)[1:8])::UBIGINT) % {ch['shardiv']})::INT <> "
                      f"CAST(regexp_extract(filename, 'sprava_(\\d+)', 1) AS INT)").fetchone()[0]
    if bad:
        pomylky.append(f'sprava: {bad} записів у чужому шарді')
    pomylky += zvirka_predstavlen(con, d, ch)
    pomylky += zvirka_sudiv(con, d, ch)
    if pomylky:
        log('ПОМИЛКИ:\n  ' + '\n  '.join(pomylky))
        sys.exit(1)
    log(f'Перевірено: {ch["chastyna"]}, роки {ch["roky"][0]}–{ch["roky"][-1]}, {sum(ch["kilkist"].values())} документів, '
        f'{len(ch["files"])} файлів — без помилок.')


# ---------------------------------------------------------------- publikuj
def token():
    t = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if t:
        return t
    if shutil.which('gh'):
        r = subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    sys.exit('Немає токена GitHub: задайте змінну GH_TOKEN (fine-grained, лише репозиторій індексу, Contents: Read and write).')


def api(method, url, tok, data=None, raw=None, ctype='application/json'):
    if not url.startswith('http'):
        url = 'https://api.github.com' + url
    body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    req = urllib.request.Request(url, data=body, method=method, headers={
        'Authorization': f'Bearer {tok}', 'Accept': 'application/vnd.github+json', 'User-Agent': E.UA,
        'X-GitHub-Api-Version': '2022-11-28', **({'Content-Type': ctype} if body is not None else {})})
    for att in range(4):
        try:
            with urllib.request.urlopen(req, timeout=1800, context=E.ssl_ctx()) as r:
                txt = r.read()
                return json.loads(txt) if txt else None
        except urllib.error.HTTPError as e:
            if e.code in (500, 502, 503, 504) and att < 3:
                time.sleep(5 * (att + 1))
                continue
            raise RuntimeError(f'GitHub {method} {url}: HTTP {e.code} {e.read()[:300]!r}')


def meta_z_chastynoiu(meta, ch, tag, repo):
    meta = meta or {'format': FORMAT, 'repo': repo, 'chastyny': {}}
    c = {k: v for k, v in ch.items()}
    c['tag'] = tag
    meta['chastyny'][ch['chastyna']] = c
    meta['onovleno'] = E.kyiv_now().strftime('%Y-%m-%dT%H:%M')
    meta['repo'] = repo
    return meta


class Konflikt(Exception):
    """meta.json у main змінився між читанням і записом (HTTP 409/422 — інший SHA)."""


def onovyty_meta(chytaty, pysaty, ch, tag, repo, sproby=3):
    """1.0.2 (аудит ЄДРСР № 16): meta.json оновлюється з вмісту й SHA ОДНОГО читання. chytaty() → (meta, sha);
    (None, None) — лише за підтвердженої відсутності файла (404); будь-яка інша помилка читання перериває оновлення
    (раніше запасний шлях gh за збою першого читання писав опис лише з новою частиною, а SHA брав з другого читання —
    інша частина зникала). За конфлікту SHA — перечитати й повторити злиття (до sproby разів). Інші частини, що були
    в описі, мають лишитися — інакше запис не виконується."""
    for sproba in range(1, sproby + 1):
        meta, sha = chytaty()
        buly = set((meta or {}).get('chastyny', {}))
        nova = meta_z_chastynoiu(json.loads(json.dumps(meta)) if meta else None, ch, tag, repo)
        vtracheno = buly - set(nova['chastyny'])
        if vtracheno:
            raise RuntimeError(f'meta.json: після злиття зникли частини {sorted(vtracheno)} — запис скасовано')
        try:
            pysaty(nova, sha)
            return nova
        except Konflikt as e:
            log(f'  meta.json змінився під час публікації ({str(e)[:80]}) — перечитую, спроба {sproba}/{sproby}')
    raise RuntimeError(f'meta.json: конфлікт SHA після {sproby} спроб — опис не оновлено, реліз {tag} уже завантажено')


def cmd_publikuj(a):
    d = os.path.abspath(a.dir)
    ch = json.load(open(os.path.join(d, 'chastyna.json'), encoding='utf-8'))
    pref = 'a' if ch['chastyna'] == 'arkhiv' else 'p'
    tag = f"{pref}-{ch['zibrano'].replace('-', '').replace(':', '').replace('T', '-')}"
    names = sorted(ch['files']) + ['chastyna.json']
    if a.lokalno:                                  # «публікація» в теку: <тека>/<tag>/файли + <тека>/meta.json
        root = os.path.abspath(a.lokalno)
        os.makedirs(os.path.join(root, tag), exist_ok=True)
        for n in names:
            shutil.copy(os.path.join(d, n), os.path.join(root, tag, n))
        mp = os.path.join(root, 'meta.json')
        meta = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else None
        meta = meta_z_chastynoiu(meta, ch, tag, a.repo or 'lokalno')
        json.dump(meta, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        stari = sorted(t for t in os.listdir(root) if t.startswith(pref + '-') and t != tag)
        for t in stari[:max(0, len(stari) - (a.zalyshyty - 1))]:
            shutil.rmtree(os.path.join(root, t), ignore_errors=True)
        log(f'Опубліковано локально: {root}/{tag} ({len(names)} файлів), meta.json оновлено')
        return
    repo = a.repo
    tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not tok and shutil.which('gh'):
        return publikuj_gh(d, ch, tag, names, repo, a.zalyshyty)
    tok = token()
    import base64
    try:                                   # README (і перший коміт порожнього репозиторію — без нього реліз не створити)
        api('GET', f'/repos/{repo}/contents/README.md', tok)
    except RuntimeError as e:
        if 'HTTP 404' not in str(e):
            raise
        api('PUT', f'/repos/{repo}/contents/README.md', tok, {
            'message': 'README', 'content': base64.b64encode(README_INDEKS.encode()).decode(),
            'committer': {'name': E.AUTHOR, 'email': 'viacheslavpleskach-cpu@users.noreply.github.com'}})
    rel = api('POST', f'/repos/{repo}/releases', tok, {
        'tag_name': tag, 'name': f"Індекс ЄДРСР: {ch['chastyna']}, роки {ch['roky'][0]}–{ch['roky'][-1]}, збірка {ch['zibrano']}",
        'body': f"Автор: {E.AUTHOR}. Метадані ЄДРСР (відкриті дані ДСА), розкладені для швидких вибірок edrsr.py. "
                f"Джерела за роками — у chastyna.json. Збирач edrsr_indeks.py {VERSION}.", 'make_latest': 'false'})
    up = rel['upload_url'].split('{')[0]
    t = time.time()
    for i, n in enumerate(names, 1):
        with open(os.path.join(d, n), 'rb') as f:
            data = f.read()
        api('POST', f'{up}?name={urllib.request.quote(n)}', tok, raw=data,
            ctype='application/json' if n.endswith('.json') else 'application/octet-stream')
        if i % 25 == 0:
            log(f'  завантажено {i}/{len(names)} за {time.time() - t:.0f} с')
    # meta.json у main — лише після того, як усі файли релізу на місці
    def chytaty():
        try:
            cur = api('GET', f'/repos/{repo}/contents/meta.json', tok)
        except RuntimeError as e:
            if 'HTTP 404' in str(e):
                return None, None
            raise
        return json.loads(base64.b64decode(cur['content'])), cur['sha']

    def pysaty(meta, sha):
        try:
            api('PUT', f'/repos/{repo}/contents/meta.json', tok, {
                'message': f"meta.json: {ch['chastyna']} {tag}", 'content': base64.b64encode(
                    json.dumps(meta, ensure_ascii=False, indent=1).encode()).decode(),
                'committer': {'name': E.AUTHOR, 'email': 'viacheslavpleskach-cpu@users.noreply.github.com'},
                **({'sha': sha} if sha else {})})
        except RuntimeError as e:
            if 'HTTP 409' in str(e) or 'HTTP 422' in str(e):
                raise Konflikt(str(e))
            raise
    onovyty_meta(chytaty, pysaty, ch, tag, repo)
    # старі релізи цієї частини: лишити --zalyshyty (разом із новим)
    rels = [r for r in api('GET', f'/repos/{repo}/releases?per_page=100', tok) if r['tag_name'].startswith(pref + '-')]
    rels.sort(key=lambda r: r['tag_name'], reverse=True)
    for r in rels[a.zalyshyty:]:
        api('DELETE', f"/repos/{repo}/releases/{r['id']}", tok)
        api('DELETE', f"/repos/{repo}/git/refs/tags/{r['tag_name']}", tok)
        log(f"  видалено старий реліз {r['tag_name']}")
    log(f'Опубліковано: {repo} реліз {tag}, {len(names)} файлів за {time.time() - t:.0f} с; meta.json оновлено')


README_INDEKS = """# edrsr-indeks

Індекс метаданих Єдиного державного реєстру судових рішень для швидких вибірок скриптом
[edrsr.py](https://github.com/viacheslavpleskach-cpu/edrsr-tool) (скіл «edrsr-court-decisions»).

Автор: В'ячеслав Плескач.

Джерело даних — відкриті дані ДСА України: річні набори «Єдиний державний реєстр судових рішень за РРРР рік»
(https://court.gov.ua/opendata/, резерв — https://data.gov.ua). Дані не змінюються, лише розкладаються
інакше; джерело і дата архіву за кожен рік — у `chastyna.json` релізу та в `meta.json`.

- `meta.json` (тут, у main) — опис чинних частин індексу: релізи, роки, джерела, кількість документів, файли з sha256.
- Релізи `a-…` — архівна частина (давні роки, щотижня), `p-…` — поточна (минулий і поточний рік, щоночі).
- Збирає й публікує процес GitHub Actions цього репозиторію (`.github/workflows/zbirka.yml`): поточна частина — щодня
  (~09:23 за Києвом; GitHub може запускати розклад із запізненням), архівна — щонеділі; також вручну (Run workflow).
- Формат — README репозиторію edrsr-tool (розділ «Індекс»), збирач `edrsr_indeks.py`.
"""


def publikuj_gh(d, ch, tag, names, repo, zalyshyty):
    """Публікація через GitHub CLI (gh) — коли токена в змінних немає, а gh авторизований."""
    def gh(*args, inp=None):
        r = subprocess.run(['gh', *args], input=inp, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"gh {' '.join(args[:3])}: {r.stderr.strip()[:300]}")
        return r.stdout
    t = time.time()
    gh('release', 'create', tag, '--repo', repo, '--latest=false',
       '--title', f"Індекс ЄДРСР: {ch['chastyna']}, роки {ch['roky'][0]}–{ch['roky'][-1]}, збірка {ch['zibrano']}",
       '--notes', f"Автор: {E.AUTHOR}. Метадані ЄДРСР (відкриті дані ДСА), розкладені для швидких вибірок edrsr.py. "
                  f"Джерела за роками — у chastyna.json. Збирач edrsr_indeks.py {VERSION}.")
    paths = [os.path.join(d, n) for n in names]
    for i in range(0, len(paths), 40):
        gh('release', 'upload', tag, '--repo', repo, *paths[i:i + 40])
        log(f'  завантажено {min(i + 40, len(paths))}/{len(paths)} за {time.time() - t:.0f} с')
    kom = {'name': E.AUTHOR, 'email': 'viacheslavpleskach-cpu@users.noreply.github.com'}

    def chytaty_fail(path):
        """→ (текст, sha) або (None, None) лише за підтвердженої відсутності (404); інші збої — виняток."""
        try:
            cur = json.loads(gh('api', f'repos/{repo}/contents/{path}'))
        except RuntimeError as e:
            if 'HTTP 404' in str(e) or 'Not Found' in str(e):
                return None, None
            raise
        return base64.b64decode(cur['content']).decode(), cur['sha']

    if chytaty_fail('README.md')[0] is None:
        gh('api', '-X', 'PUT', f'repos/{repo}/contents/README.md', '--input', '-', inp=json.dumps(
            {'message': 'README', 'content': base64.b64encode(README_INDEKS.encode()).decode(), 'committer': kom}))

    def chytaty():
        t_, sha = chytaty_fail('meta.json')
        return (json.loads(t_) if t_ is not None else None), sha

    def pysaty(meta, sha):
        body = {'message': f"meta.json: {ch['chastyna']} {tag}", 'committer': kom, **({'sha': sha} if sha else {}),
                'content': base64.b64encode(json.dumps(meta, ensure_ascii=False, indent=1).encode()).decode()}
        try:
            gh('api', '-X', 'PUT', f'repos/{repo}/contents/meta.json', '--input', '-', inp=json.dumps(body))
        except RuntimeError as e:
            if 'HTTP 409' in str(e) or 'HTTP 422' in str(e):
                raise Konflikt(str(e))
            raise
    onovyty_meta(chytaty, pysaty, ch, tag, repo)
    pref = tag.split('-')[0] + '-'
    tags = sorted((r['tagName'] for r in json.loads(gh('release', 'list', '--repo', repo, '--limit', '200', '--json', 'tagName'))
                   if r['tagName'].startswith(pref)), reverse=True)
    for old in tags[zalyshyty:]:
        gh('release', 'delete', old, '--repo', repo, '--cleanup-tag', '-y')
        log(f'  видалено старий реліз {old}')
    log(f'Опубліковано (gh): {repo} реліз {tag}, {len(names)} файлів за {time.time() - t:.0f} с; meta.json оновлено')


def main():
    E.utf8_streams()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    b = sp.add_parser('build')
    b.add_argument('--chastyna', choices=['arkhiv', 'potochna'], required=True)
    b.add_argument('--out', required=True)
    b.add_argument('--roky', help='інші роки, ніж типові для частини (напр. 2021-2026 для перевірки)')
    b.add_argument('--local', help='тека з архівами edrsr_data_РРРР.zip')
    b.add_argument('--dzherelo', choices=['auto', 'portal', 'dsa'], default='auto')
    b.add_argument('--cache', help='тека кешу річних архівів (типово ~/.cache/edrsr)')
    b.add_argument('--memory', default='4GB', help='ліміт пам\'яті DuckDB (NAS з 8 ГБ — 4GB)')
    b.add_argument('--temp', help='тимчасова тека (типово <out>.tmp; потрібно місце ~2× розміру частини)')
    b.add_argument('--novi-dniv', type=int, default=30, help='за скільки днів робити файли novi_* (типово 30)')
    p = sp.add_parser('perevir')
    p.add_argument('--dir', required=True)
    p.add_argument('--sha', action='store_true', help='також перерахувати sha256 усіх файлів')
    u = sp.add_parser('publikuj')
    u.add_argument('--dir', required=True)
    u.add_argument('--repo', default='viacheslavpleskach-cpu/edrsr-indeks')
    u.add_argument('--zalyshyty', type=int, default=2, help='скільки релізів частини лишати (разом із новим)')
    u.add_argument('--lokalno', help='«опублікувати» в теку замість GitHub (тести, перевірка на ПК)')
    a = ap.parse_args()
    if getattr(a, 'cache', None):
        E.CACHE = os.path.abspath(a.cache)
    {'build': cmd_build, 'perevir': cmd_perevir, 'publikuj': cmd_publikuj}[a.cmd](a)


if __name__ == '__main__':
    main()

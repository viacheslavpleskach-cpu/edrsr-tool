#!/usr/bin/env python3
"""Покажчик номерів ЄРДР: номер кримінального провадження → усі судові рішення обраних судів, у текстах яких він є.

Автор: В'ячеслав Плескач. Версія 1.12.1 (23.12.2026; реєстр пропозицій № 347): документ, який знову не завантажився чи
якого знову немає на сервері (404) за тих самих метаданих, — не зміна, і реліз лише через нього не публікується; після
щотижневої звірки реліз публікується завжди, інакше її дата не збереглася б. Версія 1.12.0 (23.12.2026; реєстр пропозицій № 341): команда porivniaty — порівняння двох
релізів покажчика (лише читання). Версія 1.11.0 (23.12.2026; реєстр пропозицій № 329): dorakhunok --pereglianuty-nepidtverdzheni —
дострокова звірка документів, у парах яких є зв'язок без контексту ЄРДР (zviazok = 'kandydat'), щоб після зміни правил
розбору не чекати щотижневої звірки (до 13 тижнів); розклад і поля щотижневої звірки не змінюються. Версія 1.10.1 (22.12.2026): контекст описок — спільний з edrsr.py 4.8.5. Версія 1.10.0 (22.12.2026; аудит ЄДРСР, № 9 і 37, реєстр пропозицій № 328, 329): щотижнева
звірка вмісту — за датою звірки документа (cherha_zvirky): пропущена чи невдала неділя надолужується найближчим
дорахунком, друга звірка того самого тижня не виконується, документи, не звірені понад 13 тижнів, — у чергу (не більше
ZVIRKA_MEZHA на запуск, найдавніші першими); текст не завантажився під час звірки — пари й дата документа лишаються
попередні, а не зникають; у zvirka_vmistu — журнал груп (hrupy: документів, найдавніша дата звірки, без дати),
naidavnisha, prostrocheno; номер вигляду ЄРДР з роком до 2012 і контекстом ЄРДР — завжди в описках (раніше після
«проваджень № …» губився). Версія 1.9.0 (21.12.2026; аудит ЄДРСР, рецензія раунду 3, № 37): група щотижневої звірки
вмісту — наскрізний номер тижня (без збою на 53-му тижні ISO), у zvirka_vmistu — hrupa, zaplanovano, vidkladeno,
ne_pidtverdzheno, perevireno; в erdr.json — походження збирача. Версія 1.8.0 (20.12.2026; аудит ЄДРСР № 31, залишок): в erdr.json — testy_zbiracha і zapusk_zbirky,
як у edrsr_indeks.py 1.3.0. Версія 1.7.0 (20.12.2026; незалежний аудит ЄДРСР № 18, залишок): текст, порожній чи
коротший за E.MIN_ZNAKIV після перетворення HTML/RTF, — окремий стан tekst = -4 без пар (раніше з нього бралися номери
як з повноцінного тексту, а відсутність номера виглядала як «номера немає»); такі документи дорахунок повторює раз на
тиждень, як 404; в erdr.json за роками — neprydatnyi_tekst і bez_nomera (текст придатний, номера ЄРДР у ньому немає).
Версія 1.6.0 (20.12.2026; реєстр пропозицій № 222, шлях «без перебудови»): у pary_РРРР —
zviazok (номер провадження акта / згадка іншого провадження / без контексту ЄРДР — edrsr.erdr_analiz), у dok_РРРР —
publikatsiia (povna / skorochena / ne_vstanovleno — edrsr.vyd_publikatsii) і prydatnist_motyvy (tak / ni /
ne_vstanovleno); числа зі стороннім контекстом («рахунок», «договір») — в описки, а не в пари. Нові й змінені
документи отримують поля одразу, наявні — під час щотижневої звірки вмісту (частина doc_id % 13; повне охоплення —
за 13 тижнів); до того — NULL («невідомо»). В erdr.json — oznaky_vid і в kilkist: z_oznakamy, bez_oznak, skorocheni.
Повна перебудова — окреме рішення власника (№ 222, відкладено).
Версія 1.5.0 (20.12.2026; незалежний аудит ЄДРСР № 17): рік у номері — 2012–2039 і не пізніше
року ухвалення акта (edrsr.py 4.6.0: ERDR_RE, erdr_analiz); числа того самого вигляду з роком 2010–2011 чи пізнішим за
рік акта йдуть в opysky_РРРР, а не в пари; уже зібрані пари з таким роком edrsr.py 4.6.0 відкидає під час пошуку.
Версія 1.4.0 (20.12.2026; незалежний аудит ЄДРСР № 18): документ без адреси тексту, не
вилучений з доступу, — окремий стан tekst = -3 і поле bez_adresy в erdr.json (раніше разом із вилученими — -1, і
категорія «вилучено» була завищена); старі релізи — до наступного дорахунку зміненого документа чи повної збірки.
Версія 1.3.0 (20.12.2026; незалежний аудит ЄДРСР № 9 і 10): у dok_РРРР — відбиток метаданих
документа (vidbytok: номер справи, дата ухвалення, адреса тексту, статус), хеш тексту (tekst_sha) і дата звірки
(vmist_pereviryv); зміна відбитка — текст наново і повна заміна пар документа в УСІХ роках (перенесення між роками;
документ у кількох роках — переобробляється); виправлення тексту за сталої адреси — щотижнева звірка вмісту частинами
(у неділю чи з --zvirka-vmistu: doc_id % 13 = тиждень ISO % 13, повний цикл — 13 тижнів); реліз без відбитків — перший
прохід лише записує відбитки з поточних метаданих без завантажень (документи, чий ключ справи чи дата вже відрізняються,
— наново); документи, яких немає в поточних метаданих, не вилучаються, а лічаться (ne_v_metadanykh); в erdr.json і
erdr_meta.json — vidbytky_vid, zvirka_vmistu, prychyny_zmin, kliuch_versiia; perevir — той самий doc_id в іншому році;
k — ключ справи версії 2. Версія 1.2.1 (20.12.2026): в erdr.json — коміт збирача, sha256 скриптів і версії залежностей
(zbirach_git, skrypty_sha256, zalezhnosti; аудит ЄДРСР № 31). Версія 1.2.0 (20.12.2026): поле perevireno в erdr_meta.json — час останнього успішного
збору чи дорахування, також без змін (команда vidmitka); підсумок причин помилок завантаження текстів у журналі (404 —
теж серед причин). Версія 1.1.0 (19.12.2026): документ, на файл якого сервер текстів відповідає 404 (файлу немає),
отримує tekst = -2 і щоденний дорахунок його не повторює — лише щонеділі (і з --povtoryty-404); кількість таких документів —
nemaie_failu в erdr.json / erdr_meta.json (у першій збірці 2018–2019 — 6 551 документ 2019 р., повторно оприлюднені
17.02.2023). Версія 1.0.0 (19.12.2026).

Навіщо. Номери ЄРДР у текстах ЄДРСР не знеособлені, але в метаданих їх немає, а `edrsr.py erdr` знаходить зв'язки лише
в межах однієї вибірки з уже завантаженими текстами. Покажчик зберігає пари «номер ЄРДР — документ» для обраних судів і
років, тож `edrsr.py erdr --nomer … / --case …` без `--in` шукає по всьому покажчику за секунди.
Обсяг (рішення власника 19.12.2026, пілот — «ЄРДР_пілот_контекст_і_план.md» проєкту «СДІ»): кримінальні документи
(justice_kind 2), ухвалені з 2018 р., чотирьох судів — Печерський районний суд м. Києва (2606), Київський апеляційний
суд (4824), Вищий антикорупційний суд (4910), Касаційний кримінальний суд ВС (9941).

Файли (реліз e-РРРРММДД-ГГХХ у edrsr-indeks; опис — erdr_meta.json у main), по року УХВАЛЕННЯ:
  pary_РРРР.parquet    — пара (номер ЄРДР, документ): erdr, doc_id, k (ключ справи), cause_num, court_code, court_name,
                         adjudication_date, judgment_code, judgment_form, judge, pozytsiia (shapka / motyvuvalna /
                         rezoliutyvna — частина тексту, де номер трапився вперше);
  opysky_РРРР.parquet  — числа після «провадження №» іншої довжини, ніж 17 цифр (імовірні описки): nomer + ті самі
                         колонки документа; edrsr.py зіставляє їх з номером запиту (одна цифра пропущена чи зайва);
  dok_РРРР.parquet     — облік документів: doc_id, k, court_code, adjudication_date, date_publ, status, tekst
                         (1 — текст прочитано, 0 — не вдалося завантажити, -1 — вилучено з доступу (status 0; до 1.4.0 —
                         також документи без адреси тексту), -3 — у метаданих немає адреси тексту, документ не вилучено (з 1.4.0),
                         -2 — на сервері текстів файлу немає (404; з 1.1.0); -3 — не вилучено, адреси тексту немає
                         (1.4.0); -4 — текст порожній чи закороткий після перетворення (1.7.0)),
                         nomeriv; з 1.3.0 — vidbytok, tekst_sha, vmist_pereviryv (у релізах до 1.3.0 цих колонок немає);
  erdr.json            — опис: суди, роки, кількість, джерело метаданих, файли з sha256.
Тексти в покажчик не потрапляють (читаються й одразу відкидаються).

Команди:
  zbir       --out ТЕКА --roky 2018-2020 [--baza ТЕКА|auto|none] [--sudy …] [--limit N] [--threads 16]
             — повністю перебудувати ці роки; решта років — з --baza (auto — чинний реліз з GitHub)
  dorakhunok --out ТЕКА [--baza auto|ТЕКА] — нові й змінені документи всіх років (нове оприлюднення, вилучення з
             доступу, повтор невдалих завантажень); роки, яких ще немає (новий рік), — повністю;
             --pereglianuty-nepidtverdzheni — також документи зі зв'язком «не підтверджено» (1.11.0; разово, після
             зміни правил розбору)
  perevir    --dir ТЕКА [--sha]
  publikuj   --dir ТЕКА --repo ВЛАСНИК/РЕПО [--zalyshyty 2] [--lokalno ТЕКА] [--lantsiuh 'РОКИ;РОКИ']
  vidmitka   --repo ВЛАСНИК/РЕПО [--lokalno ТЕКА] — дорахування без змін: лише поле perevireno в erdr_meta.json
             (реліз не публікується), щоб було видно, що дорахування працює («Сторож Judex», крок 2а д))
  porivniaty --do ДЖЕРЕЛО --pislia ДЖЕРЕЛО [--json ФАЙЛ] — що змінилося між двома релізами: пари, типи зв'язку,
             документи, описки, чому зникли пари (1.12.0). ДЖЕРЕЛО — тека, тег релізу (e-РРРРММДД-ГГХХ; на GitHub
             лежать лише два останні) або auto — чинний реліз. Нічого не змінює й не публікує
Поля erdr_meta.json: tag, zibrano (час збірки релізу за Києвом), perevireno (з 1.2.0: час останнього успішного збору чи
дорахування за Києвом, також коли змін немає), roky, lantsiuh, kilkist по роках (dokumentiv, z_tekstom,
ne_zavantazheno, nemaie_failu (з 1.1.0), vylucheno, z_nomerom, par, nomeriv), files.
Токен для publikuj — GH_TOKEN або GITHUB_TOKEN (Contents: Read and write лише для репозиторію індексу).
Навантаження на od.reyestr.court.gov.ua: власний User-Agent, 16 потоків (≈20 док/с, пілот 19.12.2026 — без 429/503);
після 50 відповідей 429/503 збір зупиняється без публікації (код 3) — частковий рік не публікується.

Приклад (edrsr.py лежить поруч):
  python3 -I erdr_indeks.py zbir --roky 2025 --out ix_erdr --baza none
  python3 -I erdr_indeks.py perevir --dir ix_erdr --sha
  python3 -I erdr_indeks.py publikuj --dir ix_erdr --lokalno /tmp/vyd
"""
import argparse, collections, csv, datetime, glob, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, threading, time
import urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

VERSION = '1.12.1'
FORMAT = 1
HERE = os.path.dirname(os.path.abspath(__file__))
SUDY = '2606,4824,4910,9941'
VID = 2018
PREF = 'e'
META = 'erdr_meta.json'
MAKS_429 = 50
POVTOR_404_DEN = 6          # 1.1.0: документи з tekst = -2 (404) дорахунок повторює лише в цей день тижня (6 — неділя)
# 1.3.0 (незалежний аудит ЄДРСР № 9, рішення власника 20.12.2026): відбиток метаданих документа — зміна номера справи,
# дати ухвалення, адреси тексту чи статусу = текст наново і повна заміна пар документа (у всіх роках: перенесення між
# роками перевіряється за doc_id глобально). Виправлення тексту за сталої адреси — щотижнева повторна звірка вмісту
# (за тиждень, що закінчується днем POVTOR_404_DEN; 1.10.0 — cherha_zvirky) частинами: документи з doc_id % ZVIRKA_CHASTKA = (наскрізний номер тижня) % ZVIRKA_CHASTKA — повний
# цикл за ZVIRKA_CHASTKA тижнів (≈60 тис. текстів, ≈50 хв за тиждень). Для релізів без відбитків перший прохід лише
# рахує відбитки з поточних метаданих без завантажень (ті, чий ключ справи чи дата вже відрізняються, — наново);
# зв'язки, зібрані до vidbytky_vid, на зміну адреси тексту не перевірено.
VIDBYTOK_POLIA = ('cause_num', 'adjudication_date', 'doc_url', 'status')
ZVIRKA_CHASTKA = 13
ZVIRKA_NE_CHASTISHE = 7     # 1.10.0 (№ 37): документ, звірений чи завантажений менш ніж стільки днів тому, не звіряється
ZVIRKA_MEZHA = 130000       # 1.10.0: звірок за один запуск (≈2 групи; ≈1 год 20 хв за 27 док/с — у межах 350 хв процесу)


PRYCHYNA_NEPIDTV = 'дострокова звірка зв\'язків «не підтверджено»'   # 1.11.0 (№ 329)


def load_edrsr():
    for p in (os.path.join(HERE, 'edrsr.py'), os.path.join(HERE, 'scripts', 'edrsr.py')):
        if os.path.exists(p):
            spec = importlib.util.spec_from_file_location('edrsr', p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            return m, p
    sys.exit('Немає edrsr.py поруч з erdr_indeks.py (потрібна версія 4.1.5+).')


E, E_PATH = load_edrsr()
log = E.log
UA = f'erdr_indeks.py/{VERSION} (+https://github.com/viacheslavpleskach-cpu/edrsr-tool)'

PARY_KOL = ['erdr', 'doc_id', 'k', 'cause_num', 'court_code', 'court_name', 'adjudication_date', 'judgment_code',
            'judgment_form', 'judge', 'pozytsiia', 'zviazok']   # 1.6.0 (№ 222): zviazok
OPYSKY_KOL = ['nomer'] + PARY_KOL[1:10]
DOK_KOL = ['doc_id', 'k', 'court_code', 'adjudication_date', 'date_publ', 'status', 'tekst', 'nomeriv',
           'vidbytok', 'tekst_sha', 'vmist_pereviryv',          # 1.3.0 (№ 9): відбиток метаданих, хеш тексту, дата звірки
           'publikatsiia', 'prydatnist_motyvy']                  # 1.6.0 (№ 222): тип публікації, придатність для мотивів
TYPY = {'doc_id': 'BIGINT', 'judgment_code': 'INTEGER', 'adjudication_date': 'DATE', 'date_publ': 'DATE',
        'status': 'INTEGER', 'tekst': 'INTEGER', 'nomeriv': 'INTEGER', 'vmist_pereviryv': 'DATE',
        'zviazok': 'VARCHAR', 'publikatsiia': 'VARCHAR', 'prydatnist_motyvy': 'VARCHAR'}   # 1.6.0: '' → NULL («невідомо»)


def vidbytok(r):
    """1.3.0 (№ 9): відбиток метаданих документа (номер справи, дата ухвалення, адреса тексту, статус)."""
    return hashlib.sha256('\x1f'.join(str(r.get(k) or '').strip()[:10] if k == 'adjudication_date' else
                                      str(r.get(k) or '').strip() for k in VIDBYTOK_POLIA).encode('utf-8')).hexdigest()[:16]


def tekst_sha(tx):
    return hashlib.sha256(re.sub(r'\s+', ' ', tx).strip().encode('utf-8')).hexdigest()[:16]

# частини тексту: «ВСТАНОВИВ» відкриває мотивувальну, остання «УХВАЛИВ/ПОСТАНОВИВ/ЗАСУДИВ/ВИРІШИВ:» — резолютивну
MOTYV_RE = re.compile(r'В\s*С\s*Т\s*А\s*Н\s*О\s*В\s*И\s*(?:В|Л\s*А)\b')
REZ_RE = re.compile(r'(?:У\s*Х\s*В\s*А\s*Л\s*И\s*(?:В|Л\s*А)|П\s*О\s*С\s*Т\s*А\s*Н\s*О\s*В\s*И\s*(?:В|Л\s*А)|'
                    r'З\s*А\s*С\s*У\s*Д\s*И\s*(?:В|Л\s*А)|В\s*И\s*Р\s*І\s*Ш\s*И\s*(?:В|Л\s*А))\s*:')


def pozytsiia(tekst, poz, m=None, rz=None):
    if m or rz:
        if rz is not None and poz >= rz and (m is None or rz > m):
            return 'rezoliutyvna'
        if m is not None and poz >= m:
            return 'motyvuvalna'
        return 'shapka'
    v = poz / max(len(tekst), 1)
    return 'shapka' if v < 0.15 else ('rezoliutyvna' if v > 0.85 else 'motyvuvalna')



def rozbir(tekst, data_akta=None):
    """Номери ЄРДР (перше входження і частина тексту) та описки одного тексту. 1.5.0 (№ 17): номер із роком, пізнішим
    за рік ухвалення акта, — до описок, а не до пар."""
    m = MOTYV_RE.search(tekst)
    rz = None
    for x in REZ_RE.finditer(tekst):
        rz = x
    m, rz = (m.start() if m else None), (rz.start() if rz else None)
    pershe = {}
    for x in E.ERDR_RE.finditer(tekst):
        pershe.setdefault(''.join(x.groups()), x.start())
    rik = E._rik(data_akta)
    pizni = [n for n in pershe if rik and int(n[1:5]) > rik]
    nomery = {n: pozytsiia(tekst, p, m, rz) for n, p in pershe.items() if n not in pizni}
    # 1.10.0 (№ 329): рік до запровадження ЄРДР — теж описка, хоч би як було написано перед номером («проваджень № …»)
    ranni = [''.join(x.groups()) for x in E.ERDR_SHYROKYI_RE.finditer(tekst)
             if int(x.group(2)) < E.ERDR_PERSHYI_RIK and E.KONTEKST_ERDR_RE.search(tekst[max(0, x.start() - 150):x.start()])]
    opysky = list(dict.fromkeys([o for o in E.OPYSKA_RE.findall(tekst) if len(o) != 17 or o not in nomery] + pizni + ranni))
    return nomery, opysky


def oznaky(tekst, data_akta, nomery, opysky):
    """1.6.0 (№ 222): тип зв'язку кожного номера й тип публікації тексту (функції edrsr.py 4.6.0). Число, яке
    edrsr.erdr_analiz відкидає (сторонній контекст), — з пар в описки. → (nomery, opysky, {'zviazky', 'publikatsiia',
    'prydatnist_motyvy'})."""
    an = E.erdr_analiz(tekst, data_akta)
    vidk = [n for n in nomery if n not in an['nomery']]
    nomery = {n: p for n, p in nomery.items() if n not in vidk}
    pub = E.vyd_publikatsii(tekst)['publikatsiia']
    if len(re.sub(r'\s+', ' ', tekst).strip()) < E.MIN_ZNAKIV:
        pub = 'ne_vstanovleno'
    pryd = {'povna': 'tak', 'skorochena': 'ni'}.get(pub, 'ne_vstanovleno')
    return nomery, list(dict.fromkeys(list(opysky) + vidk)), {
        'zviazky': {n: an['nomery'][n]['zviazok'] for n in nomery}, 'publikatsiia': pub, 'prydatnist_motyvy': pryd}


# ---------------------------------------------------------------- метадані
def vybirka(roky, sudy, tmp):
    """Метадані документів (із вилученими) за роками ухвалення — через edrsr.py meta (індекс edrsr-indeks)."""
    y = E.this_year()
    out = os.path.join(tmp, 'meta.tsv')
    cmd = [sys.executable, '-I', E_PATH, 'meta', '--years', f'{min(roky)}-{y}', '--court', sudy, '--kind', '2',
           '--from', f'{min(roky)}-01-01', '--to', f'{max(roky)}-12-31', '--include-removed', '--out', out]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    sys.stderr.write(r.stderr[-3000:])
    if r.returncode != 0 or not os.path.exists(out):
        sys.exit(f'edrsr.py meta завершився з кодом {r.returncode}')
    rows = [x for x in E.read_tsv(out) if x['adjudication_date'][:4].isdigit() and int(x['adjudication_date'][:4]) in roky]
    dzh = {}
    try:
        dzh = json.load(open(out + '.pidsumok.json', encoding='utf-8')).get('dzherela', {})
    except Exception:
        pass
    return rows, dzh


# ---------------------------------------------------------------- тексти
class Zbir:
    def __init__(self, threads):
        self.threads = threads
        self.ctx = E.ssl_ctx()
        self.blok = 0                     # відповіді 429/503
        self.stop = threading.Event()
        self.lock = threading.Lock()

    def tekst(self, url):
        err = ''
        for att in range(4):
            if self.stop.is_set():
                return None, 'зупинено'
            try:
                data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}),
                                              timeout=40, context=self.ctx).read()
                if len(data) < 300:
                    raise IOError('порожня відповідь')
                raw = data.decode('cp1251', 'replace')
                if raw.lstrip().startswith('{\\rtf'):
                    sr = importlib.import_module('striprtf.striprtf')
                    return sr.rtf_to_text(raw, errors='ignore'), ''
                return E.html_to_text(raw), ''
            except urllib.error.HTTPError as e:
                err = f'HTTP {e.code}'
                if e.code == 404:
                    break
                if e.code in (429, 503):
                    with self.lock:
                        self.blok += 1
                        if self.blok >= MAKS_429:
                            self.stop.set()
                    time.sleep(20 * (att + 1))
                    continue
            except Exception as e:
                err = str(e)[:80]
            time.sleep(2 * (att + 1))
        return None, err

    def obrobyty(self, rows):
        """→ {doc_id: (tekst 1/0/-2, nomery {n: pozytsiia}, opysky [..], хеш тексту)} для документів зі status≠0 і посиланням."""
        todo = [r for r in rows if r.get('status') != '0' and r.get('doc_url')]
        res, t, n, pom = {}, time.time(), 0, 0
        prychyny = collections.Counter()
        koly = {}                                         # причина → (перша, остання) секунда від початку
        log(f'Тексти: {len(todo)} документів, {self.threads} потоків')

        def one(r):
            tx, err = self.tekst(r['doc_url'])
            if tx is None:
                return r['doc_id'], (-2 if err == 'HTTP 404' else 0, {}, []), err
            if len(re.sub(r'\s+', ' ', tx).strip()) < E.MIN_ZNAKIV:   # 1.7.0 (аудит № 18): порожній чи обрізаний після HTML/RTF
                return r['doc_id'], (-4, {}, [], tekst_sha(tx)), ''
            nomery, opysky = rozbir(tx, r.get('adjudication_date'))
            nomery, opysky, dod = oznaky(tx, r.get('adjudication_date'), nomery, opysky)
            return r['doc_id'], (1, nomery, opysky, tekst_sha(tx), dod), ''
        with ThreadPoolExecutor(self.threads) as ex:
            for doc_id, v, err in ex.map(one, todo):
                res[doc_id] = v
                n += 1
                pom += v[0] in (0, -2)
                if v[0] in (0, -2):
                    pr = err or 'невідомо'
                    prychyny[pr] += 1
                    s_ = round(time.time() - t)
                    koly[pr] = (koly.get(pr, (s_, s_))[0], s_)
                if n % 2000 == 0 or n == len(todo):
                    dt_ = time.time() - t
                    log(f'  {n}/{len(todo)} за {dt_:.0f} с ({n / max(dt_, 1):.1f} док/с), помилок {pom}, 429/503: {self.blok}')
        if prychyny:
            log('Причини помилок (кількість; з якої до якої секунди від початку): ' + '; '.join(
                f'{pr} — {k} ({koly[pr][0]}–{koly[pr][1]} с)' for pr, k in prychyny.most_common(5))
                + (f'; інших причин — {len(prychyny) - 5}' if len(prychyny) > 5 else ''))
        if self.stop.is_set():
            log(f'ЗУПИНЕНО: od.reyestr.court.gov.ua відповів 429/503 {self.blok} разів — збір перервано, нічого не '
                f'публікується (повторити пізніше; потоків не збільшувати)')
            sys.exit(3)
        return res


# ---------------------------------------------------------------- файли року
def rik_doc(r):
    return int(r['adjudication_date'][:4])


def ryadky(rows, res):
    """Рядки трьох таблиць для документів rows за результатами obrobyty."""
    pary, opysky, dok = [], [], []
    for r in rows:
        k = E.case_key(r['cause_num'])
        spil = [r['doc_id'], k, r['cause_num'], r['court_code'], r['court_name'], r['adjudication_date'],
                r['judgment_code'], r['judgment_form'], r['judge']]
        v = res.get(r['doc_id'], (-1, {}, []))
        tekst, nomery, op = v[:3]
        sha = v[3] if len(v) > 3 else ''
        dod = v[4] if len(v) > 4 else {}               # 1.6.0 (№ 222): без ознак — порожньо (NULL, «невідомо»)
        if r.get('status') == '0':
            tekst = -1
        elif not r.get('doc_url'):                     # 1.4.0 (аудит № 18): не вилучено, але адреси тексту немає
            tekst = -3
        for n, poz in nomery.items():
            pary.append([n] + spil + [poz, dod.get('zviazky', {}).get(n, '')])
        for o in op:
            opysky.append([o] + spil)
        dok.append([r['doc_id'], k, r['court_code'], r['adjudication_date'], r.get('date_publ') or '',
                    r.get('status') or '', tekst, len(nomery), vidbytok(r), sha,
                    E.kyiv_now().strftime('%Y-%m-%d') if sha else '', dod.get('publikatsiia', ''),
                    dod.get('prydatnist_motyvy', '')])
    return pary, opysky, dok


def zapys_tsv(path, kol, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE, escapechar='\\')
        w.writerow(kol)
        for r in rows:
            w.writerow([str(x).replace('\t', ' ').replace('\n', ' ') for x in r])


def sql_kol(kol):
    return ', '.join(f"CAST(NULLIF({c}, '') AS {TYPY[c]}) AS {c}" if c in TYPY else c for c in kol)


def zapys_roku(con, out, nazva, rik, kol, tsv_novi, stari=None, vyluchyty=None):
    """<nazva>_<rik>.parquet = (stari без doc_id з vyluchyty) ∪ нові з TSV, сортування за ключем пошуку."""
    dst = os.path.join(out, f'{nazva}_{rik}.parquet')
    novi = (f"SELECT {sql_kol(kol)} FROM read_csv('{tsv_novi}', delim='\t', header=true, all_varchar=true, quote='', "
            f"escape='\\', columns={{{', '.join(repr(c) + ': ' + repr('VARCHAR') for c in kol)}}})")
    chastyny = [novi]
    if stari and os.path.exists(stari):
        umova = ''
        if vyluchyty:
            con.execute('CREATE OR REPLACE TEMP TABLE vyl(doc_id BIGINT)')
            con.executemany('INSERT INTO vyl VALUES (?)', [(int(i),) for i in vyluchyty])
            umova = ' WHERE doc_id NOT IN (SELECT doc_id FROM vyl)'
        chastyny.insert(0, f"SELECT {stari_kolonky(con, stari, kol)} FROM read_parquet('{stari}'){umova}")
    poriadok = {'pary': 'erdr, doc_id', 'opysky': 'nomer, doc_id', 'dok': 'doc_id'}[nazva]
    tmp = dst + '.tmp'
    con.execute(f"COPY (SELECT * FROM ({' UNION ALL '.join(chastyny)}) ORDER BY {poriadok}) TO '{tmp}' "
                f"(FORMAT parquet, COMPRESSION zstd)")
    os.replace(tmp, dst)


def stari_kolonky(con, path, kol):
    """1.3.0: колонки старого файла; яких немає (файли до 1.3.0 — vidbytok, tekst_sha, vmist_pereviryv) — NULL."""
    ie = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{path}')").fetchall()}
    return ', '.join(c if c in ie else f"CAST(NULL AS {TYPY.get(c, 'VARCHAR')}) AS {c}" for c in kol)


def doplnyty_vidbytky(con, out, rik, vb):
    """1.3.0: записати відбитки vb {doc_id: відбиток} у dok_<rik> без завантаження текстів (решта рядка — як була)."""
    if not vb:
        return
    dst = os.path.join(out, f'dok_{rik}.parquet')
    con.execute('CREATE OR REPLACE TEMP TABLE vb(doc_id BIGINT, v VARCHAR)')
    con.executemany('INSERT INTO vb VALUES (?, ?)', [(int(i), v) for i, v in vb.items()])
    sel = stari_kolonky(con, dst, DOK_KOL)
    tmp = dst + '.tmp'
    con.execute(f"COPY (SELECT * REPLACE (coalesce(vb.v, d.vidbytok) AS vidbytok) FROM (SELECT {sel} FROM "
                f"read_parquet('{dst}')) d LEFT JOIN vb USING (doc_id) ORDER BY doc_id) TO '{tmp}' (FORMAT parquet, COMPRESSION zstd)")
    os.replace(tmp, dst)


# ---------------------------------------------------------------- база (чинний реліз)
def meta_url(repo):
    return os.environ.get('EDRSR_ERDR', f'https://raw.githubusercontent.com/{repo}/main/{META}')


def zavantazh_bazu(baza, repo, out):
    """Файли чинного релізу в out. baza: auto — з GitHub; тека — скопіювати; none — порожньо. → опис (erdr.json) чи None."""
    os.makedirs(out, exist_ok=True)
    if baza == 'none':
        return None
    if baza != 'auto':
        for p in glob.glob(os.path.join(baza, '*')):
            if os.path.isfile(p):
                shutil.copy2(p, out)
        f = os.path.join(out, 'erdr.json')
        return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else None
    try:
        meta = json.loads(E.http_get(meta_url(repo), 60))
    except Exception as e:
        if '404' in str(e):
            log('Покажчика ще немає (erdr_meta.json не знайдено) — збираю з нуля')
            return None
        raise
    tag = meta['tag']
    for n, info in meta['files'].items():
        p = os.path.join(out, n)
        url = f'https://github.com/{repo}/releases/download/{tag}/{urllib.request.quote(n)}'
        with open(p, 'wb') as f:
            f.write(E.http_get(url, 300))
        if sha256(p) != info['sha256']:
            sys.exit(f'Файл {n} релізу {tag} не збігся за sha256')
    log(f'База: реліз {tag} ({len(meta["files"])} файлів)')
    return json.load(open(os.path.join(out, 'erdr.json'), encoding='utf-8'))


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def pokhodzhennia():
    """1.2.1 (аудит ЄДРСР № 31): коміт збирача, sha256 скриптів і версії залежностей — в описі релізу."""
    r = {'zbirach_git': None, 'skrypty_sha256': {}, 'zalezhnosti': {'python': sys.version.split()[0]}}
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        g = subprocess.run(['git', '-C', here, 'rev-parse', 'HEAD'], capture_output=True, text=True, timeout=10)
        if g.returncode == 0:
            r['zbirach_git'] = g.stdout.strip()
    except Exception:
        pass
    for n in ('erdr_indeks.py', 'edrsr.py'):
        if os.path.exists(os.path.join(here, n)):
            r['skrypty_sha256'][n] = sha256(os.path.join(here, n))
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


def opys(out, sudy, dzherela, rezhym, zbirky=None):
    """erdr.json: суди, роки, кількість за роками, файли з sha256."""
    duckdb = E.need('duckdb')
    con = duckdb.connect()
    roky, kilk = [], {}
    for p in sorted(glob.glob(os.path.join(out, 'dok_*.parquet'))):
        rik = int(re.search(r'dok_(\d{4})', p).group(1))
        roky.append(rik)
        d = con.execute(f"SELECT count(*), count(*) FILTER (WHERE tekst = 1), count(*) FILTER (WHERE tekst = 0), "
                        f"count(*) FILTER (WHERE tekst = -1), count(*) FILTER (WHERE nomeriv > 0), "
                        f"count(*) FILTER (WHERE tekst = -2), count(*) FILTER (WHERE vidbytok IS NULL), "
                        f"count(*) FILTER (WHERE tekst = 1 AND tekst_sha IS NULL), count(*) FILTER (WHERE tekst = -3), "
                        f"count(*) FILTER (WHERE tekst = 1 AND publikatsiia IS NOT NULL), "
                        f"count(*) FILTER (WHERE tekst = 1 AND publikatsiia IS NULL), "
                        f"count(*) FILTER (WHERE publikatsiia = 'skorochena'), "
                        f"count(*) FILTER (WHERE tekst = -4), count(*) FILTER (WHERE tekst = 1 AND nomeriv = 0) "
                        f"FROM (SELECT {stari_kolonky(con, p, DOK_KOL)} FROM read_parquet('{p}'))").fetchone()
        pr = con.execute(f"SELECT count(*), count(DISTINCT erdr) FROM read_parquet('{out}/pary_{rik}.parquet')").fetchone()
        kilk[str(rik)] = dict(dokumentiv=d[0], z_tekstom=d[1], ne_zavantazheno=d[2], nemaie_failu=d[5],
                              vylucheno=d[3], z_nomerom=d[4], par=pr[0], nomeriv=pr[1],
                              bez_vidbytka=d[6], bez_hesha_tekstu=d[7],       # 1.3.0 (№ 9)
                              bez_adresy=d[8],                                # 1.4.0 (№ 18): не вилучено, адреси тексту немає
                              z_oznakamy=d[9], bez_oznak=d[10], skorocheni=d[11],   # 1.6.0 (№ 222)
                              neprydatnyi_tekst=d[12], bez_nomera=d[13])           # 1.7.0 (аудит № 18)
    imena = {}
    for p in sorted(glob.glob(os.path.join(out, 'dok_*.parquet'))):
        rik = re.search(r'dok_(\d{4})', p).group(1)
        for nm in con.execute(f"SELECT DISTINCT court_code, court_name FROM read_parquet('{out}/pary_{rik}.parquet')").fetchall():
            imena[nm[0]] = nm[1]
    ch = {'format': FORMAT, 'zibrano': E.kyiv_now().strftime('%Y-%m-%dT%H:%M'), 'erdr_indeks': VERSION,
          'kliuch_versiia': E.KLIUCH_VERSIIA,   # 1.3.0 (аудит № 10): k нових пар — ключ версії 2; читач рахує ключ з cause_num
          'edrsr': E.VERSION, 'rezhym': rezhym, 'sudy': {k: imena.get(k, '') for k in sudy.split(',')},
          'vyd': 'кримінальні (justice_kind 2)', 'roky': roky, 'kilkist': kilk, 'dzherela_metadanykh': dzherela,
          'zbirky_rokiv': zbirky or {}, **pokhodzhennia()}
    ch['files'] = {os.path.basename(p): {'bytes': os.path.getsize(p), 'sha256': sha256(p)}
                   for p in sorted(glob.glob(os.path.join(out, '*.parquet')))}
    json.dump(ch, open(os.path.join(out, 'erdr.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return ch


# ---------------------------------------------------------------- zbir / dorakhunok
def cmd_zbir(a):
    duckdb = E.need('duckdb')
    roky = E.parse_years(a.roky)
    out = os.path.abspath(a.out)
    stary = zavantazh_bazu(a.baza, a.repo, out)
    tmp = tempfile.mkdtemp(prefix='erdr_ix_')
    try:
        rows, dzh = vybirka(roky, a.sudy, tmp)
        if a.limit:
            rows = rows[:a.limit]
        log(f'Метадані: {len(rows)} документів (вилучених {sum(r["status"] == "0" for r in rows)}) за {roky[0]}–{roky[-1]}')
        res = Zbir(a.threads).obrobyty(rows)
        con = duckdb.connect()
        zbirky = dict((stary or {}).get('zbirky_rokiv', {}))
        for rik in roky:
            rr = [r for r in rows if rik_doc(r) == rik]
            pary, opysky, dok = ryadky(rr, res)
            for nazva, kol, data in (('pary', PARY_KOL, pary), ('opysky', OPYSKY_KOL, opysky), ('dok', DOK_KOL, dok)):
                f = os.path.join(tmp, f'{nazva}.tsv')
                zapys_tsv(f, kol, data)
                zapys_roku(con, out, nazva, rik, kol, f)
            zbirky[str(rik)] = E.kyiv_now().strftime('%Y-%m-%dT%H:%M')
            log(f'  {rik}: документів {len(dok)}, пар {len(pary)}, описок {len(opysky)}')
        ch = opys(out, a.sudy, {**(stary or {}).get('dzherela_metadanykh', {}), **dzh}, f'zbir {a.roky}', zbirky)
        ch['vidbytky_vid'] = (stary or {}).get('vidbytky_vid') or (None if stary else E.kyiv_now().strftime('%Y-%m-%d'))
        ch['zvirka_vmistu'] = dict((stary or {}).get('zvirka_vmistu') or {}, chastka=ZVIRKA_CHASTKA)
        ch['zvirka_vmistu'].update(hrupy_zvirky(con, out, E.kyiv_now().date()))
        ch['oznaky_vid'] = (stary or {}).get('oznaky_vid') or E.kyiv_now().strftime('%Y-%m-%d')   # 1.6.0 (№ 222)
        json.dump(ch, open(os.path.join(out, 'erdr.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log(f'Готово: {out} — роки {ch["roky"]}, файлів {len(ch["files"])}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def data_abo_none(s):
    try:
        return datetime.date.fromisoformat(str(s or '')[:10])
    except ValueError:
        return None


def tyzhden_do_zvirky(den, ostannia, prymusovo=False):
    """1.10.0 (№ 37): номер тижня, чию групу звірити сьогодні, або None. Межа — остання неділя (POVTOR_404_DEN), що
    вже настала: звірки після неї ще не було — звіряти зараз (пропущений чи невдалий недільний запуск надолужується
    наступним дорахунком); уже була — ні (другий запуск у ту саму неділю). ostannia немає (перший раз) — лише в неділю."""
    if prymusovo:
        return tyzhden_zvirky(den)
    nedilia = den - datetime.timedelta(days=(den.weekday() - POVTOR_404_DEN) % 7)
    ost = data_abo_none(ostannia)
    if (ost is None and nedilia != den) or (ost is not None and ost >= nedilia):
        return None
    return tyzhden_zvirky(nedilia)


def cherha_zvirky(ids, vidomi, tyzhden, den, prymusovo=False, mezha=None):
    """1.10.0 (№ 37): документи для звірки вмісту → (множина doc_id, скільки відкладено через межу). Група тижня — ті,
    що не звірялися ZVIRKA_NE_CHASTISHE днів (prymusovo — усі); прострочені з будь-якої групи — не звірені понад
    ZVIRKA_CHASTKA тижнів чи без дати. Найдавніші — першими."""
    mezha = ZVIRKA_MEZHA if mezha is None else mezha
    cherha = []
    for i in ids:
        v = vidomi.get(i)
        if not v or v['tekst'] != 1:
            continue
        d = data_abo_none(v.get('pereviryv'))
        vik = (den - d).days if d else 10 ** 6
        svoia = int(i) % ZVIRKA_CHASTKA == tyzhden % ZVIRKA_CHASTKA
        if (svoia and (prymusovo or vik >= ZVIRKA_NE_CHASTISHE)) or vik > ZVIRKA_CHASTKA * 7:
            cherha.append((-vik, not svoia, int(i), i))
    cherha.sort()
    return {x[3] for x in cherha[:mezha]}, max(0, len(cherha) - mezha)


def hrupy_zvirky(con, out, den):
    """1.10.0 (№ 37): журнал груп звірки за даними документів, а не запусків: {'hrupy': {група: {dokumentiv,
    naidavnisha, bez_daty}}, 'naidavnisha', 'prostrocheno'}."""
    hrupy, prostr = {}, 0
    for p in sorted(glob.glob(os.path.join(out, 'dok_*.parquet'))):
        sel = stari_kolonky(con, p, ['doc_id', 'tekst', 'vmist_pereviryv'])
        for h, n, naid, bez, pr in con.execute(
                f"SELECT CAST(doc_id AS BIGINT) % {ZVIRKA_CHASTKA}, count(*), CAST(min(vmist_pereviryv) AS VARCHAR), "
                f"count(*) FILTER (WHERE vmist_pereviryv IS NULL), count(*) FILTER (WHERE vmist_pereviryv IS NULL OR "
                f"CAST(vmist_pereviryv AS DATE) < DATE '{den - datetime.timedelta(days=ZVIRKA_CHASTKA * 7)}') "
                f"FROM (SELECT {sel} FROM read_parquet('{p}')) WHERE tekst = 1 GROUP BY 1").fetchall():
            g = hrupy.setdefault(int(h), {'dokumentiv': 0, 'naidavnisha': None, 'bez_daty': 0})
            g['dokumentiv'] += n
            g['bez_daty'] += bez
            g['naidavnisha'] = min(x for x in (g['naidavnisha'], naid) if x) if (naid or g['naidavnisha']) else None
            prostr += pr
    return {'hrupy': {str(h): hrupy[h] for h in sorted(hrupy)}, 'prostrocheno': prostr,
            'naidavnisha': min((g['naidavnisha'] for g in hrupy.values() if g['naidavnisha']), default=None)}


def nepidtverdzheni(con, out):
    """1.11.0 (№ 329): документи, у парах яких є зв'язок без контексту ЄРДР, → (множина doc_id, кількість таких зв'язків).
    Пари без типу (NULL, релізи до 1.6.0) не рахуються: їх заповнює щотижнева звірка."""
    ids, zviazkiv = set(), 0
    for p in sorted(glob.glob(os.path.join(out, 'pary_*.parquet'))):
        sel = stari_kolonky(con, p, ['doc_id', 'zviazok'])
        for doc_id, n in con.execute(f"SELECT doc_id, count(*) FROM (SELECT {sel} FROM read_parquet('{p}')) "
                                     f"WHERE zviazok = 'kandydat' GROUP BY doc_id").fetchall():
            ids.add(str(doc_id))
            zviazkiv += n
    return ids, zviazkiv


def potribni_zminy(rows, vidomi, povtor_404, do_zvirky=frozenset(), dostrokovo=frozenset()):
    """Документи для дорахунку → (zminy, tilky_vidbytok {doc_id: відбиток}, prychyny Counter).
    vidomi: doc_id → {'status', 'tekst', 'rik', 'vidbytok', 'k', 'data', 'sha'} (з dok_РРРР).
    zminy: нові; зі зміненим відбитком метаданих (номер справи, дата, адреса тексту, статус — 1.3.0, № 9) чи статусом;
    не завантажені минулого разу (tekst 0); з 404 (tekst -2) — лише коли povtor_404; черга щотижневої звірки вмісту
    (do_zvirky — множина doc_id з cherha_zvirky; 1.10.0); дострокова звірка зв'язків «не підтверджено» (dostrokovo —
    множина doc_id з nepidtverdzheni; 1.11.0; документ обох черг лічиться у щотижневій). Для документів без відбитка (реліз до 1.3.0): ключ справи чи дата відрізняються —
    у zminy, інакше відбиток лише записується (tilky_vidbytok), без завантаження."""
    zminy, tilky, pr = [], {}, collections.Counter()
    for r in rows:
        v = vidomi.get(r['doc_id'])
        vb = vidbytok(r)
        if v is None:
            pr['новий'] += 1
        elif v['status'] != r['status']:
            pr['змінено статус'] += 1
        elif v['vidbytok'] and v['vidbytok'] != vb:
            pr['змінено метадані (номер справи, дата, адреса тексту)'] += 1
        elif not v['vidbytok'] and (v['k'] not in (E.case_key(r['cause_num']), E.case_key_v1(r['cause_num']))
                                    or (v['data'] or '') != r['adjudication_date'][:10] or v['rik'] != rik_doc(r)):
            pr['змінено метадані (номер справи, дата) — реліз без відбитків'] += 1
        elif v['tekst'] == 0:
            pr['повтор невдалого завантаження'] += 1
        elif v['tekst'] in (-2, -4) and povtor_404:     # 1.7.0: непридатний текст — повтор раз на тиждень, як 404
            pr['повтор 404' if v['tekst'] == -2 else 'повтор непридатного тексту'] += 1
        elif r['doc_id'] in do_zvirky:
            pr['щотижнева звірка вмісту'] += 1
        elif r['doc_id'] in dostrokovo:
            pr[PRYCHYNA_NEPIDTV] += 1
        else:
            if not v['vidbytok']:
                tilky[r['doc_id']] = vb
            continue
        zminy.append(r)
    return zminy, tilky, pr


def tyzhden_zvirky(day):
    # Понеділок 21.12.2026 відповідає старій групі 52 % 13.
    if isinstance(day, datetime.datetime):
        day = day.date()
    return 52 + (day - datetime.date(2026, 12, 21)).days // 7


def cmd_dorakhunok(a):
    duckdb = E.need('duckdb')
    out = os.path.abspath(a.out)
    stary = zavantazh_bazu(a.baza, a.repo, out)
    if not stary:
        sys.exit('Немає чинного покажчика — спершу zbir (рік за роком)')
    y = E.this_year()
    roky = list(range(min(stary['roky']), y + 1))
    tmp = tempfile.mkdtemp(prefix='erdr_ix_')
    try:
        con = duckdb.connect()
        rows, dzh = vybirka(roky, a.sudy, tmp)
        vidomi, dvichi = {}, set()
        for p in glob.glob(os.path.join(out, 'dok_*.parquet')):
            rik_f = int(re.search(r'dok_(\d{4})', p).group(1))
            sel = stari_kolonky(con, p, ['doc_id', 'status', 'tekst', 'vidbytok', 'k', 'adjudication_date', 'tekst_sha',
                                         'vmist_pereviryv'])
            for doc_id, status, tekst, vb, k, data, sha, pvr in con.execute(f"SELECT {sel} FROM read_parquet('{p}')").fetchall():
                if str(doc_id) in vidomi:
                    dvichi.add(str(doc_id))
                vidomi[str(doc_id)] = {'status': str(status) if status is not None else '', 'tekst': tekst, 'rik': rik_f,
                                       'vidbytok': vb, 'k': k, 'data': str(data or '')[:10], 'sha': sha,
                                       'pereviryv': str(pvr or '')[:10],
                                       'roky': vidomi.get(str(doc_id), {}).get('roky', []) + [rik_f]}
        sjogodni = E.kyiv_now()
        den = sjogodni.date() if isinstance(sjogodni, datetime.datetime) else sjogodni
        # 1.10.0 (№ 37): звірка й повтор 404 — раз на тиждень, від неділі; пропущене — наступним дорахунком
        tyzhden = tyzhden_do_zvirky(den, (stary.get('zvirka_vmistu') or {}).get('ostannia'), a.zvirka_vmistu)
        povtor_404 = a.povtoryty_404 or (tyzhden is not None and not a.zvirka_vmistu) or (
            a.zvirka_vmistu and den.weekday() == POVTOR_404_DEN)
        do_zvirky, vidkladeno = (cherha_zvirky((r['doc_id'] for r in rows), vidomi, tyzhden, den, a.zvirka_vmistu)
                                 if tyzhden is not None else (set(), 0))
        dostrokova = getattr(a, 'pereglianuty_nepidtverdzheni', False)          # 1.11.0 (№ 329)
        dostrokovo, zviazkiv_do = nepidtverdzheni(con, out) if dostrokova else (set(), 0)
        zminy, tilky_vb, prychyny = potribni_zminy(rows, vidomi, povtor_404, do_zvirky, dostrokovo)
        log(f'Документи без файла на сервері (404): {sum(1 for v in vidomi.values() if v["tekst"] == -2)} — '
            + ('повторюються сьогодні' if povtor_404 else 'сьогодні не повторюються (щонеділі або --povtoryty-404)'))
        if tyzhden is not None:
            log(f'Звірка вмісту (тиждень {tyzhden}): частина {tyzhden % ZVIRKA_CHASTKA} з {ZVIRKA_CHASTKA} — '
                f'{prychyny.get("щотижнева звірка вмісту", 0)} документів (разом із не звіреними понад {ZVIRKA_CHASTKA} тижнів)'
                + (f'; відкладено через межу {ZVIRKA_MEZHA}: {vidkladeno}' if vidkladeno else ''))
        if dostrokova:
            log(f'Дострокова звірка: зв\'язків «не підтверджено» — {zviazkiv_do} у {len(dostrokovo)} документах; '
                f'до черги додано {prychyny.get(PRYCHYNA_NEPIDTV, 0)} (решта — у черзі з іншої причини чи поза метаданими)')
        # документ у кількох роках покажчика (до 1.3.0 перенесення між роками лишало старий рядок) — наново, в один рік
        z_id = {r['doc_id'] for r in zminy}
        for r in rows:
            if r['doc_id'] in dvichi and r['doc_id'] not in z_id:
                zminy.append(r)
                prychyny['документ у кількох роках покажчика'] += 1
        if a.limit:
            zminy = zminy[:a.limit]
        res = Zbir(a.threads).obrobyty(zminy)
        # 1.10.0: текст не завантажився під час самої звірки (метадані ті самі) — попередні пари, хеш і дата лишаються
        attempted = do_zvirky & {r['doc_id'] for r in zminy}
        successful = {i for i in attempted if res.get(i, (0,))[0] == 1}
        # 1.11.0: так само й дострокова звірка; лічильники щотижневої (attempted, successful) її не враховують
        zvireni = do_zvirky | dostrokovo
        lyshyty = {r['doc_id'] for r in zminy if r['doc_id'] in zvireni and res.get(r['doc_id'], (0,))[0] == 0
                   and r['doc_id'] not in dvichi and vidomi[r['doc_id']]['status'] == r['status']
                   and vidomi[r['doc_id']]['vidbytok'] == vidbytok(r)}
        if lyshyty:
            log(f'Звірка вмісту: {len(lyshyty)} документів не завантажилися — лишаються попередні дані, повтор наступної звірки')
            zminy = [r for r in zminy if r['doc_id'] not in lyshyty]
        # 1.12.1 (№ 347): повтор із тим самим результатом (0 — не завантажився, -2 — 404) за тих самих метаданих — не зміна
        bez_zmin = {r['doc_id'] for r in zminy if r['doc_id'] in vidomi and r['doc_id'] not in dvichi
                    and vidomi[r['doc_id']]['tekst'] in (0, -2) and vidomi[r['doc_id']]['tekst'] == res.get(r['doc_id'], (None,))[0]
                    and vidomi[r['doc_id']]['status'] == r['status'] and vidomi[r['doc_id']]['vidbytok'] == vidbytok(r)}
        if bez_zmin:
            log(f'Повтор без змін: {len(bez_zmin)} документів знову не завантажилися чи не мають файла на сервері — не рахуються')
            zminy = [r for r in zminy if r['doc_id'] not in bez_zmin]
        # 1.3.0 (№ 9): рядки змінених документів прибираються з УСІХ років, де вони були (перенесення між роками)
        z_id = {r['doc_id'] for r in zminy}
        stari_roky = {}
        for i in z_id:
            for rk in vidomi.get(i, {}).get('roky', []):
                stari_roky.setdefault(rk, set()).add(i)
        if dvichi:
            log(f'УВАГА: {len(dvichi)} документів були в кількох роках покажчика — переобробляються й лишаються в одному')
        nomeriv_rokiv = sorted({rik_doc(r) for r in zminy} | set(stari_roky))
        log(f'Дорахунок: метаданих {len(rows)}, відомих {len(vidomi)}, нових чи змінених {len(zminy)} '
            f'(роки {nomeriv_rokiv}); причини: ' + ('; '.join(f'{k} — {v}' for k, v in prychyny.most_common()) or 'немає')
            + (f'; відбиток лише записано (реліз без відбитків, без завантаження): {len(tilky_vb)}' if tilky_vb else ''))
        zmineno_vmist = sum(1 for r in zminy if (vidomi.get(r['doc_id']) or {}).get('sha')
                            and len(res.get(r['doc_id'], ())) > 3 and res[r['doc_id']][3] != vidomi[r['doc_id']]['sha'])
        zbirky = dict(stary.get('zbirky_rokiv', {}))
        for rik in nomeriv_rokiv:
            rr = [r for r in zminy if rik_doc(r) == rik]
            pary, opysky, dok = ryadky(rr, res)
            ids = sorted({r['doc_id'] for r in rr} | stari_roky.get(rik, set()))
            for nazva, kol, data in (('pary', PARY_KOL, pary), ('opysky', OPYSKY_KOL, opysky), ('dok', DOK_KOL, dok)):
                f = os.path.join(tmp, f'{nazva}.tsv')
                zapys_tsv(f, kol, data)
                stari = os.path.join(out, f'{nazva}_{rik}.parquet')
                zapys_roku(con, out, nazva, rik, kol, f, stari, ids)
            if str(rik) not in zbirky:
                zbirky[str(rik)] = E.kyiv_now().strftime('%Y-%m-%dT%H:%M')
            log(f'  {rik}: документів {len(dok)}, пар {len(pary)}, описок {len(opysky)}')
        tilky_vb = {i: v for i, v in tilky_vb.items() if i not in z_id}
        for rik in sorted({vidomi[i]['rik'] for i in tilky_vb}):
            doplnyty_vidbytky(con, out, rik, {i: v for i, v in tilky_vb.items() if vidomi[i]['rik'] == rik})
        rows_id = {r['doc_id'] for r in rows}
        ne_v_metadanykh = sorted(i for i in vidomi if i not in rows_id)
        if ne_v_metadanykh:
            log(f'УВАГА: {len(ne_v_metadanykh)} документів покажчика немає в поточних метаданих — не вилучено '
                f'(зникнення підтверджується лише повним зрізом), перелік — ne_v_metadanykh в erdr.json')
        ch = opys(out, a.sudy, {**stary.get('dzherela_metadanykh', {}), **dzh}, 'dorakhunok', zbirky)
        ch['zmin'] = len(zminy) + len(tilky_vb)
        ch['vidbytky_vid'] = stary.get('vidbytky_vid') or (E.kyiv_now().strftime('%Y-%m-%d') if tilky_vb or zminy else None)
        ch['zvirka_vmistu'] = dict(stary.get('zvirka_vmistu') or {}, chastka=ZVIRKA_CHASTKA)
        if tyzhden is not None:
            ch['zvirka_vmistu'].update(ostannia=E.kyiv_now().strftime('%Y-%m-%d'), tyzhden=sjogodni.isocalendar()[1],
                                       hrupa=tyzhden % ZVIRKA_CHASTKA, zaplanovano=len(do_zvirky) + vidkladeno,
                                       vidkladeno=vidkladeno + len(do_zvirky - attempted), ne_pidtverdzheno=len(attempted-successful),
                                       perevireno=len(successful), zmineno_vmist=zmineno_vmist)
        ch['zvirka_vmistu'].update(hrupy_zvirky(con, out, den))
        ch['prychyny_zmin'] = dict(prychyny)
        if dostrokova:
            ids_pislia, zviazkiv_pislia = nepidtverdzheni(con, out)
            log(f'Дострокова звірка: після неї зв\'язків «не підтверджено» — {zviazkiv_pislia} у {len(ids_pislia)} документах '
                f'(було {zviazkiv_do} у {len(dostrokovo)})')
        # 1.6.0 (№ 222): з якої дати нові й звірені документи отримують тип зв'язку й тип публікації
        ch['oznaky_vid'] = stary.get('oznaky_vid') or (E.kyiv_now().strftime('%Y-%m-%d') if zminy else None)
        ch['ne_v_metadanykh'] = {'kilkist': len(ne_v_metadanykh), 'doc_id': ne_v_metadanykh[:200]}
        json.dump(ch, open(os.path.join(out, 'erdr.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        with open(os.path.join(out, '.zmin'), 'w') as f:
            # 1.12.1 (№ 347): 0 — реліз не публікується; дата щотижневої звірки (ostannia) зберігається лише в релізі
            f.write(str(ch['zmin'] or int(tyzhden is not None)))
        log(f'Готово: {out} — змін {len(zminy)}')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- perevir / publikuj
def cmd_perevir(a):
    duckdb = E.need('duckdb')
    d = os.path.abspath(a.dir)
    ch = json.load(open(os.path.join(d, 'erdr.json'), encoding='utf-8'))
    con = duckdb.connect()
    pomylky = []
    for rik in ch['roky']:
        f = {n: os.path.join(d, f'{n}_{rik}.parquet') for n in ('pary', 'opysky', 'dok')}
        for n, p in f.items():
            if not os.path.exists(p):
                pomylky.append(f'немає {os.path.basename(p)}')
        if pomylky:
            continue
        povt = con.execute(f"SELECT count(*) - count(DISTINCT doc_id) FROM read_parquet('{f['dok']}')").fetchone()[0]
        povt_p = con.execute(f"SELECT count(*) - count(DISTINCT (erdr, doc_id)) FROM read_parquet('{f['pary']}')").fetchone()[0]
        syroty = con.execute(f"SELECT count(*) FROM read_parquet('{f['pary']}') p WHERE doc_id NOT IN "
                             f"(SELECT doc_id FROM read_parquet('{f['dok']}') WHERE tekst = 1)").fetchone()[0]
        inshyi = con.execute(f"SELECT count(*) FROM read_parquet('{f['dok']}') WHERE year(adjudication_date) <> {rik}").fetchone()[0]
        # 1.3.0 (№ 9): той самий doc_id в іншому році покажчика (перенесення між роками без прибирання)
        inshi_dok = [os.path.join(d, f'dok_{r}.parquet') for r in ch['roky'] if r != rik
                     and os.path.exists(os.path.join(d, f'dok_{r}.parquet'))]
        if inshi_dok:
            inshyi += con.execute(f"SELECT count(*) FROM read_parquet('{f['dok']}') WHERE doc_id IN (SELECT doc_id FROM "
                                  f"read_parquet([{', '.join(repr(x) for x in inshi_dok)}]))").fetchone()[0]
        for nazva, v in (('повтори doc_id у dok', povt), ('повтори пар', povt_p),
                         ('пари без документа з текстом', syroty), ('документи іншого року (чи doc_id в іншому році)', inshyi)):
            if v:
                pomylky.append(f'{rik}: {nazva} — {v}')
        k = ch['kilkist'][str(rik)]
        log(f"  {rik}: документів {k['dokumentiv']}, з текстом {k['z_tekstom']}, з номером {k['z_nomerom']}, "
            f"не завантажено {k['ne_zavantazheno']}, файлу немає (404) {k.get('nemaie_failu', 0)}, вилучено {k['vylucheno']}, "
            f"пар {k['par']}, номерів {k['nomeriv']}")
    if a.sha:
        for n, info in ch['files'].items():
            if sha256(os.path.join(d, n)) != info['sha256']:
                pomylky.append(f'sha256 не збігся: {n}')
    if pomylky:
        for p in pomylky:
            log('  ПОМИЛКА: ' + p)
        sys.exit(2)
    log(f'Перевірено: {len(ch["roky"])} років, {len(ch["files"])} файлів — без помилок')


def token():
    return os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')


def api(method, url, tok, body=None, raw=None, ctype='application/json'):
    if not url.startswith('http'):
        url = 'https://api.github.com' + url
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method, headers={
        'Authorization': f'Bearer {tok}', 'Accept': 'application/vnd.github+json', 'User-Agent': UA,
        'X-GitHub-Api-Version': '2022-11-28', **({'Content-Type': ctype} if data is not None else {})})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            t = r.read()
            return json.loads(t) if t else None
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{method} {url}: HTTP {e.code} {e.read()[:300]!r}')


README_DOP = """
## Покажчик номерів ЄРДР (з 19.12.2026)

- `erdr_meta.json` (тут, у main) — опис чинного релізу покажчика: суди, роки, кількість, файли з sha256.
- Релізи `e-…` — пари «номер ЄРДР — судове рішення» з текстів ЄДРСР (номери в текстах не знеособлені) для
  кримінальних документів, ухвалених з 2018 р., чотирьох судів: Печерський районний суд м. Києва, Київський апеляційний
  суд, Вищий антикорупційний суд, Касаційний кримінальний суд ВС. Тексти не зберігаються; вилучені з доступу документи
  (status 0) тексту не мають і в покажчик не потрапляють.
- Збирає процес «Збірка покажчика ЄРДР» (`.github/workflows/erdr.yml`, збирач `erdr_indeks.py` з edrsr-tool): щоденне
  дорахування нових документів; повна перебудова років — вручну. Пошук — `edrsr.py erdr --nomer … / --case …`.
"""


def cmd_publikuj(a):
    d = os.path.abspath(a.dir)
    ch = json.load(open(os.path.join(d, 'erdr.json'), encoding='utf-8'))
    names = sorted(ch['files']) + ['erdr.json']
    tag = f"{PREF}-{ch['zibrano'].replace('-', '').replace('T', '-').replace(':', '')}"
    meta = {'format': FORMAT, 'repo': a.repo, 'tag': tag, 'zibrano': ch['zibrano'], 'perevireno': ch['zibrano'],
            'sudy': ch['sudy'],
            'vyd': ch['vyd'], 'roky': ch['roky'], 'kilkist': ch['kilkist'], 'lantsiuh': a.lantsiuh or '',
            # 1.3.0 (№ 9, 10): відбитки метаданих, звірка вмісту, ключ справи, документи поза метаданими
            **{k: ch[k] for k in ('vidbytky_vid', 'zvirka_vmistu', 'kliuch_versiia', 'prychyny_zmin',
                                  'testy_zbiracha', 'zapusk_zbirky', 'zbirach_git', 'zalezhnosti', 'skrypty_sha256') if k in ch},
            **({'ne_v_metadanykh': ch['ne_v_metadanykh']['kilkist']} if 'ne_v_metadanykh' in ch else {}),
            'files': {**ch['files'], 'erdr.json': {'bytes': os.path.getsize(os.path.join(d, 'erdr.json')),
                                                    'sha256': sha256(os.path.join(d, 'erdr.json'))}}}
    if a.lokalno:
        dst = os.path.join(os.path.abspath(a.lokalno), tag)
        os.makedirs(dst, exist_ok=True)
        for n in names:
            shutil.copy2(os.path.join(d, n), dst)
        json.dump(meta, open(os.path.join(os.path.abspath(a.lokalno), META), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log(f'«Опубліковано» локально: {dst}')
        return
    tok = token()
    if not tok:
        sys.exit('Немає GH_TOKEN / GITHUB_TOKEN')
    import base64
    rel = api('POST', f'/repos/{a.repo}/releases', tok, {
        'tag_name': tag, 'name': f"Покажчик ЄРДР: роки {ch['roky'][0]}–{ch['roky'][-1]}, збірка {ch['zibrano']}",
        'body': f"Автор: {E.AUTHOR}. Пари «номер ЄРДР — судове рішення» з текстів ЄДРСР (відкриті дані ДСА): "
                f"суди {', '.join(ch['sudy'])}, кримінальні, ухвалені з {ch['roky'][0]} р. Збирач erdr_indeks.py {VERSION}.",
        'make_latest': 'false'})
    up = rel['upload_url'].split('{')[0]
    for n in names:
        with open(os.path.join(d, n), 'rb') as f:
            api('POST', f'{up}?name={urllib.request.quote(n)}', tok, raw=f.read(),
                ctype='application/json' if n.endswith('.json') else 'application/octet-stream')
    kom = {'name': E.AUTHOR, 'email': 'viacheslavpleskach-cpu@users.noreply.github.com'}
    try:
        cur = api('GET', f'/repos/{a.repo}/contents/{META}', tok)
        sha = cur['sha']
    except RuntimeError as e:
        if 'HTTP 404' not in str(e):
            raise
        sha = None
    api('PUT', f'/repos/{a.repo}/contents/{META}', tok, {
        'message': f'{META}: {tag}', 'committer': kom, **({'sha': sha} if sha else {}),
        'content': base64.b64encode(json.dumps(meta, ensure_ascii=False, indent=1).encode()).decode()})
    try:                                                   # README: розділ про покажчик — один раз
        cur = api('GET', f'/repos/{a.repo}/contents/README.md', tok)
        tekst = base64.b64decode(cur['content']).decode()
        if '## Покажчик номерів ЄРДР' not in tekst:
            api('PUT', f'/repos/{a.repo}/contents/README.md', tok, {
                'message': 'README: покажчик ЄРДР', 'committer': kom, 'sha': cur['sha'],
                'content': base64.b64encode((tekst.rstrip() + '\n' + README_DOP).encode()).decode()})
    except RuntimeError as e:
        log(f'  README не оновлено: {e}')
    rels = [r for r in api('GET', f'/repos/{a.repo}/releases?per_page=100', tok) if r['tag_name'].startswith(PREF + '-')]
    rels.sort(key=lambda r: r['tag_name'], reverse=True)
    for r in rels[a.zalyshyty:]:
        api('DELETE', f"/repos/{a.repo}/releases/{r['id']}", tok)
        api('DELETE', f"/repos/{a.repo}/git/refs/tags/{r['tag_name']}", tok)
        log(f"  видалено старий реліз {r['tag_name']}")
    log(f'Опубліковано: {a.repo} реліз {tag}, {len(names)} файлів; {META} оновлено')


def cmd_vidmitka(a):
    """Дорахування без змін: оновити лише perevireno в erdr_meta.json (реліз і решта полів — без змін)."""
    import base64
    teper = E.kyiv_now().strftime('%Y-%m-%dT%H:%M')
    if a.lokalno:
        f = os.path.join(os.path.abspath(a.lokalno), META)
        meta = json.load(open(f, encoding='utf-8'))
        meta['perevireno'] = teper
        json.dump(meta, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log(f'perevireno = {teper} (локально: {f})')
        return
    tok = token()
    if not tok:
        sys.exit('Немає GH_TOKEN / GITHUB_TOKEN')
    cur = api('GET', f'/repos/{a.repo}/contents/{META}', tok)
    meta = json.loads(base64.b64decode(cur['content']).decode())
    meta['perevireno'] = teper
    api('PUT', f'/repos/{a.repo}/contents/{META}', tok, {
        'message': f'{META}: перевірено {teper} (змін немає)', 'sha': cur['sha'],
        'committer': {'name': E.AUTHOR, 'email': 'viacheslavpleskach-cpu@users.noreply.github.com'},
        'content': base64.b64encode(json.dumps(meta, ensure_ascii=False, indent=1).encode()).decode()})
    log(f'Змін немає — реліз {meta.get("tag")} лишається; {META}: perevireno = {teper}')


# ---------------------------------------------------------------- porivniaty (1.12.0, № 341)
def dzherelo_relizu(dzh, repo, tmp):
    """Тека з файлами релізу: наявна тека — як є (без запису в неї); тег e-… чи auto — завантажити в tmp зі звіркою sha256."""
    if os.path.isdir(dzh):
        if not os.path.exists(os.path.join(dzh, 'erdr.json')):
            sys.exit(f'У теці {dzh} немає erdr.json — це не реліз покажчика')
        return os.path.abspath(dzh)
    if dzh == 'auto':
        if not zavantazh_bazu('auto', repo, tmp):
            sys.exit('Чинного релізу немає')
        return tmp
    if not re.fullmatch(PREF + r'-\d{8}-\d{4}', dzh):
        sys.exit(f'Немає такої теки, і це не тег релізу ({PREF}-РРРРММДД-ГГХХ): {dzh}')
    os.makedirs(tmp, exist_ok=True)
    baza = f'https://github.com/{repo}/releases/download/{dzh}/'
    try:
        opys_ = E.http_get(baza + 'erdr.json', 60)
    except Exception as e:
        sys.exit(f'Реліз {dzh} не завантажено ({e}); на GitHub лежать лише два останні релізи')
    with open(os.path.join(tmp, 'erdr.json'), 'wb') as f:
        f.write(opys_)
    for n, info in json.loads(opys_)['files'].items():
        with open(os.path.join(tmp, n), 'wb') as f:
            f.write(E.http_get(baza + urllib.request.quote(n), 300))
        if sha256(os.path.join(tmp, n)) != info['sha256']:
            sys.exit(f'Файл {n} релізу {dzh} не збігся за sha256')
    log(f'Реліз {dzh}: {len(json.loads(opys_)["files"])} файлів')
    return tmp


POR_DOK = ('k', 'court_code', 'adjudication_date', 'status', 'tekst', 'nomeriv', 'tekst_sha', 'publikatsiia', 'prydatnist_motyvy')


def porivniannia(con, do, pislia):
    """Зміни між двома теками релізів → словник. Пара — (doc_id, номер); тип NULL — «nevidomo»."""
    for n, d in (('do', do), ('pi', pislia)):
        for t, kol in (('pary', ['erdr', 'doc_id', 'zviazok']), ('opysky', ['nomer', 'doc_id']), ('dok', ['doc_id', *POR_DOK])):
            fs = sorted(glob.glob(os.path.join(d, f'{t}_*.parquet')))
            if not fs:
                sys.exit(f'У {d} немає файлів {t}_РРРР.parquet')
            con.execute(f'CREATE OR REPLACE TEMP TABLE {t}_{n} AS ' + ' UNION ALL '.join(
                f"SELECT {stari_kolonky(con, f, kol)} FROM read_parquet('{f}')" for f in fs))
        con.execute(f"UPDATE pary_{n} SET zviazok = 'nevidomo' WHERE zviazok IS NULL")

    def q(sql):
        return con.execute(sql).fetchall()

    def dva(sql):
        return [q(sql.format(n))[0][0] for n in ('do', 'pi')]

    def riznytsia(t, kliuch):                              # → [зникло, додалося]
        return [q(f'SELECT count(*) FROM {t}_{a} ANTI JOIN {t}_{b} USING ({kliuch})')[0][0] for a, b in (('do', 'pi'), ('pi', 'do'))]
    r = {'dokumentiv': dva('SELECT count(*) FROM dok_{}'), 'dokumenty_znykly_dodalysia': riznytsia('dok', 'doc_id'),
         'par': dva('SELECT count(*) FROM pary_{}'), 'pary_znykly_dodalysia': riznytsia('pary', 'doc_id, erdr'),
         'nomeriv': dva('SELECT count(DISTINCT erdr) FROM pary_{}'),
         'opysok': dva('SELECT count(*) FROM opysky_{}'), 'opysky_znykly_dodalysia': riznytsia('opysky', 'doc_id, nomer')}
    typy = [dict(q(f'SELECT zviazok, count(*) FROM pary_{n} GROUP BY 1')) for n in ('do', 'pi')]
    r['typy'] = {t: [typy[0].get(t, 0), typy[1].get(t, 0)] for t in sorted({*typy[0], *typy[1]})}
    zm = 'FROM pary_do a JOIN pary_pi b USING (doc_id, erdr) WHERE a.zviazok <> b.zviazok'
    r['zminy_typu'] = [list(x) for x in q(f'SELECT a.zviazok, b.zviazok, count(*) {zm} GROUP BY 1, 2 ORDER BY 3 DESC, 1, 2')]
    r['dokumentiv_zi_zminoiu_typu'] = q(f'SELECT count(DISTINCT doc_id) {zm}')[0][0]
    prychyna = ("CASE WHEN b.doc_id IS NULL THEN 'документа немає в новому релізі' WHEN b.tekst <> 1 THEN "
                "'тексту більше немає (вилучено, 404, не завантажено)' WHEN a.tekst_sha IS NULL OR b.tekst_sha IS NULL THEN "
                "'невідомо (немає хешу тексту)' WHEN a.tekst_sha <> b.tekst_sha THEN 'текст змінився' "
                "ELSE 'текст той самий — інший розбір' END")
    znykli = ('FROM (SELECT doc_id, erdr FROM pary_do ANTI JOIN pary_pi USING (doc_id, erdr)) p JOIN dok_do a USING (doc_id) '
              'LEFT JOIN dok_pi b USING (doc_id)')
    r['chomu_znykly_pary'] = dict(q(f'SELECT {prychyna}, count(*) {znykli} GROUP BY 1 ORDER BY 2 DESC, 1'))
    r['znykli_pary_pryklady'] = [[str(i), e, pr] for i, e, pr in q(f'SELECT p.doc_id, p.erdr, {prychyna} {znykli} ORDER BY 1, 2 LIMIT 20')]
    r['zminy_poliv_dokumentiv'] = {k: n for k in POR_DOK if (n := q(
        f'SELECT count(*) FROM dok_do a JOIN dok_pi b USING (doc_id) WHERE a.{k} IS DISTINCT FROM b.{k}')[0][0])}
    return r


def cmd_porivniaty(a):
    duckdb = E.need('duckdb')
    tmp = tempfile.mkdtemp(prefix='erdr_por_')
    try:
        teky = [dzherelo_relizu(d, a.repo, os.path.join(tmp, n)) for n, d in (('do', a.do), ('pislia', a.pislia))]
        opysy = []
        for t in teky:
            with open(os.path.join(t, 'erdr.json'), encoding='utf-8') as f:
                opysy.append(json.load(f))
        r = porivniannia(duckdb.connect(), *teky)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    r = {'relizy': [{k: o.get(k) for k in ('zibrano', 'erdr_indeks', 'edrsr', 'zbirach_git', 'prychyny_zmin')} for o in opysy], **r}
    for nazva, o in zip(('До', 'Після'), r['relizy']):
        print(f"{nazva}: збірка {o['zibrano']}, erdr_indeks.py {o['erdr_indeks']}, edrsr.py {o['edrsr']}, коміт {(o['zbirach_git'] or '—')[:7]}")
    for nazva, k, zd in (('Документів', 'dokumentiv', 'dokumenty_znykly_dodalysia'), ('Пар', 'par', 'pary_znykly_dodalysia'),
                         ('Номерів', 'nomeriv', None), ('Описок', 'opysok', 'opysky_znykly_dodalysia')):
        print(f'{nazva}: {r[k][0]} → {r[k][1]}' + (f' (зникло {r[zd][0]}, додалося {r[zd][1]})' if zd else ''))
    print('Типи зв\'язку: ' + '; '.join(f'{t} {x} → {y}' for t, (x, y) in r['typy'].items()))
    print(f"Тип змінено в {r['dokumentiv_zi_zminoiu_typu']} документах: "
          + ('; '.join(f'{x} → {y} — {n}' for x, y, n in r['zminy_typu']) or 'немає'))
    print('Чому зникли пари: ' + ('; '.join(f'{k} — {n}' for k, n in r['chomu_znykly_pary'].items()) or 'не зникали'))
    for i, e, pr in r['znykli_pary_pryklady']:
        print(f'  doc_id {i}, № {e}: {pr}')
    print('Зміни полів документів: ' + ('; '.join(f'{k} — {n}' for k, n in r['zminy_poliv_dokumentiv'].items()) or 'немає'))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        log(f'Записано {a.json}')


def main():
    E.utf8_streams()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    z = sp.add_parser('zbir', help='повністю перебудувати роки')
    z.add_argument('--roky', required=True, help='роки ухвалення, напр. 2018-2020 або 2025')
    dr = sp.add_parser('dorakhunok', help='нові й змінені документи всіх років')
    for p in (z, dr):
        p.add_argument('--out', required=True)
        p.add_argument('--baza', default='auto', help='auto — чинний реліз з GitHub; тека; none — без бази')
        p.add_argument('--sudy', default=SUDY, help=f'коди судів через кому (типово {SUDY})')
        p.add_argument('--threads', type=int, default=16)
        p.add_argument('--repo', default='viacheslavpleskach-cpu/edrsr-indeks')
    for p in (z, dr):
        p.add_argument('--limit', type=int, help='лише перші N документів (перевірка)')
    dr.add_argument('--zvirka-vmistu', action='store_true', help='1.3.0: провести щотижневу звірку вмісту групи сьогодні, '
                    'навіть якщо її вже звірено (типово — раз на тиждень, від неділі)')
    dr.add_argument('--povtoryty-404', action='store_true', help='повторити й документи без файла на сервері (404), '
                    'не чекаючи неділі')
    dr.add_argument('--pereglianuty-nepidtverdzheni', action='store_true', help='1.11.0: разово звірити й документи, у парах '
                    'яких є зв\'язок «не підтверджено» (kandydat), не чекаючи щотижневої звірки; її розклад не змінюється')
    p = sp.add_parser('perevir')
    p.add_argument('--dir', required=True)
    p.add_argument('--sha', action='store_true')
    u = sp.add_parser('publikuj')
    u.add_argument('--dir', required=True)
    u.add_argument('--repo', default='viacheslavpleskach-cpu/edrsr-indeks')
    u.add_argument('--zalyshyty', type=int, default=2)
    u.add_argument('--lokalno')
    u.add_argument('--lantsiuh', default='', help='роки, які ще збиратимуться наступними запусками (напр. 2020-2021;2022-2023): '
                   'поки поле не порожнє, щоденний дорахунок процесу не запускається')
    v = sp.add_parser('vidmitka', help='дорахування без змін: лише perevireno в erdr_meta.json')
    v.add_argument('--repo', default='viacheslavpleskach-cpu/edrsr-indeks')
    v.add_argument('--lokalno', help='тека з erdr_meta.json (тести)')
    o = sp.add_parser('porivniaty', help='1.12.0: що змінилося між двома релізами покажчика (лише читання)')
    for n in ('do', 'pislia'):
        o.add_argument(f'--{n}', required=True, help='тека, тег релізу e-РРРРММДД-ГГХХ або auto — чинний реліз')
    o.add_argument('--json', help='також записати порівняння у файл JSON')
    o.add_argument('--repo', default='viacheslavpleskach-cpu/edrsr-indeks')
    a = ap.parse_args()
    {'zbir': cmd_zbir, 'dorakhunok': cmd_dorakhunok, 'perevir': cmd_perevir, 'publikuj': cmd_publikuj,
     'vidmitka': cmd_vidmitka, 'porivniaty': cmd_porivniaty}[a.cmd](a)


if __name__ == '__main__':
    main()

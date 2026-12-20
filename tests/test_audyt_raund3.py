"""Регресійні тести за незалежним аудитом ЄДРСР (раунд 1, 20.12.2026), третя черга: № 12 (повторне використання файлів).

Автор: В'ячеслав Плескач. Запуск: python3 -m unittest discover -s tests -v (потрібні duckdb, openpyxl, pypdf, striprtf).
Без мережі: тексти — file://-адреси у тимчасовій теці, LibreOffice підмінено (PDF з першим рядком джерела в назві).

Сценарії рецензії раунду 2 (розд. 4, № 12) і рішення власника 20.12.2026:
- старий TXT без маніфесту вважається застарілим і завантажується заново;
- готовий TXT використовується повторно лише за того самого відбитка документа (doc_url, status, дати) і хешу файла;
- після заміни TXT і RTF проміжний PDF перетворюється заново; застарілий RTF не стає джерелом PDF;
- нульовий all не залишає XLSX і PDF попереднього запуску;
- erdr не залишає .opysky.tsv (вибірка) і .imovirni.tsv (покажчик) попереднього запуску;
- grep не читає TXT, не підтверджені маніфестом (не з поточного запуску texts).
№ 10 (ключ справи версії 2):
- «123/1/24–к» (будь-яке тире) і «123/1/24-к» — один ключ, однаковий у Python і SQL (збирач і читач);
- «-к» і «-ц» під одним ключем як одну справу не об'єднано (попередження), «-к» і без суфікса — об'єднано;
- обрізання варіантів літер-двійників — попередження з кількістю неперевірених написань;
- частина індексу з ключем 1 — читаються шарди обох ключів; покажчик ЄРДР — справа з «–» за запитом з «-».
№ 9 (erdr_indeks.py, два зрізи з тим самим doc_id): зміна номера справи — старий зв'язок зникає, новий є один раз;
перенесення року — документ лише в новому році; зміна адреси тексту — пари з нового тексту; виправлення тексту за сталої
адреси — щотижнева звірка; реліз без відбитків — перший прохід без завантажень (крім зміненого ключа справи).
На erdr_indeks.py 1.2.1 тести не проходять, на 1.3.0 — проходять.
№ 18 (рецензія раунду 2, розд. 3): старий опис — «N не завантажено, з них 404 — невідомо»; новий — 404 і незавантажені
окремо, без подвійного підрахунку; стара збірка, перевірена сьогодні без змін, — вік збірки й час перевірки окремо;
контроль — без підтвердження перевірки; документ без адреси тексту (не вилучений) — не «вилучено» (tekst = -3,
bez_adresy). На edrsr.py 4.2.1 / erdr_indeks.py 1.2.1 не проходять, на 4.5.1 / 1.4.0 — проходять.
На edrsr.py 4.4.0 тести не проходять, на 4.5.0 — проходять.
"""
import csv, json, os, pathlib, shutil, sys, tempfile, types, unittest
os.environ.setdefault('EDRSR_TESTY_FILE', '1')   # edrsr.py 4.6.2 (аудит № 30): file:// — лише в офлайн-тестах
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import test_edrsr as T                      # noqa: E402
import test_erdr_indeks as TE               # noqa: E402

E = T.E
KOL = ['doc_id', 'cause_num', 'adjudication_date', 'receipt_date', 'judge', 'court_name', 'judgment_form', 'doc_url',
       'web_url', 'status', 'date_publ']


def rtf(tekst):
    return ('{\\rtf1\\ansi\\ansicpg1251 ' + tekst + ' ' + 'текст ухвали ' * 40 + '}').encode('cp1251')


class Robocha(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='audyt3_')
        self.src = os.path.join(self.d, 'dzherelo')
        os.makedirs(self.src)
        self.tx = os.path.join(self.d, 'tx')
        self.cwd = os.getcwd()
        os.chdir(self.d)
        E.UVAGA.clear()
        E.MEZHI.clear()

    def tearDown(self):
        os.chdir(self.cwd)
        shutil.rmtree(self.d, ignore_errors=True)

    def dzherelo(self, imia, tekst):
        p = os.path.join(self.src, imia)
        with open(p, 'wb') as f:
            f.write(rtf(tekst))
        return pathlib.Path(p).as_uri()                    # file:///… і на Windows (D:\… → file:///D:/…)

    def vybirka(self, path, rows):
        with open(path, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, KOL, delimiter='\t', lineterminator='\n')
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, '') for k in KOL})

    def ryadok(self, doc_id, url, publ='2026-12-10'):
        return {'doc_id': doc_id, 'cause_num': '757/1/26-к', 'adjudication_date': '2026-12-01', 'receipt_date': '2026-12-02',
                'judge': 'Суддя', 'court_name': 'Суд', 'judgment_form': 'Ухвала', 'doc_url': url,
                'web_url': f'https://reyestr.court.gov.ua/Review/{doc_id}', 'status': '1', 'date_publ': publ}

    def texts(self, inp, keep_rtf=False):
        E.cmd_texts(types.SimpleNamespace(inp=inp, dir=self.tx, keep_rtf=keep_rtf, threads=2))

    def txt(self, doc_id):
        with open(os.path.join(self.tx, doc_id + '.txt'), encoding='utf-8') as f:
            return f.read()

    def zaraiestruvaty(self, rows, teksty):
        """Тексти для erdr/grep: на 4.5.0 — через збереження з маніфестом, на старому коді — просто файли."""
        os.makedirs(self.tx, exist_ok=True)
        if hasattr(E, 'zberehty_teksty'):
            E.zberehty_teksty(self.tx, [(r, teksty[r['doc_id']]) for r in rows])
        else:
            for r in rows:
                with open(os.path.join(self.tx, r['doc_id'] + '.txt'), 'w', encoding='utf-8') as f:
                    f.write(teksty[r['doc_id']])


class Teksty12(Robocha):
    def test_staryi_txt_bez_manifestu_zastarilyi(self):
        os.makedirs(self.tx)
        with open(os.path.join(self.tx, '1.txt'), 'w', encoding='utf-8') as f:
            f.write('СТАРА РЕДАКЦІЯ ' * 50)
        self.vybirka('v.tsv', [self.ryadok('1', self.dzherelo('1.rtf', 'НОВА РЕДАКЦІЯ'))])
        self.texts('v.tsv')
        self.assertIn('НОВА РЕДАКЦІЯ', self.txt('1'))

    def test_povtor_lyshe_za_tykh_samykh_vidbytkiv(self):
        url = self.dzherelo('1.rtf', 'ПЕРША')
        self.vybirka('v.tsv', [self.ryadok('1', url)])
        self.texts('v.tsv')
        self.assertIn('ПЕРША', self.txt('1'))
        # той самий документ і файл — повторно, без завантаження
        with mock.patch.object(E.urllib.request, 'urlopen', side_effect=AssertionError('завантаження не очікувалось')):
            self.texts('v.tsv')
        # змінено файл у теці вручну — хеш не збігається, текст завантажується заново
        with open(os.path.join(self.tx, '1.txt'), 'w', encoding='utf-8') as f:
            f.write('ПІДМІНА ' * 50)
        self.texts('v.tsv')
        self.assertIn('ПЕРША', self.txt('1'))
        # нова версія документа (інша адреса тексту, повторне оприлюднення) — завантажується заново
        self.vybirka('v.tsv', [self.ryadok('1', self.dzherelo('1b.rtf', 'ДРУГА'), publ='2026-12-15')])
        self.texts('v.tsv')
        self.assertIn('ДРУГА', self.txt('1'))

    def test_zbii_ne_lyshaie_staroho_tekstu(self):
        self.vybirka('v.tsv', [self.ryadok('1', self.dzherelo('1.rtf', 'ПЕРША'))])
        self.texts('v.tsv')
        self.vybirka('v.tsv', [self.ryadok('1', 'file:///nemaie/1.rtf', publ='2026-12-15')])
        with mock.patch.object(E.time, 'sleep'):
            self.texts('v.tsv')
        self.assertFalse(os.path.exists(os.path.join(self.tx, '1.txt')))   # стара редакція не видається за нову

    def test_grep_ne_chytaie_nepidtverdzhenykh(self):
        os.makedirs(self.tx)
        with open(os.path.join(self.tx, '1.txt'), 'w', encoding='utf-8') as f:
            f.write('ухвала ' * 100)
        self.vybirka('v.tsv', [self.ryadok('1', 'file:///x/1.rtf')])
        E.cmd_grep(types.SimpleNamespace(inp='v.tsv', dir=self.tx, pattern='ухвал', case_sensitive=False, invert=False,
                                         context=20, max_per_doc=1, out='h.tsv'))
        p = json.load(open('h.tsv.docs.tsv.pidsumok.json', encoding='utf-8'))
        self.assertEqual(p['zi_zbihom'], 0)
        self.assertEqual(p['bez_tekstu_id'], ['1'])


class Pdf12(Robocha):
    """report: проміжний _pdf/<id>.pdf повторно — лише за того самого хешу джерела."""

    def peretvoryty(self, cmd, **kw):
        from pypdf import PdfWriter
        out = cmd[cmd.index('--outdir') + 1]
        dzh = [c for c in cmd[cmd.index('--outdir') + 2:]]
        self.vyklyky.extend(os.path.basename(s) for s in dzh)
        for s in dzh:
            with open(s, 'rb') as f:
                pershyi = f.read().decode('cp1251', 'replace')[:60]
            w = PdfWriter()
            w.add_blank_page(100, 100)
            w.add_metadata({'/Title': pershyi})
            with open(os.path.join(out, os.path.splitext(os.path.basename(s))[0] + '.pdf'), 'wb') as f:
                w.write(f)
        return types.SimpleNamespace(returncode=0)

    def report(self, inp):
        self.vyklyky = []
        spravzhnii = shutil.which                               # підміна лише для LibreOffice: pypdf теж питає which
        which = lambda imia, *a, **k: '/usr/bin/soffice' if imia in ('soffice', 'libreoffice') else spravzhnii(imia, *a, **k)
        with mock.patch.object(E.shutil, 'which', side_effect=which), \
                mock.patch.object(E.subprocess, 'run', side_effect=self.peretvoryty):
            E.cmd_report(types.SimpleNamespace(inp=inp, dir=self.tx, xlsx=None, pdf='r.pdf', force=False))

    def nazva_pdf(self, doc_id):
        from pypdf import PdfReader
        return PdfReader(os.path.join(self.tx, '_pdf', doc_id + '.pdf')).metadata.title

    def test_pdf_pislia_zaminy_txt_i_rtf(self):
        self.vybirka('v.tsv', [self.ryadok('1', self.dzherelo('1.rtf', 'ПЕРША'))])
        self.texts('v.tsv', keep_rtf=True)
        self.report('v.tsv')
        self.assertIn('ПЕРША', self.nazva_pdf('1'))
        self.report('v.tsv')                                   # ті самі хеші — без перетворення
        self.assertEqual(self.vyklyky, [])
        self.vybirka('v.tsv', [self.ryadok('1', self.dzherelo('1b.rtf', 'ДРУГА'), publ='2026-12-15')])
        self.texts('v.tsv', keep_rtf=True)
        self.report('v.tsv')
        self.assertIn('ДРУГА', self.nazva_pdf('1'))

    def test_zastarilyi_rtf_ne_dzherelo_pdf(self):
        self.vybirka('v.tsv', [self.ryadok('1', self.dzherelo('1.rtf', 'ПЕРША'))])
        self.texts('v.tsv', keep_rtf=True)
        self.vybirka('v.tsv', [self.ryadok('1', self.dzherelo('1b.rtf', 'ДРУГА'), publ='2026-12-15')])
        self.texts('v.tsv', keep_rtf=False)                    # новий текст без RTF; старий 1.rtf лишився б у теці
        self.report('v.tsv')
        self.assertNotIn('ПЕРША', self.nazva_pdf('1'))


class All12(Robocha):
    def test_nulovyi_all_bez_starykh_failiv(self):
        for f in ('s.xlsx', 's.pdf', 's.tsv'):
            with open(f, 'w') as fh:
                fh.write('старий результат')

        def meta(a):
            self.vybirka(a.out, [])
        with mock.patch.object(E, 'cmd_meta', side_effect=meta):
            E.cmd_all(types.SimpleNamespace(name='s', no_pdf=False, threads=2, force=False))
        self.assertFalse(os.path.exists('s.xlsx'))
        self.assertFalse(os.path.exists('s.pdf'))


class Erdr12(Robocha):
    def test_opysky_poperednoho_zapusku(self):
        r1 = self.ryadok('1', 'file:///x/1.rtf')
        self.vybirka('v.tsv', [r1])
        self.zaraiestruvaty([r1], {'1': f'у кримінальному провадженні № {TE.N1}; провадження № 423023000000000249'})
        a = types.SimpleNamespace(inp='v.tsv', dir=self.tx, nomer=None, out='e.tsv', maks_sprav=None, case=None)
        E.cmd_erdr(a)
        self.assertTrue(os.path.exists('e.opysky.tsv'))
        r1 = self.ryadok('1', 'file:///x/1b.rtf', publ='2026-12-15')
        self.vybirka('v.tsv', [r1])
        self.zaraiestruvaty([r1], {'1': f'у кримінальному провадженні № {TE.N1}'})
        E.cmd_erdr(a)
        self.assertFalse(os.path.exists('e.opysky.tsv'))

    def test_imovirni_poperednoho_zapusku(self):
        ix = TE.IndeksTests('test_imovirni')
        ix.setUp()
        try:
            rows = [TE.doc(1, '991/1/24', '2024-03-01'), TE.doc(2, '991/2/24', '2024-04-01')]
            ix.zapys(rows, ix.res(['1', '2']))
            vyd = os.path.join(ix.d, 'vyd')
            TE.X.cmd_publikuj(types.SimpleNamespace(dir=ix.ix, repo='test/test', zalyshyty=2, lokalno=vyd, lantsiuh=''))
            env = {**os.environ, 'EDRSR_ERDR': vyd, 'HOME': ix.d, 'USERPROFILE': ix.d, 'EDRSR_CACHE': os.path.join(ix.d, 'kesh')}
            import subprocess
            for nomer, ie in ((TE.N2, True), (TE.N1, False)):
                r = subprocess.run([sys.executable, '-I', TE.SCRIPT, 'erdr', '--nomer', nomer, '--out', 'q.tsv'], cwd=ix.d,
                                   env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=120)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(os.path.exists(os.path.join(ix.d, 'q.imovirni.tsv')), ie, nomer)
        finally:
            ix.tearDown()


class Kliuch10(unittest.TestCase):
    TYRE = '\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d'

    def setUp(self):
        E.UVAGA.clear()

    def test_tyre_odyn_kliuch_python_i_sql(self):
        import duckdb
        nomery = ['123/1/24-к'] + [f'123/1/24{t}к' for t in self.TYRE] + ['123/1/24 – к', '123/1/24\u00ad-к',
                                                                           '10/б-711', '2-98-09', '757/28368/24-К']
        for n in nomery[:-3]:
            self.assertEqual(E.case_key(n), '123/1/24', n)
        self.assertEqual(E.case_key('10/б-711'), '10/б-711')        # цифровий хвіст — частина номера
        con = duckdb.connect()
        for n in nomery:
            self.assertEqual(con.execute(f"SELECT {E.case_key_sql('?')}", [n]).fetchone()[0], E.case_key(n), n)

    def test_superechlyvi_sufiksy_ne_obiednuiutsia(self):
        rows = [{'cause_num': '123/1/24-к', 'doc_id': '1'}, {'cause_num': '123/1/24-ц', 'doc_id': '2'},
                {'cause_num': '757/2/25-к', 'doc_id': '3'}, {'cause_num': '757/2/25', 'doc_id': '4'}]
        gr = E.obiednaty_spravy(rows)
        self.assertEqual(sorted(len(v) for v in gr.values()), [1, 1, 2])
        self.assertTrue(any('різні суфікси' in u for u in E.UVAGA))
        rows2 = [{'cause_num': '757/3/25', 'doc_id': '5', 'justice_kind': '2'},
                 {'cause_num': '757/3/25', 'doc_id': '6', 'justice_kind': '1'}]
        self.assertEqual(len(E.obiednaty_spravy(rows2)), 2)

    def test_obrizannia_dviinykiv(self):
        ks = E.case_keys('990SCGC/AAAA/MMM/24')
        self.assertLessEqual(len(ks), 3)
        self.assertTrue(any('можливих' in u for u in E.UVAGA))

    def test_chastyna_kliucha_1_obydva_shardy(self):
        cs = ['123/1/24–к']
        exact = E.case_keys(cs[0])
        stara = {'chastyna': 'arkhiv', 'shardiv': 128}
        nova = dict(stara, kliuch_versiia=2)
        self.assertEqual(E.ix_kliuchi(nova, exact, cs, []), exact)
        st = E.ix_kliuchi(stara, exact, cs, [])
        self.assertIn('123/1/24–к', st)                               # ключ версії 1 — шард старої розкладки
        self.assertIn('123/1/24', st)

    def test_erdr_pokazhchyk_inshe_tyre(self):
        ix = TE.IndeksTests('test_imovirni')
        ix.setUp()
        try:
            rows = [TE.doc(1, '991/1/24\u2013к', '2024-03-01')]
            ix.zapys(rows, ix.res(['1']))
            vyd = os.path.join(ix.d, 'vyd')
            TE.X.cmd_publikuj(types.SimpleNamespace(dir=ix.ix, repo='test/test', zalyshyty=2, lokalno=vyd, lantsiuh=''))
            env = {**os.environ, 'EDRSR_ERDR': vyd, 'HOME': ix.d, 'USERPROFILE': ix.d, 'EDRSR_CACHE': os.path.join(ix.d, 'kesh')}
            import subprocess
            r = subprocess.run([sys.executable, '-I', TE.SCRIPT, 'erdr', '--case', '991/1/24-к', '--out', 'q.tsv'], cwd=ix.d,
                               env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(ix.d, 'q.tsv'), encoding='utf-8') as f:
                self.assertEqual([x['doc_id'] for x in csv.DictReader(f, delimiter='\t')], ['1'])
        finally:
            ix.tearDown()


class Erdr9(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='erdr9_')
        self.X = TE.X
        self.n = 0
        self.zavantazheno = []

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def zriz(self, rows, teksty, rezhym='dorakhunok', zvirka=False):
        """Один запуск збирача на «зрізі» метаданих rows; teksty: адреса → текст. → тека результату."""
        X = self.X
        self.n += 1
        out = os.path.join(self.d, f'ix{self.n}')

        def tekst(_, url):
            self.zavantazheno.append(url)
            # erdr_indeks.py 1.7.0 (аудит № 18): текст коротший за 300 знаків — «непридатний»; фікстури — повного обсягу
            return (teksty[url] + ' ' + 'Текст ухвали суду у кримінальному провадженні. ' * 8) if teksty[url] else teksty[url], ''
        a = types.SimpleNamespace(out=out, baza=os.path.join(self.d, f'ix{self.n - 1}') if self.n > 1 else 'none',
                                  repo='t/t', sudy='4910', threads=2, limit=None, roky='2024-2025',
                                  povtoryty_404=False, zvirka_vmistu=zvirka)
        import datetime as dt
        ponedilok = dt.datetime(2026, 12, 21, 12, 0)                           # не день повтору 404 і звірки
        with mock.patch.object(X, 'vybirka', lambda roky, sudy, tmp: (rows, {})), \
                mock.patch.object(X.Zbir, 'tekst', tekst), mock.patch.object(X.E, 'kyiv_now', lambda: ponedilok):
            (X.cmd_zbir if rezhym == 'zbir' else X.cmd_dorakhunok)(a)
        return out

    def pary(self, d):
        import duckdb
        return sorted(duckdb.connect().execute(f"SELECT erdr, doc_id::VARCHAR, cause_num, year(adjudication_date) "
                                               f"FROM read_parquet('{d}/pary_*.parquet')").fetchall())

    def dok(self, d):
        import duckdb
        return sorted(duckdb.connect().execute(f"SELECT doc_id::VARCHAR, year(adjudication_date) "
                                               f"FROM read_parquet('{d}/dok_*.parquet')").fetchall())

    def test_zmina_nomera_roku_adresy(self):
        u1, u2 = 'https://x/1.rtf', 'https://x/1b.rtf'
        T = {u1: f'провадження № {TE.N1}', u2: f'провадження № {TE.N2}'}
        r = dict(TE.doc(1, '991/1/24', '2024-03-01'), doc_url=u1)
        self.zriz([r], T, 'zbir')
        d = self.zriz([dict(r, cause_num='991/9/24')], T)                       # змінено номер справи
        self.assertEqual(self.pary(d), [(TE.N1, '1', '991/9/24', 2024)])
        d = self.zriz([dict(r, cause_num='991/9/24', adjudication_date='2025-01-10')], T)   # перенесення року
        self.assertEqual(self.pary(d), [(TE.N1, '1', '991/9/24', 2025)])
        self.assertEqual(self.dok(d), [('1', 2025)])
        d = self.zriz([dict(r, cause_num='991/9/24', adjudication_date='2025-01-10', doc_url=u2)], T)   # нова адреса
        self.assertEqual(self.pary(d), [(TE.N2, '1', '991/9/24', 2025)])
        self.X.cmd_perevir(types.SimpleNamespace(dir=d, sha=True))

    def test_vypravlennia_tekstu_za_staloi_adresy(self):
        tyzhden = 52                                                           # 21.12.2026 — тиждень ISO 52
        i = str(13 * 1000 + tyzhden % 13)
        u = f'https://x/{i}.rtf'
        r = dict(TE.doc(i, '991/1/24', '2024-03-01'), doc_url=u)
        self.zriz([r], {u: f'провадження № {TE.N1}'}, 'zbir')
        d = self.zriz([r], {u: f'провадження № {TE.N2}'})                      # звичайний день — без звірки
        self.assertEqual([p[0] for p in self.pary(d)], [TE.N1])
        d = self.zriz([r], {u: f'провадження № {TE.N2}'}, zvirka=True)         # день звірки — текст виправлено
        self.assertEqual([p[0] for p in self.pary(d)], [TE.N2])
        ch = json.load(open(os.path.join(d, 'erdr.json'), encoding='utf-8'))
        self.assertEqual(ch['zvirka_vmistu']['zmineno_vmist'], 1)

    def test_staryi_reliz_bez_vidbytkiv(self):
        import duckdb
        u1, u2 = 'https://x/1.rtf', 'https://x/2.rtf'
        T = {u1: f'провадження № {TE.N1}', u2: f'провадження № {TE.N2}'}
        r1 = dict(TE.doc(1, '991/1/24', '2024-03-01'), doc_url=u1)
        r2 = dict(TE.doc(2, '991/2/24', '2024-03-02'), doc_url=u2)
        d = self.zriz([r1, r2], T, 'zbir')
        con = duckdb.connect()                                                 # як реліз до 1.3.0: без нових колонок
        p = os.path.join(d, 'dok_2024.parquet')
        con.execute(f"COPY (SELECT doc_id, k, court_code, adjudication_date, date_publ, status, tekst, nomeriv "
                    f"FROM read_parquet('{p}')) TO '{p}.s' (FORMAT parquet)")
        os.replace(p + '.s', p)
        self.zavantazheno.clear()
        d = self.zriz([r1, dict(r2, cause_num='991/7/24')], T)
        self.assertEqual(self.zavantazheno, [u2])                               # лише документ зі зміненим номером
        self.assertEqual(self.pary(d), [(TE.N1, '1', '991/1/24', 2024), (TE.N2, '2', '991/7/24', 2024)])
        self.assertEqual(con.execute(f"SELECT count(*) FROM read_parquet('{d}/dok_2024.parquet') WHERE vidbytok IS NULL")
                         .fetchone()[0], 0)


class Erdr18(unittest.TestCase):
    def setUp(self):
        self.ix = TE.IndeksTests('test_imovirni')
        self.ix.setUp()
        rows = [TE.doc(1, '991/1/24', '2024-03-01'), TE.doc(2, '991/2/24', '2024-04-01'),
                dict(TE.doc(3, '991/3/24', '2024-05-01'), doc_url='')]          # не вилучено, але адреси тексту немає
        self.ch = self.ix.zapys(rows, self.ix.res(['1', '2']))
        self.vyd = os.path.join(self.ix.d, 'vyd')
        TE.X.cmd_publikuj(types.SimpleNamespace(dir=self.ix.ix, repo='test/test', zalyshyty=2, lokalno=self.vyd, lantsiuh=''))

    def tearDown(self):
        self.ix.tearDown()

    def meta(self, **zmina):
        p = os.path.join(self.vyd, TE.X.META)
        m = json.load(open(p, encoding='utf-8'))
        for k, v in zmina.items():
            if v is None:
                m.pop(k, None)
            else:
                m[k] = v
        json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False)

    def zapyt(self):
        import subprocess
        d = self.ix.d
        env = {**os.environ, 'EDRSR_ERDR': self.vyd, 'HOME': d, 'USERPROFILE': d, 'EDRSR_CACHE': os.path.join(d, 'kesh')}
        r = subprocess.run([sys.executable, '-I', TE.SCRIPT, 'erdr', '--nomer', TE.N1, '--out', 'q.tsv'], cwd=d, env=env,
                           capture_output=True, encoding='utf-8', errors='replace', timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        p = json.load(open(os.path.join(d, 'q.tsv.pidsumok.json'), encoding='utf-8'))
        return ' '.join(p['poperedzhennia']), p['mezhi_perevirky']['pokazhchyk_erdr']

    def test_bez_adresy_ne_vylucheno(self):
        k = self.ch['kilkist']['2024']
        self.assertEqual((k['vylucheno'], k['bez_adresy']), (0, 1))
        uv, m = self.zapyt()
        self.assertIn('немає адреси тексту', uv)
        self.assertEqual((m['vylucheno'], m['bez_adresy_tekstu']), (0, 1))

    def test_stara_skhema_404_nevidomo(self):
        self.meta(kilkist={'2024': {'dokumentiv': 9000, 'z_tekstom': 1941, 'ne_zavantazheno': 7059, 'vylucheno': 0,
                                    'z_nomerom': 2, 'par': 2, 'nomeriv': 2}})
        uv, m = self.zapyt()
        self.assertIn('7059', uv)
        self.assertIn('невідомо', uv)
        self.assertIsNone(m['nemaie_failu_404'])

    def test_nova_skhema_okremo_bez_podviinoho(self):
        self.meta(kilkist={'2024': {'dokumentiv': 9000, 'z_tekstom': 1941, 'ne_zavantazheno': 508, 'nemaie_failu': 6551,
                                    'vylucheno': 0, 'z_nomerom': 2, 'par': 2, 'nomeriv': 2}})
        uv, m = self.zapyt()
        self.assertIn('6551', uv)
        self.assertIn('508', uv)
        self.assertNotIn('7059', uv)
        self.assertEqual((m['nemaie_failu_404'], m['ne_zavantazheno']), (6551, 508))

    def test_stara_zbirka_perevirena_sjogodni(self):
        import datetime as dt
        davno = (dt.datetime.now() - dt.timedelta(days=5)).strftime('%Y-%m-%dT%H:%M')
        sjogodni = dt.datetime.now().strftime('%Y-%m-%dT%H:%M')
        self.meta(zibrano=davno, perevireno=sjogodni)
        uv, m = self.zapyt()
        self.assertIn('понад 3 доби', uv)                                     # вік — за збіркою, не за перевіркою
        self.assertIn('без змін востаннє перевірено', uv)
        self.assertEqual((m['zibrano'], m['perevireno']), (davno, sjogodni))
        self.meta(zibrano=davno, perevireno=None)                              # контроль: перевірки не підтверджено
        uv, m = self.zapyt()
        self.assertIn('підтвердження пізнішої перевірки без змін немає', uv)


if __name__ == '__main__':
    unittest.main()

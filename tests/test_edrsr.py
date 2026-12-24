"""Офлайн-тести edrsr.py (без мережі): ключ справи, роки за номером, межі doc_id, meta/doc з --local, Excel, замок року.

Автор: В'ячеслав Плескач. Запуск: python3 -m unittest discover -s tests -v (потрібні duckdb, openpyxl).
Архіви-фікстури генеруються в тимчасовій теці; кеш — окремий (EDRSR_CACHE), справжній ~/.cache/edrsr не зачіпається.
"""
import argparse, contextlib, csv, glob, importlib.util, io, json, os, shutil, subprocess, sys, tempfile, unittest, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'edrsr.py')
spec = importlib.util.spec_from_file_location('edrsr', SCRIPT)
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)

COLS = ['doc_id', 'court_code', 'judgment_code', 'justice_kind', 'category_code', 'cause_num', 'adjudication_date',
        'receipt_date', 'judge', 'doc_url', 'status', 'date_publ']
DOCS = {
    2024: [
        ['120000001', '2606', '5', '2', '100', '757/99999/24-к', '2024-07-05 00:00:00+03', '2024-07-10 00:00:00+03',
         'Головко Ю. Г.', 'https://od.reyestr.court.gov.ua/files/1.rtf', '1', '2024-07-11 00:00:00+03'],
        ['120000002', '2606', '5', '2', '100', '757/99999/24-к', '2024-07-12 00:00:00+03', '2024-08-29 00:00:00+03',
         'Гречана А. М.', 'https://od.reyestr.court.gov.ua/files/2.rtf', '0', '2024-08-30 00:00:00+03'],
        ['120000003', '2606', '5', '2', '100', '280/8549/24 ', '2024-07-12 00:00:00+03', '2024-07-13 00:00:00+03',
         'Вигадько С. В.', 'https://od.reyestr.court.gov.ua/files/3.rtf', '1', '2024-07-14 00:00:00+03'],
        ['120000004', '4824', '5', '2', '100', '757/99999/24', '2024-11-26 00:00:00+03', '2024-11-29 00:00:00+03',
         'Дрига Андрій Миколайович', 'https://od.reyestr.court.gov.ua/files/4.rtf', '1', '2024-11-30 00:00:00+03'],
    ],
    2025: [
        ['125000001', '2606', '5', '2', '100', '757/99999/24-к', '2025-05-29 00:00:00+03', '2026-02-06 00:00:00+03',
         'Гречана А. М.', 'https://od.reyestr.court.gov.ua/files/5.rtf', '1', '2026-02-07 00:00:00+03'],
        ['125000002', '2606', '5', '2', '100', '10/б-711', '2025-01-10 00:00:00+03', '2025-01-11 00:00:00+03',
         'Вигадько Сергій Володимирович', 'https://od.reyestr.court.gov.ua/files/6.rtf', '1', '2025-01-12 00:00:00+03'],
    ],
}
DICTS = {
    'courts.csv': [['court_code', 'name', 'instance_code', 'region_code'],
                   ['2606', 'Печерський районний суд міста Києва', '3', '26'], ['4824', 'Київський апеляційний суд', '2', '26']],
    'judgment_forms.csv': [['judgment_code', 'name'], ['5', 'Ухвала']],
    'justice_kinds.csv': [['justice_kind', 'name'], ['2', 'Кримінальне']],
    'cause_categories.csv': [['category_code', 'name'], ['100', 'Інше']],
    'regions.csv': [['region_code', 'name'], ['26', 'м. Київ']],
    'instances.csv': [['instance_code', 'name'], ['1', 'Касаційна'], ['2', 'Апеляційна'], ['3', 'Перша']],
}


def tsv(rows):
    b = io.StringIO()
    csv.writer(b, delimiter='\t', lineterminator='\n').writerows(rows)
    return b.getvalue()


def make_zip(path, year, cols=COLS, rows=None):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('documents.csv', tsv([cols] + (rows if rows is not None else DOCS[year])))
        for f, r in DICTS.items():
            z.writestr(f, tsv(r))


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='edrsr_test_')
        cls.local = os.path.join(cls.tmp, 'arkhivy')
        os.makedirs(cls.local)
        for y in range(2024, E.this_year() + 1):     # роки без документів — порожні архіви (тести не йдуть у мережу)
            make_zip(os.path.join(cls.local, f'edrsr_data_{y}.zip'), y, rows=DOCS.get(y, []))
        cls.cache = os.path.join(cls.tmp, 'cache')
        cls.work = os.path.join(cls.tmp, 'work')
        os.makedirs(cls.work)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_cli(self, *args, ok=True):
        env = dict(os.environ, EDRSR_CACHE=self.cache)
        r = subprocess.run([sys.executable, '-I', SCRIPT, *args, '--local', self.local], cwd=self.work, env=env,
                           capture_output=True, encoding='utf-8', errors='replace', timeout=300)
        if ok:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def read(self, name):
        with open(os.path.join(self.work, name), encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f, delimiter='\t'))


class KeyTests(unittest.TestCase):
    CASES = ['757/99999/24-к', '757/99999/24', ' 757 / 99999 / 24-К ', '280/8549/21 ', '280/8549/21 ',
             '﻿280/8549/21', '10/б-711', '10/б-743', '2-98-09', '640/22256/21-а', 'a\tb c', '757/99999/24-ц ']

    def test_python_sql_same(self):
        import duckdb
        con = duckdb.connect()
        con.execute('CREATE TABLE c(cause_num VARCHAR)')
        con.executemany('INSERT INTO c VALUES (?)', [[x] for x in self.CASES])
        got = dict(con.execute(f"SELECT cause_num, {E.case_key_sql('cause_num')} FROM c").fetchall())
        for x in self.CASES:
            self.assertEqual(got[x], E.case_key(x), repr(x))

    def test_values(self):
        self.assertEqual(E.case_key('757/99999/24-к'), '757/99999/24')
        self.assertEqual(E.case_key('280/8549/21 '), '280/8549/21')
        self.assertNotEqual(E.case_key('10/б-711'), E.case_key('10/б-743'))   # цифровий хвіст — частина номера

    def test_case_keys_dviinyky(self):
        # 4.1.3: «990SCGC/20/24» латиницею має знаходити запис реєстру «990SСGС/20/24» (обидві «С» кириличні)
        keys = E.case_keys('990SCGC/20/24')
        self.assertIn(E.case_key('990S\u0421G\u0421/20/24'), keys)
        self.assertEqual(len(keys), 4)
        self.assertEqual(E.case_keys('757/99999/24-к'), ['757/99999/24'])
        self.assertLessEqual(len(E.case_keys('АКМОЕСТАВХРКМ/1/22')), 3)    # понад 64 варіанти — лише три

    def test_years_from_case(self):
        y = E.this_year()
        self.assertEqual(E.years_from_case(['757/99999/24-к']), list(range(2024, y + 1)))
        self.assertEqual(E.years_from_case(['757/1/25', '640/2/21']), list(range(2021, y + 1)))
        self.assertEqual(E.years_from_case(['757/%/26-к'])[0], 2026)
        self.assertIsNone(E.years_from_case(['10/2456']))
        self.assertEqual(E.years_from_case(['2-1/99'])[0], 2006)          # 1999 → архіви лише з 2006


class ErdrTests(unittest.TestCase):
    def test_nomery(self):
        t = ('у кримінальному провадженні № 12024000000099994, внесеному до ЄРДР 01.02.2024, та № 42022 0000 0000 0012; '
             'телефон 380671234567890; провадження № 1202500000000565')
        self.assertEqual(E.erdr_nomery(t), ['12024000000099994', '42022000000000012'])
        self.assertEqual(E.OPYSKA_RE.findall(t)[-1], '1202500000000565')

    def test_cmd(self):
        d = tempfile.mkdtemp(prefix='erdr_')
        try:
            cols = ['doc_id', 'cause_num', 'adjudication_date', 'court_name', 'judge', 'judgment_form', 'web_url']
            rows = [['1', '757/1/25-к', '2025-01-01'], ['2', '757/2/25-к', '2025-01-02'], ['3', '757/3/25-к', '2025-01-03']]
            with open(os.path.join(d, 'v.tsv'), 'w', encoding='utf-8') as f:
                f.write(tsv([cols] + [r + ['Суд', 'Суддя', 'Ухвала', 'u'] for r in rows]))
            # 4.5.0 (аудит № 12): тексти — з маніфестом (як після texts)
            E.zberehty_teksty(os.path.join(d, 't'), [({'doc_id': i}, t) for i, t in (
                ('1', 'провадження № 12024000000099994'), ('2', 'ЄРДР № 12024000000099994'),
                ('3', 'кримінального провадження № 420120000000000016'))])
            r = subprocess.run([sys.executable, '-I', SCRIPT, 'erdr', '--in', 'v.tsv', '--dir', 't', '--out', 'e.tsv'],
                               cwd=d, capture_output=True, encoding='utf-8', errors='replace', timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(d, 'e.tsv'), encoding='utf-8') as f:
                e = list(csv.DictReader(f, delimiter='\t'))
            self.assertEqual({x['cause_num'] for x in e}, {'757/1/25-к', '757/2/25-к'})
            self.assertEqual(e[0]['sprav'], '2')
            self.assertTrue(os.path.exists(os.path.join(d, 'e.opysky.tsv')))
        finally:
            shutil.rmtree(d, ignore_errors=True)


class Erdr415Tests(unittest.TestCase):
    """4.1.5: ключ справи, масові номери, --maks-sprav, імовірні номери описок."""
    def test_odna_tsyfra(self):
        self.assertTrue(E.odna_tsyfra('1202500000002082', '12025000000002082'))      # пропущена цифра
        self.assertTrue(E.odna_tsyfra('423023000000000249', '42023000000000249'))    # зайва цифра
        self.assertFalse(E.odna_tsyfra('12025000000002083', '12025000000002082'))    # заміна — ні
        self.assertFalse(E.odna_tsyfra('1202500000002099', '12025000000002082'))
        self.assertEqual(E.imovirnyi_nomer('1202500000002082', ['12025000000002082'], set()),
                         ('12025000000002082', 'dokument'))
        self.assertEqual(E.imovirnyi_nomer('1202500000002082', [], {'12025000000002082'}),
                         ('12025000000002082', 'sprava'))
        self.assertEqual(E.imovirnyi_nomer('1202500000002082', ['12025000000002082', '12025000000020822'], set())[1],
                         'kilka')
        self.assertEqual(E.imovirnyi_nomer('1202500000002082', [], set()), ('', ''))

    def test_cmd(self):
        d = tempfile.mkdtemp(prefix='erdr415_')
        try:
            cols = ['doc_id', 'cause_num', 'adjudication_date', 'court_name', 'judge', 'judgment_form', 'web_url']
            masovyi = '12012110060000110'
            rows = [['1', '752/16875/24', '2025-03-19'], ['2', '752/16875/24-к', '2025-11-17'],
                    ['3', '757/3/25-к', '2025-01-03']]
            rows += [[str(10 + i), f'757/{100 + i}/25-к', '2025-02-01'] for i in range(E.MASOVYI + 1)]
            with open(os.path.join(d, 'v.tsv'), 'w', encoding='utf-8') as f:
                f.write(tsv([cols] + [r + ['Суд', 'Суддя', 'Ухвала', 'u'] for r in rows]))
            os.makedirs(os.path.join(d, 't'))
            teksty = {'1': 'провадження № 12024000000099999', '2': 'ЄРДР № 12024000000099999',
                      '3': 'провадження № 42023000000000249; у провадженні № 423023000000000249 (описка)'}
            teksty.update({str(10 + i): f'провадження № {masovyi}' for i in range(E.MASOVYI + 1)})
            E.zberehty_teksty(os.path.join(d, 't'), [({'doc_id': i}, t) for i, t in teksty.items()])   # 4.5.0: з маніфестом

            def zapusk(*dod):
                r = subprocess.run([sys.executable, '-I', SCRIPT, 'erdr', '--in', 'v.tsv', '--dir', 't', '--out', 'e.tsv',
                                    *dod], cwd=d, capture_output=True, encoding='utf-8', errors='replace', timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr)
                with open(os.path.join(d, 'e.tsv'), encoding='utf-8') as f:
                    return list(csv.DictReader(f, delimiter='\t'))

            e = zapusk()
            po = {x['erdr']: x for x in e}
            self.assertEqual(po['12024000000099999']['sprav'], '1')          # дві форми номера — одна справа
            self.assertEqual(po['12024000000099999']['masovyi'], '0')
            self.assertEqual(po[masovyi]['sprav'], str(E.MASOVYI + 1))
            self.assertEqual(po[masovyi]['masovyi'], '1')
            self.assertEqual(e[-1]['erdr'], masovyi)                           # масовий — після решти
            with open(os.path.join(d, 'e.opysky.tsv'), encoding='utf-8') as f:
                o = list(csv.DictReader(f, delimiter='\t'))
            self.assertEqual([(x['nomer_u_teksti'], x['imovirnyi'], x['imovirnyi_z']) for x in o],
                             [('423023000000000249', '42023000000000249', 'dokument')])
            e = zapusk('--maks-sprav', str(E.MASOVYI))
            self.assertNotIn(masovyi, {x['erdr'] for x in e})
            with open(os.path.join(d, 'e.tsv.pidsumok.json'), encoding='utf-8') as f:
                p = json.load(f)
            self.assertEqual(p['prybrano_maks_sprav'], {masovyi: E.MASOVYI + 1})
            self.assertEqual(p['opysky_z_imovirnym'], 1)
        finally:
            shutil.rmtree(d, ignore_errors=True)


class Fix411Tests(unittest.TestCase):
    def test_html_to_text(self):
        raw = ('<html><head><style>BODY { mso-paper-source: 0; }</style><script>function OnLoad(){}</script></head>'
               '<body><p>Справа&nbsp;№ 4/371-06</p><!-- коментар --><p>Суддя&nbsp;&nbsp;Білоус В.В.</p></body></html>')
        t = E.html_to_text(raw)
        self.assertNotIn('mso-', t)
        self.assertNotIn('OnLoad', t)
        self.assertNotIn('&nbsp;', t)
        self.assertIn('Справа № 4/371-06', t)
        self.assertIn('Суддя Білоус В.В.', t)

    def test_doc_ids(self):
        self.assertEqual(E.doc_ids('https://reyestr.court.gov.ua/Review/22400000-190h9jwst9, 4504, '
                                   'https://reyestr.court.gov.ua/Review/140000001'), {'22400000', '4504', '140000001'})

    def test_davni_web_url(self):
        d = tempfile.mkdtemp(prefix='web_')
        try:
            E.UVAGA.clear()
            cols = ['doc_id', 'doc_url', 'web_url']
            E.write_tsv(os.path.join(d, 'x.tsv'), cols, [['327681', 'u', 'https://reyestr.court.gov.ua/?reg_numb=327681'],
                                                       ['133051969', 'u', 'https://reyestr.court.gov.ua/Review/133051969']])
            self.assertTrue(any('1 давніх документів' in u for u in E.UVAGA))
            self.assertIn('>= 23900000', E.SELECT_OUT)
            self.assertIn('?reg_numb=', E.SELECT_OUT)
        finally:
            shutil.rmtree(d, ignore_errors=True)


class DocYearTests(unittest.TestCase):
    def test_bounds(self):
        m = {2006: (2, 1472696), 2007: (39579, 6423999), 2025: (124175905, 133050995), 2026: (133050996, 142295374)}
        self.assertEqual(E.years_of_doc(100000, m), [2007, 2006])           # давні роки перетинаються
        self.assertEqual(E.years_of_doc(133050995, m), [2025])
        self.assertEqual(E.years_of_doc(150000000, m), list(range(E.this_year(), 2025, -1)))  # новіший за всі межі
        self.assertEqual(E.years_of_doc(150000000, {2025: (1, 10)}), list(range(E.this_year(), 2024, -1)))
        self.assertEqual(E.years_of_doc(50000000, m), [])


class JudgeTests(unittest.TestCase):
    def test_match(self):
        self.assertTrue(E.judge_match('Вигадько С. В.', 'Вигадько Сергій Володимирович'))
        self.assertTrue(E.judge_match('Вигадько Сергій Володимирович', 'С.В. Вигадько'))
        self.assertFalse(E.judge_match('Вигадько С. В.', 'Вигадько О. В.'))


class CliTests(Base):
    def test_meta_case_without_years(self):
        r = self.run_cli('meta', '--case', '757/99999/24-к', '--out', 'k1.tsv')
        rows = self.read('k1.tsv')
        self.assertEqual(sorted(x['doc_id'] for x in rows), ['120000001', '120000004', '125000001'])
        self.assertIn('Роки надходження за номером справи', r.stderr)
        with open(os.path.join(self.work, 'k1.tsv.pidsumok.json'), encoding='utf-8') as f:
            p = json.load(f)
        self.assertEqual(p['dokumentiv'], 3)
        self.assertEqual(p['vylucheno_status0'], 1)
        self.assertTrue(any('status 0' in u for u in p['poperedzhennia']))
        self.assertIn('date_publ', rows[0])

    def test_include_removed(self):
        self.run_cli('meta', '--case', '757/99999/24-к', '--include-removed', '--out', 'k1r.tsv')
        self.assertEqual(len(self.read('k1r.tsv')), 4)

    def test_nbsp_case_found(self):
        self.run_cli('meta', '--years', '2024', '--case', '280/8549/24', '--out', 'nbsp.tsv')
        self.assertEqual([x['doc_id'] for x in self.read('nbsp.tsv')], ['120000003'])

    def test_meta_without_years_and_case_fails(self):
        r = self.run_cli('meta', '--court', '2606', '--out', 'x.tsv', ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('--years', r.stderr)

    def test_judge(self):
        self.run_cli('meta', '--years', '2024-2025', '--court', '2606', '--judge', 'Вигадько С. В.', '--out', 'j.tsv')
        self.assertEqual(sorted(x['doc_id'] for x in self.read('j.tsv')), ['120000003', '125000002'])

    def test_doc_with_years(self):
        self.run_cli('doc', '--id', 'https://reyestr.court.gov.ua/Review/125000002', '--years', '2025', '--out', 'd.tsv')
        self.assertEqual([x['cause_num'] for x in self.read('d.tsv')], ['10/б-711'])

    def test_case_file(self):
        with open(os.path.join(self.work, 'spr.tsv'), 'w', encoding='utf-8') as f:
            f.write('court_code\tcase_number\n4874\t757/99999/24-к\n4874\t10/б-711\n4874\t757/99999/24-к\n')
        r = self.run_cli('meta', '--years', '2024-2025', '--case-file', 'spr.tsv', '--court', '2606', '--out', 'cf.tsv')
        self.assertIn('Номерів справ з файла spr.tsv: 2', r.stderr)
        rows = self.read('cf.tsv')
        self.assertIn('10/б-711', {x['cause_num'] for x in rows})
        self.assertNotIn('4824', {x['court_code'] for x in rows})
        self.assertEqual(E.spravy_z_failu(os.path.join(self.work, 'spr.tsv')), ['757/99999/24-к', '10/б-711'])

    def test_zatrymka(self):
        r = self.run_cli('zatrymka', '--years', '2024-2025', '--court', '2606', '--judge', 'Вигадько С.В.', '--min-dok', '1',
                         '--out', 'z')
        with open(os.path.join(self.work, 'z.tsv.pidsumok.json'), encoding='utf-8') as f:
            p = json.load(f)
        self.assertEqual(p['suddia']['dokumentiv'], 2)
        self.assertEqual(p['suddia']['mediana'], 1)
        self.assertGreater(p['inshi']['max'], 200)
        self.assertEqual(p['misce'], 3)          # Гречана 253, Головко 5, Вигадько 1
        self.assertTrue(os.path.exists(os.path.join(self.work, 'z.xlsx')))
        self.assertIn('не дата складення повного тексту', r.stderr)

    def test_report_xlsx(self):
        import datetime as dt, openpyxl
        self.run_cli('meta', '--case', '757/99999/24-к', '--include-removed', '--out', 'rep.tsv')
        env = dict(os.environ, EDRSR_CACHE=self.cache)
        tdir = os.path.join(self.work, 'texts')
        with open(os.path.join(self.work, 'rep.tsv'), encoding='utf-8') as f:     # 4.5.0: текст — з маніфестом
            r1 = [r for r in csv.DictReader(f, delimiter='\t') if r['doc_id'] == '120000001'][0]
        E.zberehty_teksty(tdir, [(r1, 'коротко')])
        r = subprocess.run([sys.executable, '-I', SCRIPT, 'report', '--in', 'rep.tsv', '--dir', 'texts', '--xlsx', 'rep.xlsx'],
                           cwd=self.work, env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        wb = openpyxl.load_workbook(os.path.join(self.work, 'rep.xlsx'))
        ws = wb['Реєстр']
        head = [c.value for c in ws[1]]
        self.assertIsInstance(ws.cell(row=2, column=head.index('Дата ухвалення') + 1).value, dt.datetime)
        zatr = {ws.cell(row=i, column=head.index('doc_id') + 1).value: ws.cell(row=i, column=head.index('Днів від ухвалення до надходження') + 1).value
                for i in range(2, ws.max_row + 1)}
        self.assertEqual(zatr['125000001'], 253)                          # 29.05.2025 → 06.02.2026
        tekst = {ws.cell(row=i, column=head.index('doc_id') + 1).value: ws.cell(row=i, column=head.index('Текст') + 1).value
                 for i in range(2, ws.max_row + 1)}
        self.assertIn('майже порожній', tekst['120000001'])
        self.assertIn('Справи', wb.sheetnames)
        self.assertEqual(wb['Справи'].max_row, 2)                          # одна справа (ключ без суфікса)


class SchemaTests(Base):
    def test_new_and_missing_columns_warn(self):
        loc = os.path.join(self.tmp, 'arkhivy2')
        os.makedirs(loc)
        cols = [c for c in COLS if c != 'judge'] + ['nova_kolonka']
        rows = [[v for c, v in zip(COLS, r) if c != 'judge'] + ['x'] for r in DOCS[2024]]
        make_zip(os.path.join(loc, 'edrsr_data_2024.zip'), 2024, cols, rows)
        env = dict(os.environ, EDRSR_CACHE=os.path.join(self.tmp, 'cache2'))
        r = subprocess.run([sys.executable, '-I', SCRIPT, 'meta', '--years', '2024', '--court', '2606', '--out', 's.tsv',
                            '--local', loc], cwd=self.work, env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=300)
        self.assertIn('нові колонки nova_kolonka', r.stderr)
        self.assertIn('немає колонок judge', r.stderr)


class LockTests(unittest.TestCase):
    def test_lock_reentrant_between_years(self):
        old = E.CACHE
        E.CACHE = tempfile.mkdtemp()
        try:
            with E.year_lock(2024):
                with E.year_lock(2025):
                    pass
        finally:
            shutil.rmtree(E.CACHE, ignore_errors=True)
            E.CACHE = old


def modul_courts(indeks, kesh, arkhivy):
    """edrsr.py з заданим індексом, у якого річні архіви беруться з теки arkhivy замість мережі."""
    spec = importlib.util.spec_from_file_location('edrsr_courts_t', SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.INDEKS, m.CACHE = indeks, kesh
    year_dir = m.year_dir
    m.year_dir = lambda y, local=None: year_dir(y, local or arkhivy)
    return m


class IndeksTests(unittest.TestCase):
    """4.0: індекс з фікстур (edrsr_indeks.py build → perevir → publikuj --lokalno) і читання без річних архівів."""
    @classmethod
    def setUpClass(cls):
        import datetime as dt
        cls.tmp = tempfile.mkdtemp(prefix='edrsr_ix_')
        cls.local = os.path.join(cls.tmp, 'arkhivy')
        os.makedirs(cls.local)
        Y = E.this_year()
        cls.sjogodni = E.kyiv_now().date().isoformat()   # як у скрипті; за UTC тести падали після опівночі за Києвом
        for y in range(2024, Y + 1):
            rows = [list(r) for r in DOCS.get(y, [])]
            if y == Y:                      # документ, оприлюднений сьогодні (для nove)
                rows.append(['149999999', '2606', '5', '2', '100', '757/1/26-к', cls.sjogodni + ' 00:00:00+02',
                             cls.sjogodni + ' 00:00:00+02', 'Вигадько С. В.', 'https://od.reyestr.court.gov.ua/files/9.rtf', '1',
                             cls.sjogodni + ' 10:00:00+02'])
            make_zip(os.path.join(cls.local, f'edrsr_data_{y}.zip'), y, rows=rows)
        cls.env = dict(os.environ, EDRSR_CACHE=os.path.join(cls.tmp, 'cache_build'))
        ix = os.path.join(ROOT, 'edrsr_indeks.py')
        pub = os.path.join(cls.tmp, 'pub')
        for ch, extra in (('arkhiv', ['--roky', f'2024-{max(2024, Y - 2)}']), ('potochna', [])):
            out = os.path.join(cls.tmp, ch)
            for args in (['build', '--chastyna', ch, '--out', out, '--local', cls.local, '--memory', '1GB', *extra],
                         ['perevir', '--dir', out, '--sha'], ['publikuj', '--dir', out, '--lokalno', pub]):
                r = subprocess.run([sys.executable, '-I', ix, *args], env=cls.env, capture_output=True,
                                   encoding='utf-8', errors='replace', timeout=600)
                assert r.returncode == 0, r.stderr
        # читання: окремий кеш без річних архівів — усе має прийти з індексу
        cls.renv = dict(os.environ, EDRSR_CACHE=os.path.join(cls.tmp, 'cache_read'), EDRSR_INDEKS=pub)
        cls.work = os.path.join(cls.tmp, 'work')
        os.makedirs(cls.work)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_ix(self, *args):
        r = subprocess.run([sys.executable, '-I', SCRIPT, *args, '--dzherelo', 'indeks'], cwd=self.work, env=self.renv,
                           capture_output=True, encoding='utf-8', errors='replace', timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def read(self, name):
        with open(os.path.join(self.work, name), encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f, delimiter='\t'))

    def test_meta_case(self):
        self.run_ix('meta', '--case', '757/99999/24-к', '--out', 'c.tsv')
        self.assertEqual(sorted(x['doc_id'] for x in self.read('c.tsv')), ['120000001', '120000004', '125000001'])
        with open(os.path.join(self.work, 'c.tsv.dzherela.txt'), encoding='utf-8') as f:
            self.assertIn('індекс edrsr-indeks', f.read())
        self.assertFalse(glob.glob(os.path.join(self.tmp, 'cache_read', 'x*')), 'річні архіви не мали завантажуватись')

    def courts(self, *args, env=None, strohyi=True):
        r = subprocess.run([sys.executable, '-I', SCRIPT, 'courts', *args, *(['--dzherelo', 'indeks'] if strohyi else [])], cwd=self.work, env=env or self.renv,
                           capture_output=True, encoding='utf-8', errors='replace', timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr)
        return [x.split('\t') for x in r.stdout.splitlines()[1:]], r.stderr

    def test_courts_z_indeksu(self):
        """4.9.0: courts бере суди й префікси з індексу (edrsr_indeks.py 1.5.0) — той самий результат, що й за річним архівом, без нього."""
        x_do = glob.glob(os.path.join(self.tmp, 'cache_read', 'x*'))
        Y = E.this_year()
        lokalno = dict(os.environ, EDRSR_CACHE=os.path.join(self.tmp, 'cache_courts'))
        for a in (('--code', '2606'), ('--name', 'Печерський'), ('--prefix', '757')):
            for y in ('2024', str(Y)):
                z_ix, e = self.courts(*a, '--year', y)
                self.assertIn('індекс edrsr-indeks', e)
                self.assertEqual(z_ix, self.courts(*a, '--year', y, '--local', self.local, env=lokalno, strohyi=False)[0], (a, y))
                self.assertTrue(z_ix, (a, y))
        vsi, e = self.courts('--prefix', '757')
        self.assertIn('2606', [x[0] for x in vsi])
        self.assertEqual(self.courts('--prefix', '757/1/24-к')[0], vsi)
        self.assertEqual(self.courts('--prefix', '№ 757')[0], vsi)
        self.assertIn(f'2024–{Y}', e)
        self.assertEqual(self.courts('--prefix', '111')[0], [])
        self.assertEqual(glob.glob(os.path.join(self.tmp, 'cache_read', 'x*')), x_do, 'річні архіви не мали завантажуватись')

    def test_courts_bez_tablytsi(self):
        """Індекс, зібраний до 1.5.0 (таблиці немає), чи зіпсований файл: courts рахує за річним архівом, а не дає 0 судів."""
        pub = os.path.join(self.tmp, 'pub_staryi')
        shutil.copytree(self.renv['EDRSR_INDEKS'], pub)
        with open(os.path.join(pub, 'meta.json'), encoding='utf-8') as f:
            m = json.load(f)
        for ch in m['chastyny'].values():
            self.assertIn('sudy_prefiksy.parquet', ch['files'])
            del ch['files']['sudy_prefiksy.parquet']
        with open(os.path.join(pub, 'meta.json'), 'w', encoding='utf-8') as f:
            json.dump(m, f)
        env = dict(os.environ, EDRSR_CACHE=os.path.join(self.tmp, 'cache_bez'), EDRSR_INDEKS=pub)
        m = modul_courts(pub, env['EDRSR_CACHE'], self.local)
        a = argparse.Namespace(year=2024, local=None, name=None, code='2606', prefix=None)
        with contextlib.redirect_stdout(io.StringIO()) as o, contextlib.redirect_stderr(io.StringIO()) as e:
            m.cmd_courts(a)
        self.assertEqual([x.split('\t') for x in o.getvalue().splitlines()[1:]], self.courts('--code', '2606', '--year', '2024')[0])
        self.assertIn('довідник архіву 2024', e.getvalue())
        m.SOURCE = 'indeks'
        with self.assertRaises(SystemExit) as z, contextlib.redirect_stdout(io.StringIO()):
            m.cmd_courts(a)
        self.assertIn('таблиці судів в індексі ще немає', str(z.exception))
        # --svizhe: поточний рік — з річного архіву, як в інших командах
        m = modul_courts(self.renv['EDRSR_INDEKS'], env['EDRSR_CACHE'], self.local)
        m.SVIZHE = True
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertIsNone(m.courts_z_indeksu(argparse.Namespace(year=E.this_year(), local=None), None))

    def test_perevir_tablytsi_sudiv(self):
        """perevir ловить таблицю судів, що не відповідає файлам sud_*; немає таблиці — не помилка."""
        import duckdb
        ix = os.path.join(ROOT, 'edrsr_indeks.py')
        d = os.path.join(self.tmp, 'arkhiv_zipsovanyi')
        shutil.copytree(os.path.join(self.tmp, 'arkhiv'), d)
        f = os.path.join(d, 'sudy_prefiksy.parquet')
        perevir = lambda: subprocess.run([sys.executable, '-I', ix, 'perevir', '--dir', d], env=self.env, capture_output=True, encoding='utf-8', timeout=300)
        self.assertEqual(perevir().returncode, 0)
        con = duckdb.connect()
        con.execute(f"CREATE TABLE t AS SELECT * REPLACE (CASE WHEN court_code = '2606' THEN '111' ELSE pre END AS pre) FROM read_parquet('{f}')")
        con.execute(f"COPY t TO '{f}' (FORMAT parquet)")
        r = perevir()
        self.assertEqual(r.returncode, 1)
        self.assertIn('префікс чи кількість не збігається', r.stderr)
        with open(os.path.join(d, 'chastyna.json'), encoding='utf-8') as fo:
            ch = json.load(fo)
        del ch['files']['sudy_prefiksy.parquet']
        with open(os.path.join(d, 'chastyna.json'), 'w', encoding='utf-8') as fo:
            json.dump(ch, fo)
        self.assertEqual(perevir().returncode, 0)

    def test_meta_nbsp_and_court(self):
        self.run_ix('meta', '--years', '2024', '--case', '280/8549/24', '--out', 'n.tsv')
        self.assertEqual([x['doc_id'] for x in self.read('n.tsv')], ['120000003'])
        self.run_ix('meta', '--years', '2024-2025', '--court-name', 'Печерський районний', '--judge', 'Вигадько С. В.', '--out', 'j.tsv')
        self.assertEqual(sorted(x['doc_id'] for x in self.read('j.tsv')), ['120000003', '125000002'])

    def test_doc(self):
        self.run_ix('doc', '--id', '125000002, https://reyestr.court.gov.ua/Review/120000004', '--out', 'd.tsv')
        self.assertEqual(sorted(x['cause_num'] for x in self.read('d.tsv')), ['10/б-711', '757/99999/24'])

    def test_stale_current_part_falls_back(self):
        pub = os.path.join(self.tmp, 'pub')
        stale = os.path.join(self.tmp, 'pub_stale')
        shutil.copytree(pub, stale)
        mp = os.path.join(stale, 'meta.json')
        with open(mp, encoding='utf-8') as f:
            meta = json.load(f)
        meta['chastyny']['potochna']['zibrano_utc'] -= 3 * 86400
        with open(mp, 'w', encoding='utf-8') as f:
            json.dump(meta, f)
        old = (E.INDEKS, E._IX, E.SOURCE, list(E.UVAGA))
        try:
            E.INDEKS, E._IX, E.SOURCE = stale, None, 'auto'
            self.assertIsNone(E.ix_chastyna_roku(E.this_year()))          # поточні роки — з річних архівів
            self.assertIsNotNone(E.ix_chastyna_roku(2024))                # давні — з індексу
            self.assertTrue(any('понад 2 доби' in u for u in E.UVAGA))
        finally:
            E.INDEKS, E._IX, E.SOURCE = old[0], old[1], old[2]
            E.UVAGA[:] = old[3]

    def test_nove(self):
        self.run_ix('nove', '--dniv', '2', '--court', '2606', '--out', 'nv.tsv')
        self.assertEqual([x['doc_id'] for x in self.read('nv.tsv')], ['149999999'])


if __name__ == '__main__':
    unittest.main()

"""Офлайн-тести початку року: ДСА ще не створила набору ЄДРСР за новий рік (збій збірок edrsr-indeks 01.01.2027).

Автор: В'ячеслав Плескач. Запуск: python3 -m unittest discover -s tests -v (потрібні duckdb, openpyxl). Мережі немає.
"""
import argparse, contextlib, csv, datetime as dt, glob, importlib.util, io, json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAZVA = 'Єдиний державний реєстр судових рішень за {} рік. x'
COLS = ['doc_id', 'court_code', 'judgment_code', 'justice_kind', 'category_code', 'cause_num', 'adjudication_date',
        'receipt_date', 'judge', 'doc_url', 'status', 'date_publ']


def modul(nazva, shliakh):
    spec = importlib.util.spec_from_file_location(nazva, os.path.join(ROOT, shliakh))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def riadok(i, sprava, den):
    return [str(i), '2606', '5', '2', '100', sprava, f'{den} 00:00:00+02', f'{den} 00:00:00+02', 'Вигадько С. В.',
            f'https://od.reyestr.court.gov.ua/files/{i}.rtf', '1', f'{den} 10:00:00+02']


class Dzherela(unittest.TestCase):
    """Коли набору справді немає, а коли це збій джерела чи зміна каталогу."""
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix='edrsr_nr_')
        self.addCleanup(shutil.rmtree, self.t, True)
        self.m = modul('edrsr_nr', 'edrsr.py')
        self.m.CACHE = self.t
        self.m.this_year = lambda: 2031

    def kataloh(self, *roky):
        aa = [[NAZVA.format(r), '', '', '', f'<a href="/dsa/inshe/oddata/{n}/">'] for r, n in roky]
        return mock.patch.object(self.m.urllib.request, 'urlopen', lambda *a, **k: io.BytesIO(json.dumps({'aaData': aa}).encode()))

    def portal(self, *roky):
        res = [{'name': f'x_{y}', 'metadata_modified': '2031', 'resources': [{'name': f'edrsr_data_{y}.zip'}]} for y in roky]
        self.m.http_get = lambda u, t=0: json.dumps({'result': {'results': res}}).encode()

    def test_pidtverdzheno(self):
        self.portal(2030)
        with self.kataloh((2030, 9001)):
            self.assertRaises(self.m.NaboruNemaie, self.m.dsa_page_no, 2031)
            self.assertTrue(self.m.naboru_shche_nemaie(2031))
            self.assertFalse(self.m.naboru_shche_nemaie(2030), 'минулий рік не пропускається ніколи')
        # підтверджену відсутність пам'ятаємо PEREVIRKA_H годин; --svizhe і прострочений запис — перевірка наново
        for svizhe, vik, mozhna in ((False, 0, True), (True, 0, False), (False, 7 * 3600, False)):
            self.m._NEMAIE.clear()
            self.m.SVIZHE = svizhe
            with open(os.path.join(self.t, 'nemaie_naboru_2031_auto.json'), 'w') as f:
                json.dump({'ts': self.m.time.time() - vik}, f)
            self.m.dsa_resource = mock.Mock(side_effect=IOError('мережа'))
            self.assertEqual(self.m.naboru_shche_nemaie(2031), mozhna, (svizhe, vik))

    def test_ne_pidtverdzheno(self):
        """Каталог без наборів двох попередніх років (змінилася назва), збій каталогу, набір на порталі — не «набору немає»."""
        self.portal(2030)
        with self.kataloh((2028, 9000)):
            with self.assertRaises(LookupError) as z:
                self.m.dsa_page_no(2031)
            self.assertNotIsInstance(z.exception, self.m.NaboruNemaie)
            self.assertFalse(self.m.naboru_shche_nemaie(2031))
        self.m._NEMAIE.clear()
        with mock.patch.object(self.m.urllib.request, 'urlopen', side_effect=IOError('502')):
            self.assertFalse(self.m.naboru_shche_nemaie(2031))
        self.m._NEMAIE.clear()
        self.portal(2030, 2031)
        with self.kataloh((2030, 9001)):
            self.assertFalse(self.m.naboru_shche_nemaie(2031), 'набір уже є на порталі')
        self.assertEqual(glob.glob(os.path.join(self.t, 'nemaie_*')), [], 'непідтверджене не запам\'ятовується')

    def test_dzherelo(self):
        """Портал мовчить — досить каталогу ДСА; --dzherelo portal — лише відповідь порталу."""
        self.m.dsa_resource = mock.Mock(side_effect=self.m.NaboruNemaie('x'))
        for dzh, pom, ochik in (('auto', IOError, True), ('dsa', IOError, True), ('portal', IOError, False), ('portal', self.m.NaboruNemaie, True)):
            self.m._NEMAIE.clear()
            shutil.rmtree(self.t, True)
            self.m.SOURCE = dzh
            with mock.patch.object(self.m, 'portal_pkg', side_effect=pom('x')):
                self.assertEqual(self.m.naboru_shche_nemaie(2031), ochik, (dzh, pom))

    def test_roky_z_naborom(self):
        self.m.naboru_shche_nemaie = lambda y, ix=None: True
        self.assertEqual(self.m.roky_z_naborom([2029, 2030, 2031]), [2029, 2030])
        self.assertIn('за 2031 рік у відкритих даних ще немає', self.m.UVAGA[0])
        self.assertEqual(self.m.MEZHI['nemaie_naboru'], [2031])
        self.assertEqual(self.m.roky_z_naborom([2030, 2031], local='t'), [2030, 2031])
        ix = {'meta': {'chastyny': {'potochna': {'roky': [2030, 2031]}}}}
        self.assertEqual(self.m.roky_z_naborom([2030, 2031], ix=ix), [2030, 2031], 'рік уже є в індексі')

    def test_strohyi(self):
        """--dzherelo indeks: без мережі — лише запис збирача nemaie_naboru."""
        self.m.SOURCE = 'indeks'
        self.m.dsa_resource = self.m.portal_pkg = mock.Mock(side_effect=AssertionError('мережа'))
        ix = {'meta': {'chastyny': {'potochna': {'roky': [2029, 2030], 'nemaie_naboru': [2031]}, 'arkhiv': {'roky': [2029]}}}}
        self.assertTrue(self.m.naboru_shche_nemaie(2031, ix))
        del ix['meta']['chastyny']['potochna']['nemaie_naboru']
        self.assertFalse(self.m.naboru_shche_nemaie(2031, ix))


class Zbirka(unittest.TestCase):
    """Збірка 1 січня: поточна частина — два попередні роки, архівна — до позаминулого (перетин у рік Р-2)."""
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp(prefix='edrsr_nrz_')
        cls.loc, cls.pub = os.path.join(cls.t, 'arkhivy'), os.path.join(cls.t, 'pub')
        os.makedirs(cls.loc)
        T = modul('test_edrsr_f', os.path.join('tests', 'test_edrsr.py'))
        cls.sj = dt.datetime(2027, 1, 1, 9, 20)
        for y, rows in ((2024, [riadok(1, '757/1/24-к', '2024-05-05')]), (2025, [riadok(2, '757/1/24-к', '2025-05-05'), riadok(4, '757/9/25-к', '2025-06-05')]),
                        (2026, [riadok(3, '757/1/24-к', '2026-12-30')])):
            if y == 2025:                       # оприлюднено наприкінці грудня — у вікні novi обох частин
                rows[0][-1] = '2026-12-30 10:00:00+02'
            T.make_zip(os.path.join(cls.loc, f'edrsr_data_{y}.zip'), y, cols=COLS, rows=rows)
        I = modul('edrsr_indeks_nr', 'edrsr_indeks.py')
        cls.chas(I.E)
        I.E.CACHE = os.path.join(cls.t, 'kesh_zb')
        yd = I.E.year_dir
        I.E.year_dir = lambda y, local=None: yd(y, cls.loc)      # без 2027: звернення до нього зупинило б збірку
        cls.opys = {}
        for ch, roky in (('arkhiv', '2024-2025'), ('potochna', None)):
            out = os.path.join(cls.t, ch)
            with contextlib.redirect_stderr(io.StringIO()) as e:
                I.cmd_build(argparse.Namespace(chastyna=ch, roky=roky, out=out, temp=None, local=None, dzherelo='auto', memory='1GB', novi_dniv=30))
                I.cmd_perevir(argparse.Namespace(dir=out, sha=True))
                I.cmd_publikuj(argparse.Namespace(dir=out, lokalno=cls.pub, repo=None, zalyshyty=2))
            cls.zhurnal = e.getvalue()
            with open(os.path.join(out, 'chastyna.json'), encoding='utf-8') as f:
                cls.opys[ch] = json.load(f)
        cls.I = I

    @classmethod
    def chas(cls, m):
        m.kyiv_now, m.this_year = lambda: cls.sj, lambda: 2027
        m.naboru_shche_nemaie = lambda y, ix=None: y == 2027

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.t, ignore_errors=True)

    def chytach(self):
        m = modul('edrsr_nr_ch', 'edrsr.py')
        self.chas(m)
        m.INDEKS, m.CACHE = self.pub, os.path.join(self.t, 'kesh_ch')
        m.year_dir = mock.Mock(side_effect=AssertionError('річний архів'))
        m.UVAGA.clear()
        return m

    def zapusk(self, *args):
        m = self.chytach()
        out = os.path.join(self.t, 'v.tsv')
        with mock.patch.object(sys, 'argv', ['edrsr.py', *args, '--out', out]), contextlib.redirect_stderr(io.StringIO()):
            m.main()
        with open(out, encoding='utf-8', newline='') as f:
            return [r['doc_id'] for r in csv.DictReader(f, delimiter='\t')], m

    def test_roky(self):
        self.assertEqual(self.opys['potochna']['roky'], [2025, 2026])
        self.assertEqual(self.opys['potochna']['nemaie_naboru'], [2027])
        self.assertEqual(self.opys['arkhiv']['nemaie_naboru'], [])
        self.assertIn('::warning::Набору ЄДРСР за 2027 рік ще немає', self.zhurnal)
        with mock.patch.object(self.I.E, 'naboru_shche_nemaie', lambda y: False):
            self.assertEqual(self.I.roky_chastyny('potochna'), [2026, 2027])
        self.assertEqual(self.I.roky_chastyny('potochna', None, 'teka'), [2026, 2027], 'з --local рік не пропускається мовчки')
        self.assertEqual(self.I.roky_chastyny('arkhiv')[-1], 2025)

    def test_meta_bez_rokiv(self):
        """Те саме, що не працювало 01.01.2027: номер справи без --years → роки до 2027."""
        ids, m = self.zapusk('meta', '--case', '757/1/24-к')
        self.assertEqual(ids, ['1', '2', '3'])
        self.assertTrue(any('за 2027 рік' in u for u in m.UVAGA))

    def test_lyshe_novyi_rik(self):
        with self.assertRaises(SystemExit) as z:
            self.zapusk('meta', '--years', '2027', '--court', '2606')
        self.assertIn('набору ЄДРСР ще немає', str(z.exception))

    def test_peretyn_rokiv(self):
        """Рік 2025 — в обох частинах: документи не двояться."""
        self.assertEqual(sorted(self.zapusk('nove', '--dniv', '5')[0]), ['2', '3'])
        self.assertEqual(self.zapusk('doc', '--id', '2,4')[0].__len__(), 2)
        self.assertEqual(sorted(self.zapusk('meta', '--years', '2024-2027', '--court', '2606')[0]), ['1', '2', '3', '4'])

    def test_nove_poperedzhennia(self):
        _, m = self.zapusk('nove', '--dniv', '5')
        self.assertEqual(m.MEZHI['nemaie_naboru'], [2027])

    def test_doc_bilshyi_za_mezhi(self):
        """doc_id понад відомі межі: 2027 рік не зупиняє пошуку в 2026-му."""
        m = self.chytach()
        m.year_dir = mock.Mock(side_effect=SystemExit('архів 2026'))
        with mock.patch.object(sys, 'argv', ['edrsr.py', 'doc', '--id', '999999999', '--out', os.path.join(self.t, 'd.tsv')]), \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaisesRegex(SystemExit, 'архів 2026'):
            m.main()
        self.assertEqual(m.year_dir.call_args.args[0], 2026)


if __name__ == '__main__':
    unittest.main()

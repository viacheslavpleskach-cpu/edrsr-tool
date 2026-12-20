"""Регресійні тести за незалежним аудитом ЄДРСР, п'ята черга (20.12.2026): № 30 — вміст вхідного TSV лише дані.

Автор: В'ячеслав Плескач. Запуск: python3 -I -m unittest discover -s tests (потрібні duckdb, openpyxl, striprtf). Без мережі.
Сценарії (рецензія раунду 2, розд. 4: «приймати цифровий ID, дозволені адреси та текстові значення Excel»):
- doc_id «../x» (ім'я файла тексту) — рядок відкинуто з попередженням і записом у межах перевірки;
- doc_url поза od.reyestr.court.gov.ua (інший вузол, file://, облікові дані в адресі, нестандартний порт) — текст не
  завантажується, urlopen не викликається; web_url поза reyestr.court.gov.ua — посилання прибрано;
- значення з даних, що починається з «=», — у реєстрі Excel текст, а не формула.
На edrsr.py 4.6.1 не проходять, на 4.6.2 — проходять.
№ 16 (залишок; edrsr_indeks.py 1.2.0): perevir звіряє представлення частини за відбитком полів — змінене значення
поля в одному sud_*, ключ справи в doc_*, рядок у чужій групі суду при незмінній кількості раніше проходили перевірку;
чиста частина — проходить (контроль). На 1.1.0 не проходять (крім контролю), на 1.2.0 — проходять.
№ 18 (залишок; erdr_indeks.py 1.7.0, edrsr.py 4.6.2): текст, порожній чи закороткий після перетворення, — стан
tekst = -4 без пар (раніше номер із нього бувся як з повноцінного тексту), у erdr.json — neprydatnyi_tekst і bez_nomera
(текст є, номера немає); читач попереджає про непридатні тексти й пише обидва числа в межі перевірки. На 1.6.0 / 4.6.1
не проходять, на 1.7.0 / 4.6.2 — проходять.
№ 31 (залишок; edrsr_indeks.py 1.3.0, erdr_indeks.py 1.8.0): в описі частини й erdr.json — результат тестів коміту
збирача (testy_zbiracha, зі змінної EDRSR_TESTY_ZBIRACHA, яку пише процес збірки) і адреса запуску Actions
(zapusk_zbirky); непридатний опис — «невідомо», без падіння. На 1.2.0 / 1.7.0 не проходять.
"""
import csv, glob, importlib.util, json, os, shutil, sys, tempfile, types, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import test_edrsr as T                      # noqa: E402

E = T.E
KOL = ['doc_id', 'cause_num', 'adjudication_date', 'receipt_date', 'judge', 'court_name', 'judgment_form', 'doc_url',
       'web_url', 'status', 'date_publ']


def ryadok(i, doc_url='', web_url='', sprava='757/1/25'):
    return {'doc_id': i, 'cause_num': sprava, 'adjudication_date': '2025-01-10', 'receipt_date': '2025-01-11',
            'judge': 'Суддя А. А.', 'court_name': 'Суд', 'judgment_form': 'Ухвала', 'doc_url': doc_url,
            'web_url': web_url, 'status': '1', 'date_publ': '2025-01-12'}


class Vkhid30(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='audyt5_')
        self.cwd = os.getcwd()
        os.chdir(self.d)
        E.UVAGA.clear()
        E.MEZHI.clear()
        self.env = mock.patch.dict(os.environ, {'EDRSR_TESTY_FILE': ''})   # тут file:// не дозволено
        self.env.start()

    def tearDown(self):
        self.env.stop()
        os.chdir(self.cwd)
        shutil.rmtree(self.d, ignore_errors=True)

    def vybirka(self, rows, path='v.tsv'):
        with open(path, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, KOL, delimiter='\t', lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
        return path

    def test_doc_id_ne_chyslo_vidkynuto(self):
        p = self.vybirka([ryadok('../../zlyi', 'https://od.reyestr.court.gov.ua/files/1.rtf'),
                          ryadok('123', 'https://od.reyestr.court.gov.ua/files/123.rtf')])
        rows = E.read_tsv(p)
        self.assertEqual([r['doc_id'] for r in rows], ['123'])
        self.assertTrue(any('doc_id не число' in v for v in E.MEZHI.get('vidkhyleno_vkhid', [])))

    def test_adresy_poza_reiestrom(self):
        p = self.vybirka([ryadok('1', 'https://evil.example/1.rtf', 'javascript:alert(1)'),
                          ryadok('2', 'file:///etc/passwd', 'https://reyestr.court.gov.ua/Review/2'),
                          ryadok('3', 'https://user:pw@od.reyestr.court.gov.ua/3.rtf'),
                          ryadok('4', 'https://od.reyestr.court.gov.ua:8443/4.rtf'),
                          ryadok('5', 'https://od.reyestr.court.gov.ua/files/5.rtf', 'https://reyestr.court.gov.ua/Review/5')])
        rows = {r['doc_id']: r for r in E.read_tsv(p)}
        self.assertEqual([i for i, r in rows.items() if r['doc_url']], ['5'])
        self.assertEqual([i for i, r in rows.items() if r['web_url']], ['2', '5'])

    def test_texts_ne_zvertaietsia_do_storonnikh_adres(self):
        p = self.vybirka([ryadok('1', 'https://evil.example/1.rtf'), ryadok('2', 'file:///etc/passwd'),
                          ryadok('../3', 'https://od.reyestr.court.gov.ua/files/3.rtf')])
        vyklyky = []

        def urlopen(u, *a, **k):
            vyklyky.append(u)
            raise IOError('мережа в тесті не використовується')
        with mock.patch.object(E.urllib.request, 'urlopen', side_effect=urlopen):
            E.cmd_texts(types.SimpleNamespace(inp=p, dir='tx', keep_rtf=False, threads=1))
        self.assertEqual(vyklyky, [])
        self.assertFalse(os.path.exists(os.path.join(self.d, '3.txt')))

    def test_excel_formula_z_danykh_tekst(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest('немає openpyxl')
        p = self.vybirka([ryadok('1', 'https://od.reyestr.court.gov.ua/files/1.rtf', 'https://reyestr.court.gov.ua/Review/1',
                                 sprava='=HYPERLINK("https://evil.example","757/1/25")')])
        E.xlsx_report(E.read_tsv(p), 'r.xlsx')
        ws = openpyxl.load_workbook('r.xlsx')['Реєстр']
        komirky = [c for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith('=HYPERLINK')]
        self.assertTrue(komirky)
        self.assertTrue(all(c.data_type == 's' for c in komirky))


spec = importlib.util.spec_from_file_location('edrsr_indeks_t5', os.path.join(ROOT, 'edrsr_indeks.py'))
X = importlib.util.module_from_spec(spec)
sys.modules.setdefault('edrsr', E)
spec.loader.exec_module(X)


class Indeks16(unittest.TestCase):
    """№ 16: двостороння звірка трьох представлень частини індексу (sprava_*, sud_*, doc_*)."""

    @classmethod
    def setUpClass(cls):
        T.IndeksTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def kopiia(self, imia):
        d = os.path.join(self.tmp, imia)
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(os.path.join(self.tmp, 'potochna'), d)
        return d

    def perepysaty(self, f, select):
        import duckdb
        con = duckdb.connect()
        tmp = f + '.new'
        con.execute(f"COPY ({select.format(f=f)}) TO '{tmp}' (FORMAT parquet)")
        con.close()
        os.replace(tmp, f)

    def perevir(self, d):
        try:
            X.cmd_perevir(types.SimpleNamespace(dir=d, sha=False))
        except SystemExit as e:
            return e.code
        return 0

    def neporozhnii(self, d, pat):
        import duckdb
        for f in sorted(glob.glob(os.path.join(d, pat))):
            if duckdb.connect().execute(f"SELECT count(*) FROM read_parquet('{f}')").fetchone()[0]:
                return f
        self.fail('немає непорожнього файла ' + pat)

    def test_chysta_chastyna_kontrol(self):
        self.assertEqual(self.perevir(self.kopiia('ch0')), 0)

    def test_zmineno_pole_v_sud(self):
        d = self.kopiia('ch1')
        f = self.neporozhnii(d, 'sud_*.parquet')
        self.perepysaty(f, "SELECT * REPLACE (CASE WHEN row_number() OVER () = 1 THEN 'Інший Суддя' ELSE judge END AS judge) FROM read_parquet('{f}')")
        self.assertEqual(self.perevir(d), 1)

    def test_zmineno_kliuch_u_doc(self):
        d = self.kopiia('ch2')
        f = self.neporozhnii(d, 'doc_*.parquet')
        self.perepysaty(f, "SELECT * REPLACE (CASE WHEN row_number() OVER () = 1 THEN k || 'x' ELSE k END AS k) FROM read_parquet('{f}')")
        self.assertEqual(self.perevir(d), 1)

    def test_riadok_u_chuzhii_hrupi_sudu(self):
        import duckdb
        d = self.kopiia('ch3')
        f = self.neporozhnii(d, 'sud_*.parquet')
        n = int(os.path.basename(f)[4:6])
        inshyi = os.path.join(d, 'sud_%02d.parquet' % ((n + 1) % 64))
        con = duckdb.connect()
        con.execute(f"CREATE TABLE a AS SELECT *, row_number() OVER () AS _n FROM read_parquet('{f}')")
        dzh = f"SELECT * FROM read_parquet('{inshyi}') UNION ALL BY NAME " if os.path.exists(inshyi) else ''
        con.execute(f"COPY ({dzh}SELECT * EXCLUDE (_n) FROM a WHERE _n = 1) TO '{inshyi}.new' (FORMAT parquet)")
        con.execute(f"COPY (SELECT * EXCLUDE (_n) FROM a WHERE _n > 1) TO '{f}.new' (FORMAT parquet)")
        con.close()
        os.replace(inshyi + '.new', inshyi)
        os.replace(f + '.new', f)                # кількість і поля ті самі — рядок лише в чужій групі суду
        self.assertEqual(self.perevir(d), 1)

import test_audyt_raund3 as R3               # noqa: E402
import test_erdr_indeks as TE                # noqa: E402


class Erdr18Zalyshok(unittest.TestCase):
    setUp, tearDown = R3.Erdr9.setUp, R3.Erdr9.tearDown

    def test_obrizanyi_tekst_bez_par_i_bez_nomera(self):
        import duckdb
        u1, u2, u3 = 'https://x/1.rtf', 'https://x/2.rtf', 'https://x/3.rtf'
        rows = [dict(TE.doc(1, '991/1/24', '2024-03-01'), doc_url=u1), dict(TE.doc(2, '991/2/24', '2024-03-02'), doc_url=u2),
                dict(TE.doc(3, '991/3/24', '2024-03-03'), doc_url=u3)]
        X = TE.X
        out = os.path.join(self.d, 'ix_obr')
        povnyi = ' Текст ухвали суду у кримінальному провадженні. ' * 10
        teksty = {u1: f'провадження № {TE.N1}',                      # обрізаний після перетворення — лише рядок
                  u2: f'провадження № {TE.N2}' + povnyi,
                  u3: 'Ухвала без номера.' + povnyi}                 # текст придатний, номера немає
        a = types.SimpleNamespace(out=out, baza='none', repo='t/t', sudy='4910', threads=2, limit=None, roky='2024-2025',
                                  povtoryty_404=False, zvirka_vmistu=False)
        with mock.patch.object(X, 'vybirka', lambda roky, sudy, tmp: (rows, {})), \
                mock.patch.object(X.Zbir, 'tekst', lambda _, url: (teksty[url], '')):
            X.cmd_zbir(a)
        con = duckdb.connect()
        pary = sorted(con.execute(f"SELECT doc_id::VARCHAR FROM read_parquet('{out}/pary_*.parquet')").fetchall())
        self.assertEqual(pary, [('2',)])                              # з обрізаного тексту (1) номер не взято
        stan = dict(con.execute(f"SELECT doc_id::VARCHAR, tekst FROM read_parquet('{out}/dok_*.parquet')").fetchall())
        self.assertEqual((stan['1'], stan['2'], stan['3']), (-4, 1, 1))
        k = json.load(open(os.path.join(out, 'erdr.json'), encoding='utf-8'))['kilkist']['2024']
        self.assertEqual((k['neprydatnyi_tekst'], k['bez_nomera']), (1, 1))


class Erdr18Chytach(unittest.TestCase):
    setUp, tearDown, meta, zapyt = R3.Erdr18.setUp, R3.Erdr18.tearDown, R3.Erdr18.meta, R3.Erdr18.zapyt

    def test_poperedzhennia_i_mezhi(self):
        self.meta(kilkist={'2024': {'dokumentiv': 100, 'z_tekstom': 90, 'ne_zavantazheno': 0, 'nemaie_failu': 0,
                                    'vylucheno': 0, 'bez_adresy': 0, 'z_nomerom': 2, 'par': 2, 'nomeriv': 2,
                                    'neprydatnyi_tekst': 7, 'bez_nomera': 81}})
        uv, m = self.zapyt()
        self.assertIn('7 документів мають порожній чи закороткий текст', uv)
        self.assertEqual((m['neprydatnyi_tekst'], m['z_tekstom_bez_nomera']), (7, 81))


class Pokhodzhennia31(unittest.TestCase):
    def test_testy_i_zapusk(self):
        env = {'EDRSR_TESTY_ZBIRACHA': '{"protses": "Тести edrsr.py", "rezultat": "success", "sha": "abc"}',
               'GITHUB_RUN_ID': '123', 'GITHUB_REPOSITORY': 'v/edrsr-indeks', 'GITHUB_SERVER_URL': 'https://github.com'}
        with mock.patch.dict(os.environ, env):
            for modul in (X, TE.X):
                p = modul.pokhodzhennia()
                self.assertEqual(p['testy_zbiracha']['rezultat'], 'success')
                self.assertEqual(p['zapusk_zbirky'], 'https://github.com/v/edrsr-indeks/actions/runs/123')
                self.assertIn('zalezhnosti', p)
        with mock.patch.dict(os.environ, {'EDRSR_TESTY_ZBIRACHA': 'не json'}):
            self.assertTrue(X.pokhodzhennia()['testy_zbiracha']['rezultat'].startswith('невідомо'))


if __name__ == '__main__':
    unittest.main()

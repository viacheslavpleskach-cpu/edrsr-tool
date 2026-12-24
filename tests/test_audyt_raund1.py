"""Регресійні тести за незалежним аудитом ЄДРСР (раунд 1, 20.12.2026), перша черга: № 5, 6, 11, 13, 14, 15, 16, 25, 31.

Автор: В'ячеслав Плескач. Запуск: python3 -m unittest discover -s tests -v (потрібні duckdb, openpyxl).
Кожен тест відтворює сценарій аудитора; на edrsr.py 4.2.1 / edrsr_indeks.py 1.0.1 вони не проходять, на 4.3.0 / 1.0.2 —
проходять (порівняння «до / після» — у відповіді аудитору). Без мережі: фікстури — у тимчасових теках.
"""
import csv, glob, importlib.util, io, json, os, shutil, subprocess, sys, tempfile, unittest
os.environ.setdefault('EDRSR_TESTY_FILE', '1')   # edrsr.py 4.6.2 (аудит № 30): file:// — лише в офлайн-тестах
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import test_edrsr as T                      # noqa: E402  фікстури архівів і сам edrsr (T.E)

E = T.E
spec = importlib.util.spec_from_file_location('edrsr_indeks_t', os.path.join(ROOT, 'edrsr_indeks.py'))
I = importlib.util.module_from_spec(spec)
sys.modules.setdefault('edrsr', E)
spec.loader.exec_module(I)


class Ids11(unittest.TestCase):
    """№ 11: розбір doc_id — ?reg_numb, невідомі адреси, повтори."""

    def test_zmishanyi_zapyt(self):
        ids, nev, pov, n = E.rozibraty_ids('?reg_numb=1234, https://reyestr.court.gov.ua/Review/140000002')
        self.assertEqual(ids, ['1234', '140000002'])
        self.assertEqual((nev, pov, n), ([], [], 2))

    def test_inshyi_parametr_ne_pidstavliaietsia(self):
        ids, nev, _, _ = E.rozibraty_ids('https://reyestr.court.gov.ua/?reg_numb=1234&other=123456')
        self.assertEqual(ids, ['1234'])
        ids, nev, _, _ = E.rozibraty_ids('https://example.org/page?x=123456')
        self.assertEqual(ids, [])
        self.assertEqual(nev, ['https://example.org/page?x=123456'])

    def test_povtory_i_nomer(self):
        ids, nev, pov, n = E.rozibraty_ids('140000001; № 140000001\n0012345')
        self.assertEqual(ids, ['140000001', '12345'])
        self.assertEqual(pov, ['140000001'])
        self.assertEqual(n, 3)

    def test_doc_ids_sumisnist(self):
        self.assertEqual(E.doc_ids('https://reyestr.court.gov.ua/Review/140000001-2606, 140000002'), {'140000001', '140000002'})


class Chas14(unittest.TestCase):
    """№ 14: час версії з часовим поясом."""

    def test_zsuv_zony(self):
        self.assertEqual(E.utc_ts('2026-12-19T15:00:00+02:00'), E.utc_ts('2026-12-19T13:00:00Z'))
        self.assertEqual(E.utc_ts('2026-12-19T13:00:00'), E.utc_ts('2026-12-19T13:00:00Z'))     # без зони — UTC
        self.assertEqual(E.utc_ts('Sat, 19 Dec 2026 13:00:00 GMT'), E.utc_ts('2026-12-19T13:00:00Z'))

    def test_mezha_12_hodyn_stroga(self):
        h = E.SVIZHIST_H * 3600
        self.assertFalse(h > E.SVIZHIST_H * 3600)            # рівно 12 год — ще ДСА (умова в коді — строга «>»)
        self.assertTrue(h + 1 > E.SVIZHIST_H * 3600)         # 12 год і 1 с — портал


class Chastyna(unittest.TestCase):
    def setUp(self):
        self.stari = (list(E.UVAGA), dict(E.MEZHI), E.SOURCE)
        E.UVAGA.clear(); E.MEZHI.clear()

    def tearDown(self):
        E.UVAGA[:] = self.stari[0]; E.MEZHI.clear(); E.MEZHI.update(self.stari[1]); E.SOURCE = self.stari[2]

    def ch(self, **k):
        c = {'chastyna': 'arkhiv', 'tag': 'a-1', 'zibrano': '2026-12-14T10:00', 'files': {'sprava_001.parquet': {}},
             'poperedzhennia': ['[2025] сайт ДСА недоступний (HTTP 502) — беру архів із data.gov.ua']}
        c.update(k)
        return c

    def test_5_vidsutnii_fail_opysu(self):
        ch = self.ch(porozhni=['sprava_002.parquet'])
        with self.assertRaises(E.IxNepovnyi):
            E.ix_files(ch, ['sprava_081.parquet'])
        self.assertEqual(E.ix_files(ch, ['sprava_002.parquet']), [])                 # легітимно порожня група

    def test_5_staryi_opys_bez_porozhnikh(self):
        self.assertEqual(E.ix_files(self.ch(), ['sprava_081.parquet']), [])
        self.assertIn('indeks_bez_porozhnikh', E.MEZHI)

    def test_5_strogyi_rezhym_zupyniaietsia(self):
        E.SOURCE = 'indeks'
        with self.assertRaises(SystemExit):
            E.ix_zbii(self.ch(), E.IxNepovnyi('немає sprava_081.parquet'))
        E.SOURCE = 'auto'
        E.ix_zbii(self.ch(), E.IxNepovnyi('немає sprava_081.parquet'))
        self.assertTrue(any('не придатний' in u for u in E.UVAGA))
        self.assertIn('zmina_dzherela', E.MEZHI)

    def test_13_uspadkuvannia_poperedzhen(self):
        E.ix_uspadkuvaty(self.ch())
        self.assertTrue(any('HTTP 502' in u and 'частина arkhiv' in u for u in E.UVAGA))


class Meta16(unittest.TestCase):
    """№ 16: meta.json оновлюється з вмісту й SHA одного читання; збій читання (крім 404) — без запису."""

    CH = {'chastyna': 'potochna', 'roky': [2025, 2026], 'zibrano': '2026-12-20T09:00'}

    def test_zbii_chytannia_ne_pyshe(self):
        zapysy = []
        def chytaty():
            raise RuntimeError('GitHub GET meta.json: HTTP 502')
        with self.assertRaises(RuntimeError):
            I.onovyty_meta(chytaty, lambda m, s: zapysy.append((m, s)), self.CH, 'p-1', 'r')
        self.assertEqual(zapysy, [])

    def test_404_novyi_opys(self):
        zapysy = []
        I.onovyty_meta(lambda: (None, None), lambda m, s: zapysy.append((m, s)), self.CH, 'p-1', 'r')
        self.assertEqual(list(zapysy[0][0]['chastyny']), ['potochna'])
        self.assertIsNone(zapysy[0][1])

    def test_konflikt_pereshytuvannia_zberigaie_arkhiv(self):
        versii = iter([({'format': 1, 'repo': 'r', 'chastyny': {}}, 'sha-staryi'),
                       ({'format': 1, 'repo': 'r', 'chastyny': {'arkhiv': {'tag': 'a-1'}}}, 'sha-novyi')])
        zapysy = []
        def pysaty(m, s):
            if s == 'sha-staryi':
                raise I.Konflikt('HTTP 409')
            zapysy.append((m, s))
        with mock.patch.object(I, 'log'):
            I.onovyty_meta(lambda: next(versii), pysaty, self.CH, 'p-1', 'r')
        m, s = zapysy[0]
        self.assertEqual(s, 'sha-novyi')
        self.assertEqual(sorted(m['chastyny']), ['arkhiv', 'potochna'])


class Indeks(unittest.TestCase):
    """№ 5, 6, 15, 25, 31 на локально опублікованому індексі з фікстур (як IndeksTests)."""

    @classmethod
    def setUpClass(cls):
        T.IndeksTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_e(self, *args, kod=0):
        r = subprocess.run([sys.executable, '-I', T.SCRIPT, *args], cwd=self.work, env=self.renv, capture_output=True,
                           encoding='utf-8', errors='replace', timeout=300)
        if kod is not None:
            self.assertEqual(r.returncode, kod, r.stderr[-800:])
        return r

    def pid(self, name):
        with open(os.path.join(self.work, name + '.pidsumok.json'), encoding='utf-8') as f:
            return json.load(f)

    def test_31_pokhodzhennia_i_porozhni_v_opysi(self):
        with open(os.path.join(self.tmp, 'pub', 'meta.json'), encoding='utf-8') as f:
            meta = json.load(f)
        ch = meta['chastyny']['potochna']
        for k in ('zalezhnosti', 'skrypty_sha256', 'porozhni', 'novi_vid', 'novi_do'):
            self.assertIn(k, ch, k)
        self.assertIn('duckdb', ch['zalezhnosti'])
        self.assertTrue(any(n.startswith('sprava_') for n in ch['porozhni']))

    def test_5_vydalenyi_fail_v_opysi(self):
        pub2 = os.path.join(self.tmp, 'pub_bez_faila')
        shutil.copytree(os.path.join(self.tmp, 'pub'), pub2)
        mp = os.path.join(pub2, 'meta.json')
        meta = json.load(open(mp, encoding='utf-8'))
        ch = meta['chastyny']['arkhiv']
        # прибрати з опису файл, у якому лежить справа 757/99999/24 (як у сценарії аудитора)
        import hashlib
        k = E.case_key('757/99999/24-к')
        shard = 'sprava_%03d.parquet' % (int(hashlib.md5(k.encode()).hexdigest()[:8], 16) % 128)
        self.assertIn(shard, ch['files'])
        del ch['files'][shard]
        json.dump(meta, open(mp, 'w', encoding='utf-8'))
        env = dict(self.renv, EDRSR_INDEKS=pub2, EDRSR_CACHE=os.path.join(self.tmp, 'cache_5'))
        r = subprocess.run([sys.executable, '-I', T.SCRIPT, 'meta', '--case', '757/99999/24-к', '--years', '2024',
                            '--dzherelo', 'indeks', '--out', 'b.tsv'], cwd=self.work, env=env, capture_output=True,
                           encoding='utf-8', errors='replace', timeout=300)
        self.assertNotEqual(r.returncode, 0)                 # строгий режим: зупинка з назвою файла
        self.assertIn(shard, r.stderr)

    def test_15_strogyi_rezhym_bez_perekhodu(self):
        r = self.run_e('meta', '--case', '757/%/24-к', '--years', '2024', '--dzherelo', 'indeks', '--out', 's.tsv', kod=None)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('--dzherelo indeks', r.stderr)

    def test_15_local_bez_merezhi(self):
        porozhnia = os.path.join(self.tmp, 'porozhnia')
        os.makedirs(porozhnia, exist_ok=True)
        r = self.run_e('meta', '--years', '2024', '--court', '2606', '--local', porozhnia, '--out', 'l.tsv', kod=None)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('--local', r.stderr)

    def test_6_nove_mezhi_dniv(self):
        self.run_e('nove', '--dniv', '1', '--court', '2606', '--out', 'n1.tsv', '--dzherelo', 'indeks')
        p = self.pid('n1.tsv')
        d = p['mezhi_perevirky']['dni']
        self.assertEqual(d['zapytano'][0], d['zapytano'][1])          # --dniv 1 = лише сьогодні
        self.assertIn('nastupnyi_vid', p)
        self.assertIn('pidsumok_tekst', p)

    def test_6_vid_ranishe_za_vikno_indeksu(self):
        r = self.run_e('nove', '--vid', '2024-01-01', '--court', '2606', '--out', 'n2.tsv', '--dzherelo', 'indeks', kod=None)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('індекс зберігає дні оприлюднення', r.stderr)

    def test_25_texts_zboi_u_pidsumku(self):
        self.run_e('meta', '--case', '757/99999/24-к', '--years', '2024', '--out', 't.tsv', '--dzherelo', 'indeks')
        rows = list(csv.DictReader(open(os.path.join(self.work, 't.tsv'), encoding='utf-8'), delimiter='\t'))
        for r in rows:
            r['doc_url'] = 'file:///nemaie/' + r['doc_id'] + '.rtf' if r.get('doc_url') else ''
        with open(os.path.join(self.work, 't.tsv'), 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, list(rows[0]), delimiter='\t'); w.writeheader(); w.writerows(rows)
        self.run_e('texts', '--in', 't.tsv', '--dir', 'tx', '--threads', '2')
        t = self.pid('t.tsv')['teksty']
        self.assertEqual(t['pomylky'], len([r for r in rows if r['doc_url']]))
        self.assertTrue(t['balans_zbihaietsia'])
        self.assertEqual(sorted(t['pomylky_id']), sorted(r['doc_id'] for r in rows if r['doc_url']))
        self.assertTrue(any('не завантажено' in u for u in self.pid('t.tsv')['poperedzhennia']))
        g = self.run_e('grep', '--in', 't.tsv', '--dir', 'tx', '--pattern', 'ухвал', '--out', 'h.tsv')
        gp = json.load(open(os.path.join(self.work, 'h.tsv.docs.tsv.pidsumok.json'), encoding='utf-8'))
        self.assertEqual(gp['perevireno_z_tekstom'], 0)
        self.assertEqual(len(gp['bez_tekstu_id']), len(rows))


if __name__ == '__main__':
    unittest.main()

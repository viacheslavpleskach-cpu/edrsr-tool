"""Офлайн-тести покажчика ЄРДР: erdr_indeks.py (розбір, файли року, дорахунок, перевірка, локальна публікація)
і edrsr.py erdr без --in (пошук у покажчику за --nomer і --case, імовірні описки).

Автор: В'ячеслав Плескач. Запуск: python3 -m unittest discover -s tests -v (потрібен duckdb). Без мережі.
"""
import csv, importlib.util, json, os, shutil, subprocess, sys, tempfile, types, unittest

KORIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(KORIN, 'edrsr.py')
spec = importlib.util.spec_from_file_location('erdr_indeks', os.path.join(KORIN, 'erdr_indeks.py'))
X = importlib.util.module_from_spec(spec)
spec.loader.exec_module(X)

N1, N2, NM = '12024000000001589', '42023000000000249', '52022000000000280'


def doc(doc_id, sprava, data, sud='4910', status='1'):
    return {'doc_id': str(doc_id), 'cause_num': sprava, 'court_code': sud, 'court_name': f'Суд {sud}',
            'adjudication_date': data, 'judgment_code': '5', 'judgment_form': 'Ухвала', 'judge': 'Суддя',
            'status': status, 'doc_url': '' if status == '0' else f'https://od.reyestr.court.gov.ua/files/{doc_id}.rtf',
            'date_publ': data}


TEKSTY = {
    '1': f'У Х В А Л А ... у кримінальному провадженні № {N1} ВСТАНОВИВ: ... ПОСТАНОВИВ: задовольнити',
    '2': f'Справа. ВСТАНОВИВ: досудове розслідування № {N1}; провадження № 423023000000000249 (описка). УХВАЛИВ: ...',
    '3': f'провадження № {N2} і № {NM}',
}


class RozbirTests(unittest.TestCase):
    def test_rozbir(self):
        n, o = X.rozbir(TEKSTY['1'])
        self.assertEqual(n, {N1: 'shapka'})
        n, o = X.rozbir(TEKSTY['2'])
        self.assertEqual(n, {N1: 'motyvuvalna'})
        self.assertEqual(o, ['423023000000000249'])
        t = 'ВСТАНОВИВ: ... УХВАЛИВ: зобов\'язати внести відомості до ЄРДР за № 12025000000000001'
        self.assertEqual(X.rozbir(t)[0], {'12025000000000001': 'rezoliutyvna'})


class Povtor404Tests(unittest.TestCase):
    """1.1.0: файли, яких немає на сервері (404, tekst -2), щоденний дорахунок не повторює — лише в день повтору."""
    def test_potribni_zminy(self):
        rows = [doc(1, 'a', '2025-01-01'), doc(2, 'b', '2025-01-01'), doc(3, 'c', '2025-01-01'),
                doc(4, 'd', '2025-01-01'), doc(5, 'e', '2025-01-01', status='0')]
        # 1.3.0: відомі — словники з відбитком метаданих (незмінні метадані: відбиток рядка вибірки)
        v = lambda r, st, tx: {'status': st, 'tekst': tx, 'rik': 2025, 'vidbytok': X.vidbytok(dict(r, status=st)),
                               'k': X.E.case_key(r['cause_num']), 'data': '2025-01-01', 'sha': None}
        vidomi = {'1': v(rows[0], '1', 1), '2': v(rows[1], '1', 0), '3': v(rows[2], '1', -2), '5': v(rows[4], '1', 1)}
        self.assertEqual([r['doc_id'] for r in X.potribni_zminy(rows, vidomi, False)[0]], ['2', '4', '5'])
        self.assertEqual([r['doc_id'] for r in X.potribni_zminy(rows, vidomi, True)[0]], ['2', '3', '4', '5'])

    def test_404_u_rozbori(self):
        z = X.Zbir(1)
        z.tekst = lambda url: (None, 'HTTP 404') if url.endswith('/1.rtf') else (None, 'timed out')
        res = z.obrobyty([doc(1, 'a', '2025-01-01'), doc(2, 'b', '2025-01-01')])
        self.assertEqual(res['1'][0], -2)
        self.assertEqual(res['2'][0], 0)
        _, _, dok = X.ryadky([doc(1, 'a', '2025-01-01')], res)
        self.assertEqual(dok[0][6], -2)


class IndeksTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='erdr_ix_')
        self.ix = os.path.join(self.d, 'ix')
        os.makedirs(self.ix)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def zapys(self, rows, res, stari=False):
        import duckdb
        con = duckdb.connect()
        for rik in sorted({X.rik_doc(r) for r in rows}):
            rr = [r for r in rows if X.rik_doc(r) == rik]
            pary, opysky, dok = X.ryadky(rr, res)
            for nazva, kol, data in (('pary', X.PARY_KOL, pary), ('opysky', X.OPYSKY_KOL, opysky), ('dok', X.DOK_KOL, dok)):
                f = os.path.join(self.d, nazva + '.tsv')
                X.zapys_tsv(f, kol, data)
                st = os.path.join(self.ix, f'{nazva}_{rik}.parquet') if stari else None
                X.zapys_roku(con, self.ix, nazva, rik, kol, f, st, [r['doc_id'] for r in rr] if stari else None)
        return X.opys(self.ix, '4910,2606', {}, 'test')

    def res(self, ids):
        return {i: (1, *X.rozbir(TEKSTY[i])) for i in ids}

    def perevir(self):
        X.cmd_perevir(types.SimpleNamespace(dir=self.ix, sha=True))

    def test_zbir_dorakhunok_poshuk(self):
        rows = [doc(1, '991/1/24', '2024-03-01'), doc(2, '757/2/25-к', '2025-02-01', '2606'),
                doc(4, '991/4/25', '2025-05-01', status='0')]
        ch = self.zapys(rows, self.res(['1', '2']))
        self.assertEqual(ch['roky'], [2024, 2025])
        self.assertEqual(ch['kilkist']['2025']['vylucheno'], 1)
        self.perevir()
        # дорахунок: новий документ 3 і документ 2 тепер вилучено — його пари мають зникнути, повторів не буває
        rows2 = [doc(3, '991/3/25', '2025-06-01'), doc(2, '757/2/25-к', '2025-02-01', '2606', status='0')]
        ch = self.zapys(rows2, self.res(['3']), stari=True)
        self.perevir()
        self.assertEqual(ch['kilkist']['2025']['dokumentiv'], 3)
        self.assertEqual(ch['kilkist']['2025']['vylucheno'], 2)
        self.assertEqual(ch['kilkist']['2025']['nemaie_failu'], 0)
        # локальна публікація і пошук через edrsr.py
        vyd = os.path.join(self.d, 'vyd')
        X.cmd_publikuj(types.SimpleNamespace(dir=self.ix, repo='test/test', zalyshyty=2, lokalno=vyd, lantsiuh='2026'))
        meta = json.load(open(os.path.join(vyd, X.META), encoding='utf-8'))
        self.assertEqual(meta['lantsiuh'], '2026')
        self.assertEqual(meta['perevireno'], meta['zibrano'])          # 1.2.0: perevireno з публікацією
        # дорахування без змін: vidmitka оновлює лише perevireno
        meta_do = dict(meta)
        meta['perevireno'] = '2000-01-01T00:00'
        json.dump(meta, open(os.path.join(vyd, X.META), 'w', encoding='utf-8'), ensure_ascii=False)
        X.cmd_vidmitka(types.SimpleNamespace(repo='test/test', lokalno=vyd))
        meta2 = json.load(open(os.path.join(vyd, X.META), encoding='utf-8'))
        self.assertGreater(meta2['perevireno'], '2000-01-01T00:00')
        self.assertEqual({k: v for k, v in meta2.items() if k != 'perevireno'},
                         {k: v for k, v in meta_do.items() if k != 'perevireno'})
        env = {**os.environ, 'EDRSR_ERDR': vyd, 'HOME': self.d, 'USERPROFILE': self.d, 'EDRSR_CACHE': os.path.join(self.d, 'kesh')}

        def zapyt(*args):
            r = subprocess.run([sys.executable, '-I', SCRIPT, 'erdr', *args, '--out', 'q.tsv'], cwd=self.d, env=env,
                               capture_output=True, encoding='utf-8', errors='replace', timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(self.d, 'q.tsv'), encoding='utf-8') as f:
                return list(csv.DictReader(f, delimiter='\t')), r.stderr
        q, err = zapyt('--nomer', N1)
        self.assertEqual([x['doc_id'] for x in q], ['1'])           # документ 2 вилучено з доступу
        self.assertEqual(q[0]['pozytsiia'], 'shapka')
        self.assertIn('охоплює лише суди', err)
        q, err = zapyt('--nomer', N2)
        self.assertEqual([x['doc_id'] for x in q], ['3'])
        self.assertFalse(os.path.exists(os.path.join(self.d, 'q.imovirni.tsv')))   # описка — у вилученому документі 2
        q, err = zapyt('--case', '991/3/25')                        # справа → обидва її номери ЄРДР
        self.assertEqual({x['erdr'] for x in q}, {N2, NM})
        q, err = zapyt('--nomer', '99999999999999999')
        self.assertEqual(q, [])

    def test_prychyny_pomylok(self):
        z = X.Zbir(2)
        vidpovidi = {'https://x/1.rtf': (None, 'HTTP 502'), 'https://x/2.rtf': (None, 'HTTP 502'),
                     'https://x/3.rtf': (None, 'timed out'), 'https://x/4.rtf': (TEKSTY['1'], '')}
        z.tekst = lambda url: vidpovidi[url]
        rows = [dict(doc(i, f'991/{i}/24', '2024-03-01'), doc_url=f'https://x/{i}.rtf') for i in (1, 2, 3, 4)]
        zhurnal = []
        stary_log = X.log
        X.log = zhurnal.append
        try:
            res = z.obrobyty(rows)
        finally:
            X.log = stary_log
        self.assertEqual(sorted(k for k, v in res.items() if v[0] == 0), ['1', '2', '3'])
        ryadok = [r for r in zhurnal if r.startswith('Причини помилок')]
        self.assertEqual(len(ryadok), 1)
        self.assertIn('HTTP 502 — 2', ryadok[0])
        self.assertIn('timed out — 1', ryadok[0])

    def test_imovirni(self):
        rows = [doc(1, '991/1/24', '2024-03-01'), doc(2, '991/2/24', '2024-04-01')]
        self.zapys(rows, self.res(['1', '2']))
        vyd = os.path.join(self.d, 'vyd')
        X.cmd_publikuj(types.SimpleNamespace(dir=self.ix, repo='test/test', zalyshyty=2, lokalno=vyd, lantsiuh=''))
        env = {**os.environ, 'EDRSR_ERDR': vyd, 'HOME': self.d, 'USERPROFILE': self.d, 'EDRSR_CACHE': os.path.join(self.d, 'kesh')}
        r = subprocess.run([sys.executable, '-I', SCRIPT, 'erdr', '--nomer', N2, '--out', 'q.tsv'], cwd=self.d, env=env,
                           capture_output=True, encoding='utf-8', errors='replace', timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.d, 'q.imovirni.tsv'), encoding='utf-8') as f:
            im = list(csv.DictReader(f, delimiter='\t'))
        self.assertEqual([(x['nomer_u_teksti'], x['doc_id']) for x in im], [('423023000000000249', '2')])


if __name__ == '__main__':
    unittest.main()

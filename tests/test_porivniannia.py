"""Порівняння двох релізів покажчика ЄРДР: erdr_indeks.py 1.12.0, porivniaty (реєстр пропозицій № 341).
Автор: В'ячеслав Плескач. 23.12.2026. Без мережі. Запуск: python3 -m unittest tests/test_porivniannia.py"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_erdr_indeks as TE                # noqa: E402

X = TE.X
N1, N2, N3 = TE.N1, TE.N2, TE.NM
AKT, ZGH, BEZ = 'provadzhennia_akta', 'zghadka', 'kandydat'


class Porivniannia341(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='erdr341_')

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def reliz(self, nazva, dok):
        """dok: {doc_id: ({номер: тип}, [описки], хеш тексту) або None — вилучено}."""
        import duckdb
        t, con = os.path.join(self.d, nazva), duckdb.connect()
        os.makedirs(t)
        rows = [TE.doc(i, f'991/{i}/24', f'{2024 + i % 2}-03-01', status='1' if v else '0') for i, v in dok.items()]
        res = {str(i): (1, {n: 'shapka' for n in v[0]}, v[1], v[2],
                        {'zviazky': v[0], 'publikatsiia': 'povna', 'prydatnist_motyvy': 'tak'}) for i, v in dok.items() if v}
        for rik in (2024, 2025):
            tab = X.ryadky([r for r in rows if X.rik_doc(r) == rik], res)
            for n, kol, data in zip(('pary', 'opysky', 'dok'), (X.PARY_KOL, X.OPYSKY_KOL, X.DOK_KOL), tab):
                f = os.path.join(self.d, 'r.tsv')
                X.zapys_tsv(f, kol, data)
                X.zapys_roku(con, t, n, rik, kol, f)
        X.opys(t, '4910', {}, 'test')
        return t

    def por(self, do, pislia, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            X.cmd_porivniaty(types.SimpleNamespace(do=do, pislia=pislia, repo='t/t', json=os.path.join(self.d, 'p.json'), **kw))
        with open(os.path.join(self.d, 'p.json'), encoding='utf-8') as f:
            return json.load(f), out.getvalue()

    def test_usi_vydy_zmin(self):
        do = self.reliz('do', {1: ({N1: BEZ, N2: BEZ}, [], 'a'), 2: ({N1: AKT}, [], 'b'), 3: ({N2: AKT}, [], 'c'),
                               4: ({N3: AKT}, ['4202'], 'd'), 5: ({N1: AKT}, [], 'e'), 6: ({N2: AKT}, [], 'f')})
        pi = self.reliz('pi', {1: ({N1: AKT, N2: ZGH}, [], 'a'), 2: None, 3: ({N3: AKT}, [], 'c2'),
                               4: ({}, ['4202', N3], 'd'), 6: ({N2: AKT}, [], 'f'), 7: ({N1: AKT}, [], 'g')})
        r, tekst = self.por(do, pi)
        self.assertEqual((r['dokumentiv'], r['dokumenty_znykly_dodalysia']), ([6, 6], [1, 1]))
        self.assertEqual((r['par'], r['pary_znykly_dodalysia'], r['nomeriv']), ([7, 5], [4, 2], [3, 3]))
        self.assertEqual((r['opysok'], r['opysky_znykly_dodalysia']), ([1, 2], [0, 1]))
        self.assertEqual(r['typy'], {BEZ: [2, 0], AKT: [5, 4], ZGH: [0, 1]})
        self.assertEqual((r['zminy_typu'], r['dokumentiv_zi_zminoiu_typu']), ([[BEZ, AKT, 1], [BEZ, ZGH, 1]], 1))
        self.assertEqual({i: p.split()[0] + ' ' + p.split()[1] for i, _, p in r['znykli_pary_pryklady']},
                         {'2': 'тексту більше', '3': 'текст змінився', '4': 'текст той', '5': 'документа немає'})
        self.assertEqual(sorted(r['chomu_znykly_pary'].values()), [1, 1, 1, 1])
        self.assertEqual(r['zminy_poliv_dokumentiv']['status'], 1)
        for riadok in ('Пар: 7 → 5 (зникло 4, додалося 2)', f'Тип змінено в 1 документах: {BEZ} → {AKT} — 1', f'doc_id 4, № {N3}: текст той самий'):
            self.assertIn(riadok, tekst)

    def test_bez_zmin(self):
        t = self.reliz('do', {1: ({N1: AKT}, [], 'a'), 2: None})
        do = {n: X.sha256(os.path.join(t, n)) for n in os.listdir(t)}
        r, tekst = self.por(t, t)
        self.assertEqual((r['pary_znykly_dodalysia'], r['zminy_typu'], r['chomu_znykly_pary'], r['zminy_poliv_dokumentiv']), ([0, 0], [], {}, {}))
        self.assertIn('не зникали', tekst)
        self.assertEqual({n: X.sha256(os.path.join(t, n)) for n in os.listdir(t)}, do)      # теку не змінено

    def test_staryi_reliz_bez_kolonok(self):
        """Реліз до 1.6.0: типу й хешу немає — «nevidomo», а не помилка."""
        import duckdb
        do, pi = self.reliz('do', {1: ({N1: AKT, N2: AKT}, [], 'a')}), self.reliz('pi', {1: ({N1: AKT}, [], 'a')})
        con = duckdb.connect()
        for f in os.listdir(do):
            zaivi = {'pary': 'zviazok', 'dok_': 'tekst_sha, publikatsiia'}.get(f[:4])
            if zaivi:
                p = os.path.join(do, f)
                con.execute(f"COPY (SELECT * EXCLUDE ({zaivi}) FROM read_parquet('{p}')) TO '{p}.n' (FORMAT parquet)")
                os.replace(p + '.n', p)
        r, _ = self.por(do, pi)
        self.assertEqual((r['typy'], r['zminy_typu']), ({'nevidomo': [2, 0], AKT: [0, 1]}, [['nevidomo', AKT, 1]]))
        self.assertEqual(r['chomu_znykly_pary'], {'невідомо (немає хешу тексту)': 1})

    def test_teh_relizu(self):
        t = self.reliz('do', {1: ({N1: AKT}, [], 'a')})
        zapyty, psuvaty = [], []

        def http_get(url, *_):
            zapyty.append(url)
            n = url.rsplit('/', 1)[1]
            with open(os.path.join(t, n), 'rb') as f:
                return f.read() + (b'x' if n in psuvaty else b'')
        with mock.patch.object(X.E, 'http_get', http_get):
            r, _ = self.por('e-20261222-1817', t)
            self.assertEqual(r['pary_znykly_dodalysia'], [0, 0])
            self.assertTrue(all(u.startswith('https://github.com/t/t/releases/download/e-20261222-1817/') for u in zapyty))
            psuvaty.append('pary_2025.parquet')
            with self.assertRaisesRegex(SystemExit, 'не збігся за sha256'):
                self.por('e-20261222-1817', t)

    def test_nepravylne_dzherelo(self):
        porozhnia = os.path.join(self.d, 'x')
        os.makedirs(porozhnia)
        for dzh, tekst in ((porozhnia, 'немає erdr.json'), (os.path.join(self.d, 'nemaie'), 'Немає такої теки'), ('e-2026', 'Немає такої теки')):
            with self.assertRaisesRegex(SystemExit, tekst):
                self.por(dzh, dzh)
        with mock.patch.object(X.E, 'http_get', side_effect=IOError('HTTP 404')), self.assertRaisesRegex(SystemExit, 'лише два останні'):
            self.por('e-20200101-0000', porozhnia)


if __name__ == '__main__':
    unittest.main()

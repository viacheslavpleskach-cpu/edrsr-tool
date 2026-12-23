"""Повторно не завантажений документ — не зміна покажчика ЄРДР: erdr_indeks.py 1.12.1 (реєстр пропозицій № 347).
Автор: В'ячеслав Плескач. 23.12.2026. Без мережі. Запуск: python3 -m unittest tests/test_povtor_bez_zmin.py"""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_dostrokova_zvirka as TD          # noqa: E402

TE, X, SR, ND = TD.TE, TD.X, TD.SR, TD.ND


class PovtorBezZmin347(unittest.TestCase):
    setUp, tearDown = TD.Dostrokova329.setUp, TD.Dostrokova329.tearDown
    pary, data, ch, zmin = (getattr(TD.Dostrokova329, n) for n in ('pary', 'data', 'ch', 'zmin'))

    def zapusk(self, *a, **kw):
        return TD.Dostrokova329.zapusk(self, *a, prapor=False, **kw)

    def pidhotuvaty(self, pershyi=None, zvirka=SR - dt.timedelta(days=3)):
        """Документ 1 не завантажився (чи 404), документ 2 — з текстом; звірка минулої неділі вже була."""
        self.r = [TE.doc(1, '991/1/24', '2024-03-01'), TE.doc(2, '991/2/25', '2025-03-01')]
        self.u = [r['doc_url'] for r in self.r]
        self.t = {self.u[0]: pershyi, self.u[1]: TD.INSHA}
        self.zapusk(zvirka - dt.timedelta(days=2), self.r, self.t, 'zbir')
        d = self.zapusk(zvirka, self.r, self.t)
        self.zavantazheno.clear()
        return d

    def test_znovu_ne_zavantazhyvsia(self):
        do = self.pidhotuvaty()
        d = self.zapusk(SR, self.r, self.t)
        self.assertEqual(self.zavantazheno, [self.u[0]])                           # спробу зроблено
        self.assertEqual((self.zmin(d), self.ch(d)['zmin']), ('0', 0))             # але це не зміна
        self.assertEqual((self.data(d, 1), self.pary(d)), (self.data(do, 1), self.pary(do)))
        self.zavantazheno.clear()
        self.zapusk(SR + dt.timedelta(days=1), self.r, self.t)                     # і наступного дня — знову спроба
        self.assertEqual(self.zavantazheno, [self.u[0]])

    def test_zavantazhyvsia(self):
        self.pidhotuvaty()
        d = self.zapusk(SR, self.r, {self.u[0]: TD.Z})
        self.assertEqual((self.zmin(d), self.pary(d)[0]), ('1', ('1', TE.N1, 'provadzhennia_akta')))

    def test_teper_404(self):
        self.pidhotuvaty()                                                         # «не завантажився» → «файлу немає» — зміна
        d = self.zapusk(SR, self.r, {self.u[0]: '404'})
        self.assertEqual((self.zmin(d), self.data(d, 1)[1]), ('1', -2))

    def test_zmina_metadanykh(self):
        self.pidhotuvaty()
        d = self.zapusk(SR, [dict(self.r[0], cause_num='991/9/24'), self.r[1]], self.t)
        self.assertEqual(self.zmin(d), '1')
        import duckdb
        self.assertEqual(duckdb.connect().execute(f"SELECT k FROM read_parquet('{d}/dok_2024.parquet')").fetchall(),
                         [(X.E.case_key('991/9/24'),)])

    def test_novyi_nevdalyi_dokument(self):
        self.pidhotuvaty()                                                         # новий документ — зміна, хоч і без тексту
        r3 = TE.doc(3, '991/3/25', '2025-04-01')
        d = self.zapusk(SR, self.r + [r3], {**self.t, r3['doc_url']: None})
        self.assertEqual((self.zmin(d), self.data(d, 3)[1]), ('1', 0))

    def test_nedilia_bez_zmin_zberihaie_datu(self):
        """404 повторено в неділю, змін немає: реліз потрібен заради дати звірки, а в понеділок звірка не повторюється."""
        for i in range(20, 40):                                                    # номер поза групою тижня — звіряти нічого
            if i % X.ZVIRKA_CHASTKA != X.tyzhden_zvirky(ND) % X.ZVIRKA_CHASTKA:
                break
        r = [TE.doc(i, '991/1/24', '2024-03-01'), TE.doc(i + 13, '991/2/25', '2025-03-01')]
        t = {r[0]['doc_url']: '404', r[1]['doc_url']: TD.INSHA}
        self.zapusk(ND - dt.timedelta(days=9), r, t, 'zbir')
        self.zapusk(ND - dt.timedelta(days=7), r, t)
        self.zavantazheno.clear()
        d = self.zapusk(ND, r, t)
        self.assertEqual(self.zavantazheno, [r[0]['doc_url']])                     # 404 повторено
        c = self.ch(d)
        self.assertEqual((c['zmin'], self.zmin(d), c['zvirka_vmistu']['ostannia']), (0, '1', ND.isoformat()))
        d = self.zapusk(ND + dt.timedelta(days=1), r, t)
        self.assertEqual((self.zavantazheno, self.zmin(d)), ([r[0]['doc_url']], '0'))


if __name__ == '__main__':
    unittest.main()

"""Звірка вмісту покажчика ЄРДР за датою документа (erdr_indeks.py 1.10.0; аудит ЄДРСР № 9 і 37, реєстр пропозицій
№ 328) і описки з роком до 2012 (№ 329). Автор: В'ячеслав Плескач. 22.12.2026. Без мережі.
Запуск: python3 -m unittest tests/test_zvirka_hrup.py"""
import datetime as dt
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
ND = dt.date(2027, 1, 10)                    # неділя; тиждень із понеділка 04.01.2027


def ch(d):
    with open(os.path.join(d, 'erdr.json'), encoding='utf-8') as f:
        return json.load(f)


class Rozklad37(unittest.TestCase):
    def test_nedilia_raz_i_nadoluzhennia(self):
        T = X.tyzhden_do_zvirky
        t = X.tyzhden_zvirky(ND)
        self.assertEqual(T(ND, '2027-01-03'), t)                                   # неділя, звірки ще не було
        self.assertIsNone(T(ND, '2027-01-10'))                                     # другий запуск у ту саму неділю
        for i in range(1, 7):                                                      # неділю пропущено — будь-який день тижня
            self.assertEqual(T(ND + dt.timedelta(days=i), '2027-01-03'), t, i)
            self.assertIsNone(T(ND + dt.timedelta(days=i), '2027-01-10'), i)
        self.assertIsNone(T(ND + dt.timedelta(days=1), '2027-01-11'))              # надолужено в понеділок
        self.assertEqual(T(ND + dt.timedelta(days=7), '2027-01-11'), t + 1)        # наступна неділя — наступна група
        self.assertIsNone(T(ND + dt.timedelta(days=1), None))                      # перший раз — лише в неділю
        self.assertEqual(T(ND, None), t)
        self.assertEqual(T(ND, '2027-01-10', prymusovo=True), t)

    def test_cherha_za_datoiu(self):
        t = X.tyzhden_zvirky(ND)
        g = t % 13
        d = lambda n: (ND - dt.timedelta(days=n)).isoformat()                      # noqa: E731
        v = {str(1300 + g): d(7), str(1313 + g): d(6), str(1300 + (g + 1) % 13): d(91), str(1313 + (g + 1) % 13): d(92),
             str(1326 + (g + 2) % 13): ''}
        vid = {i: {'tekst': 1, 'pereviryv': p} for i, p in v.items()}
        vid['99'] = {'tekst': -2, 'pereviryv': ''}
        ch_, vidkl = X.cherha_zvirky(list(vid) + ['777'], vid, t, ND)
        self.assertEqual(ch_, {str(1300 + g), str(1313 + (g + 1) % 13), str(1326 + (g + 2) % 13)})
        self.assertEqual(vidkl, 0)
        ch_, vidkl = X.cherha_zvirky(list(vid), vid, t, ND, mezha=2)               # межа: найдавніші — першими
        self.assertEqual((ch_, vidkl), ({str(1313 + (g + 1) % 13), str(1326 + (g + 2) % 13)}, 1))
        self.assertIn(str(1313 + g), X.cherha_zvirky(list(vid), vid, t, ND, prymusovo=True)[0])


class Dorakhunok37(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='erdr37_')
        self.n, self.zavantazheno = 0, []

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def zapusk(self, den, rows, teksty, rezhym='dorakhunok'):
        self.n += 1
        out = os.path.join(self.d, f'ix{self.n}')

        def tekst(_, url):
            self.zavantazheno.append(url)
            t = teksty[url]
            return (None, 'обрив') if t is None else (t + ' ' + 'Текст ухвали суду у кримінальному провадженні. ' * 8, '')
        a = types.SimpleNamespace(out=out, baza=os.path.join(self.d, f'ix{self.n - 1}') if self.n > 1 else 'none',
                                  repo='t/t', sudy='4910', threads=2, limit=None, roky='2024-2025',
                                  povtoryty_404=False, zvirka_vmistu=False)
        with mock.patch.object(X, 'vybirka', lambda roky, sudy, tmp: (rows, {})), \
                mock.patch.object(X.Zbir, 'tekst', tekst), \
                mock.patch.object(X.E, 'kyiv_now', lambda: dt.datetime(den.year, den.month, den.day, 10, 0)):
            (X.cmd_zbir if rezhym == 'zbir' else X.cmd_dorakhunok)(a)
        return out

    def nomery(self, d):
        import duckdb
        return [r[0] for r in duckdb.connect().execute(f"SELECT erdr FROM read_parquet('{d}/pary_*.parquet') ORDER BY 1").fetchall()]

    def pidhotuvaty(self):
        g = X.tyzhden_zvirky(ND) % 13
        u = f'https://x/{1300 + g}.rtf'
        r = dict(TE.doc(1300 + g, '991/1/24', '2024-03-01'), doc_url=u)
        self.zapusk(ND - dt.timedelta(days=20), [r], {u: f'провадження № {TE.N1}'}, 'zbir')
        self.zapusk(ND - dt.timedelta(days=7), [r], {u: f'провадження № {TE.N1}'})   # попередня неділя — інша група
        self.zavantazheno.clear()
        return r, u, str(g)

    def test_propushchena_nedilia_i_druhyi_zapusk(self):
        r, u, g = self.pidhotuvaty()
        nove = {u: f'провадження № {TE.N2}'}
        d = self.zapusk(ND + dt.timedelta(days=1), [r], nove)                      # неділю пропущено — понеділок
        self.assertEqual(self.nomery(d), [TE.N2])
        z = ch(d)['zvirka_vmistu']
        self.assertEqual((z['zaplanovano'], z['perevireno'], z['zmineno_vmist'], z['ostannia']), (1, 1, 1, '2027-01-11'))
        self.assertEqual(z['hrupy'], {g: {'dokumentiv': 1, 'naidavnisha': '2027-01-11', 'bez_daty': 0}})
        self.assertEqual((z['naidavnisha'], z['prostrocheno']), ('2027-01-11', 0))
        self.zapusk(ND + dt.timedelta(days=1), [r], nove)                          # другий запуск — без завантажень
        self.zapusk(ND + dt.timedelta(days=2), [r], nove)
        self.assertEqual(self.zavantazheno, [u])

    def test_nevdale_zavantazhennia_ne_vtrachaie_par(self):
        r, u, _ = self.pidhotuvaty()
        d = self.zapusk(ND, [r], {u: None})
        self.assertEqual(self.nomery(d), [TE.N1])                                  # раніше — пар немає до наступного дня
        z = ch(d)['zvirka_vmistu']
        self.assertEqual((z['zaplanovano'], z['ne_pidtverdzheno'], z['perevireno']), (1, 1, 0))
        self.assertEqual(z['naidavnisha'], (ND - dt.timedelta(days=20)).isoformat())   # дата звірки не оновлена
        X.cmd_perevir(types.SimpleNamespace(dir=d, sha=True))

    def test_nevdale_zi_zminenym_nomerom_spravy(self):
        r, u, _ = self.pidhotuvaty()                                               # зміна метаданих — старі пари не лишати
        d = self.zapusk(ND, [dict(r, cause_num='991/9/24')], {u: None})
        self.assertEqual(self.nomery(d), [])


class Opysky329(unittest.TestCase):
    N = '12010150310000288'

    def opysky(self, t):
        t = 'Ухвала\n' + t + ' ' + 'слово ' * 80
        n, o = X.rozbir(t, '2023-05-08')
        n, o, _ = X.oznaky(t, '2023-05-08', n, o)
        return n, o

    def test_rik_do_2012_v_mnozhyni(self):
        for pered in ('матеріалів кримінальних проваджень №', 'у кримінальному провадженні №', 'до ЄРДР за номером',
                      'в рамках кп №', 'об’єднаних кримінальних проваджень № 12021150000000317, №'):
            n, o = self.opysky(f'{pered} {self.N} та')
            self.assertEqual((self.N in n, o), (False, [self.N]), pered)

    def test_bez_kontekstu_erdr_ne_opyska(self):
        self.assertEqual(self.opysky(f'принтер, серійний номер {self.N}'), ({}, []))


if __name__ == '__main__':
    unittest.main()

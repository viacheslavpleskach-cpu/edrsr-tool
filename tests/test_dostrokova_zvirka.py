"""Дострокова звірка зв'язків «не підтверджено» покажчика ЄРДР: erdr_indeks.py 1.11.0, dorakhunok
--pereglianuty-nepidtverdzheni (реєстр пропозицій № 329). Автор: В'ячеслав Плескач. 23.12.2026. Без мережі.
Запуск: python3 -m unittest tests/test_dostrokova_zvirka.py"""
import contextlib
import datetime as dt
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
SR = dt.date(2027, 1, 13)                    # середа
ND = dt.date(2027, 1, 17)                    # неділя
BEZ = f'Ухвала суду. Матеріали за номером {TE.N1} долучено.'              # номер без контексту ЄРДР → kandydat
Z = f'Ухвала суду у кримінальному провадженні № {TE.N1}.'                 # той самий номер із контекстом
INSHA = f'Ухвала суду у кримінальному провадженні № {TE.N2}.'
HVIST = ' ' + 'Суд розглянув подані документи та заслухав учасників. ' * 8


class Dostrokova329(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='erdr329_')
        self.n, self.zavantazheno = 0, []

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def zapusk(self, den, rows, teksty, rezhym='dorakhunok', prapor=True, limit=None):
        """teksty: url → текст; None — обрив; '404' — файлу немає."""
        self.n += 1
        out = os.path.join(self.d, f'ix{self.n}')

        def tekst(_, url):
            self.zavantazheno.append(url)
            t = teksty[url]
            return (None, 'обрив') if t is None else (None, 'HTTP 404') if t == '404' else (t + HVIST, '')
        a = types.SimpleNamespace(out=out, baza=os.path.join(self.d, f'ix{self.n - 1}') if self.n > 1 else 'none',
                                  repo='t/t', sudy='4910', threads=2, limit=limit, roky='2024-2025',
                                  povtoryty_404=False, zvirka_vmistu=False)
        if prapor is not None:
            a.pereglianuty_nepidtverdzheni = prapor
        with mock.patch.object(X, 'vybirka', lambda roky, sudy, tmp: (rows, {})), \
                mock.patch.object(X.Zbir, 'tekst', tekst), contextlib.redirect_stderr(io.StringIO()), \
                mock.patch.object(X.E, 'kyiv_now', lambda: dt.datetime(den.year, den.month, den.day, 10, 0)):
            (X.cmd_zbir if rezhym == 'zbir' else X.cmd_dorakhunok)(a)
            X.cmd_perevir(types.SimpleNamespace(dir=out, sha=True))
        return out

    def pary(self, d):
        import duckdb
        return duckdb.connect().execute(f"SELECT CAST(doc_id AS VARCHAR), erdr, zviazok FROM read_parquet('{d}/pary_*.parquet') "
                                        f"ORDER BY 1, 2").fetchall()

    def data(self, d, doc_id):
        import duckdb
        return duckdb.connect().execute(f"SELECT CAST(vmist_pereviryv AS VARCHAR), tekst FROM read_parquet('{d}/dok_*.parquet') "
                                        f"WHERE doc_id = {doc_id}").fetchone()

    def ch(self, d):
        with open(os.path.join(d, 'erdr.json'), encoding='utf-8') as f:
            return json.load(f)

    def zmin(self, d):
        with open(os.path.join(d, '.zmin')) as f:
            return f.read()

    def pidhotuvaty(self):
        """Покажчик: 1 — без контексту, 2 — з контекстом; далі минула неділя зі звіркою (ostannia є)."""
        self.r = [TE.doc(1, '991/1/24', '2024-03-01'), TE.doc(2, '991/2/25', '2025-03-01')]
        self.u = [r['doc_url'] for r in self.r]
        t = {self.u[0]: BEZ, self.u[1]: INSHA}
        self.zapusk(SR - dt.timedelta(days=5), self.r, t, 'zbir')
        d = self.zapusk(SR - dt.timedelta(days=3), self.r, t, prapor=False)
        self.assertEqual(self.pary(d), [('1', TE.N1, 'kandydat'), ('2', TE.N2, 'provadzhennia_akta')])
        self.zavantazheno.clear()
        return d

    def test_typ_onovleno_lyshe_u_nepidtverdzhenykh(self):
        do = self.pidhotuvaty()
        d = self.zapusk(SR, self.r, {self.u[0]: Z, self.u[1]: None})
        self.assertEqual(self.zavantazheno, [self.u[0]])                           # документ 2 не чіпали
        self.assertEqual(self.pary(d), [('1', TE.N1, 'provadzhennia_akta'), ('2', TE.N2, 'provadzhennia_akta')])
        self.assertEqual(self.ch(d)['prychyny_zmin'], {X.PRYCHYNA_NEPIDTV: 1})
        self.assertEqual((self.zmin(d), self.data(d, 1)[0], self.data(d, 2)), ('1', '2027-01-13', self.data(do, 2)))

    def test_polia_shchotyzhnevoi_ne_zmineno(self):
        do = self.ch(self.pidhotuvaty())['zvirka_vmistu']
        pislia = self.ch(self.zapusk(SR, self.r, {self.u[0]: Z}))['zvirka_vmistu']
        self.assertEqual(do['ostannia'], '2027-01-10')
        hr = ('hrupy', 'naidavnisha', 'prostrocheno')                              # дати документів — за фактом звірки
        self.assertEqual({k: v for k, v in pislia.items() if k not in hr}, {k: v for k, v in do.items() if k not in hr})

    def test_bez_praporu_nichoho(self):
        self.pidhotuvaty()
        for prapor in (False, None):                                               # None — старий виклик без поля
            d = self.zapusk(SR, self.r, {}, prapor=prapor)
            self.assertEqual((self.zavantazheno, self.zmin(d), self.ch(d)['prychyny_zmin']), ([], '0', {}))

    def test_ne_zavantazhyvsia_pary_lyshaiutsia(self):
        do = self.pidhotuvaty()
        d = self.zapusk(SR, self.r, {self.u[0]: None})
        self.assertEqual((self.pary(d), self.data(d, 1), self.zmin(d)), (self.pary(do), self.data(do, 1), '0'))
        d = self.zapusk(SR, self.r, {self.u[0]: Z})                                # повторний запуск підбирає його знову
        self.assertEqual(self.pary(d)[0], ('1', TE.N1, 'provadzhennia_akta'))

    def test_nevdale_zi_zminenymy_metadanymy(self):
        self.pidhotuvaty()                                                         # зміна номера справи — старі пари не лишати
        d = self.zapusk(SR, [dict(self.r[0], cause_num='991/9/24'), self.r[1]], {self.u[0]: None})
        self.assertEqual([p[0] for p in self.pary(d)], ['2'])
        self.assertNotIn(X.PRYCHYNA_NEPIDTV, self.ch(d)['prychyny_zmin'])

    def test_failu_vzhe_nemaie(self):
        self.pidhotuvaty()                                                         # 404 — зміна в реєстрі, як у щотижневій звірці
        d = self.zapusk(SR, self.r, {self.u[0]: '404'})
        self.assertEqual(([p[0] for p in self.pary(d)], self.data(d, 1)[1]), (['2'], -2))

    def test_vylucheno_z_dostupu(self):
        self.pidhotuvaty()
        d = self.zapusk(SR, [dict(self.r[0], status='0', doc_url=''), self.r[1]], {})
        self.assertEqual((self.zavantazheno, self.ch(d)['prychyny_zmin']), ([], {'змінено статус': 1}))

    def test_bez_kontekstu_lyshaietsia_nepidtverdzhenym(self):
        do = self.pidhotuvaty()
        d = self.zapusk(SR, self.r, {self.u[0]: BEZ})
        self.assertEqual((self.pary(d), self.data(d, 1)[0]), (self.pary(do), '2027-01-13'))

    def test_razom_iz_shchotyzhnevoiu(self):
        """Неділя: документ у групі тижня лічиться у щотижневій звірці, решта — у достроковій; лічильники не змішуються."""
        g = X.tyzhden_zvirky(ND) % X.ZVIRKA_CHASTKA
        r = [TE.doc(1300 + g, '991/1/24', '2024-03-01'), TE.doc(1300 + (g + 1) % 13, '991/2/24', '2024-03-02')]
        u = [x['doc_url'] for x in r]
        self.zapusk(ND - dt.timedelta(days=20), r, {i: BEZ for i in u}, 'zbir')
        self.zapusk(ND - dt.timedelta(days=7), r, {i: BEZ for i in u}, prapor=False)
        c = self.ch(self.zapusk(ND, r, {u[0]: Z, u[1]: None}))
        self.assertEqual(c['prychyny_zmin'], {'щотижнева звірка вмісту': 1, X.PRYCHYNA_NEPIDTV: 1})
        z = c['zvirka_vmistu']
        self.assertEqual((z['ostannia'], z['hrupa'], z['zaplanovano'], z['perevireno'], z['ne_pidtverdzheno'], z['vidkladeno']),
                         (ND.isoformat(), g, 1, 1, 0, 0))

    def test_stari_pary_bez_typu(self):
        """Реліз до 1.6.0: колонки zviazok немає — нічого не додається й помилки немає."""
        import duckdb
        con = duckdb.connect()
        con.execute(f"COPY (SELECT 1 AS doc_id, '{TE.N1}' AS erdr) TO '{self.d}/pary_2024.parquet' (FORMAT parquet)")
        self.assertEqual(X.nepidtverdzheni(con, self.d), (set(), 0))

    def test_komandnyi_riadok(self):
        for dod, ochik in ((['--pereglianuty-nepidtverdzheni'], True), ([], False)):
            with mock.patch.object(X, 'cmd_dorakhunok') as c, mock.patch.object(X.E, 'utf8_streams'), \
                    mock.patch.object(sys, 'argv', ['erdr_indeks.py', 'dorakhunok', '--out', 'x', *dod]):
                X.main()
            self.assertIs(c.call_args[0][0].pereglianuty_nepidtverdzheni, ochik)


if __name__ == '__main__':
    unittest.main()

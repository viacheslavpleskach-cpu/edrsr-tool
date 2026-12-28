"""edrsr.py 4.12.0 (реєстр пропозицій № 556): zatrymka з --judge — кілька порогів і чернетка абзацу для висновку.

Автор: В'ячеслав Плескач. 28.12.2026. Без мережі; справи й особи вигадані.
"""
import contextlib
import io
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_edrsr as T  # noqa: E402
import test_vydacha as V  # noqa: E402
import test_zatrymka_sudu as S  # noqa: E402

E = V.E
SUDDIA, INSHA = "Вигадько С. В.", "Інакша О. П."
RYADKY = {2026: [S.d(140000001 + i, "2026-02-02", nad, sud) for i, (nad, sud) in enumerate([
    ("2026-02-02", SUDDIA), ("2026-02-03", SUDDIA), ("2026-02-12", SUDDIA), ("2026-02-13", SUDDIA), ("2026-03-05", SUDDIA), ("2026-05-14", SUDDIA),
    ("2026-02-03", INSHA), ("2026-02-04", INSHA)])]}      # дні судді: 0, 1, 10, 11, 31, 101; інша — 1, 2
NEPOVNYI = {2026: RYADKY[2026] + [S.d(140000050, "2026-02-02", "2026-02-02", "Вигадько С.")]}


class TestFunktsii(unittest.TestCase):
    def test_porohy(self):
        self.assertEqual(E.rozibraty_porohy("30, 1,30,10"), [1, 10, 30])
        for z in ("", ",", "10;30", "-1", "10,x", "1.5"):
            with self.assertRaises(SystemExit, msg=z):
                E.rozibraty_porohy(z)

    def test_lichba(self):
        self.assertEqual(E.lichba_porohiv([0, 1, 10, 11, None], [1, 10]),
                         [{"porih": 1, "kilkist": 2, "chastka": 50.0}, {"porih": 10, "kilkist": 1, "chastka": 25.0}])
        self.assertEqual(E.lichba_porohiv([], [1]), [{"porih": 1, "kilkist": 0, "chastka": None}])

    def test_dni(self):
        for n, s in ((0, "0 днів"), (1, "один день"), (2, "два дні"), (5, "п’ять днів"), (10, "10 днів"), (11, "11 днів"), (12, "12 днів"), (21, "21 день"), (22, "22 дні"),
                     (111, "111 днів"), (14.0, "14 днів"), (13.5, "13,5 дня")):
            self.assertEqual(E._slovo_dniv(n), s)

    def test_abzats(self):
        t = E.abzats_zatrymky([{"_z": 0}] * 199 + [{"_z": 31}], [{"_z": 2}] * 15660, 30, [1, 30, 60], "2026-01-01", "2026-11-10", "усіх видів і форм")
        self.assertIn("внесено 200 судових рішень судді [ПІБ] (усіх видів і форм), ухвалених з 01.01.2026 до 10.11.2026", t)
        self.assertIn("надійшло 199 з них (близько 100 %), через понад 30 днів – 1 (близько 0,5 %), через понад 60 днів – 0.", t)
        self.assertIn("внесено 15 660 судових рішень інших суддів цього суду: через понад 30 днів – 0, медіанний проміжок – два дні.", t)
        for n, s in ((1, "1 судове рішення судді [ПІБ] (усіх видів і форм), ухвалене з"), (2972, "2972 судові рішення судді [ПІБ] (усіх видів і форм), ухвалені з"),
                     (11, "11 судових рішень судді [ПІБ] (усіх видів і форм), ухвалених з")):
            self.assertIn(s, E.abzats_zatrymky([{"_z": 3}] * n, [], 30, [30], "2026-01-01", "2026-01-31", "усіх видів і форм"))
        self.assertNotIn("інших суддів", E.abzats_zatrymky([{"_z": 3}], [], 30, [30], "2026-01-01", "2026-01-31", "усіх видів і форм"))


class Osnova(T.Base):
    RYADKY = RYADKY

    @classmethod
    def setUpClass(cls):
        with mock.patch.object(T, "DOCS", cls.RYADKY), mock.patch.dict(T.DICTS, V.DOVIDNYKY):
            super().setUpClass()

    def pusk(self, *dod, suddia=SUDDIA):
        import datetime as dt
        m, out = V.modul(self.cache), os.path.join(self.work, "z")
        m.kyiv_now, m.this_year = lambda: dt.datetime(2026, 12, 24, 12), lambda: 2026
        with mock.patch.object(sys, "argv", ["edrsr.py", "zatrymka", "--years", "2026", "--court", "2606", *(["--judge", suddia] if suddia else []),
                                             "--min-dok", "1", "--local", self.local, "--out", out, *dod]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.main()
        with open(out + ".tsv.pidsumok.json", encoding="utf-8") as f:
            return m, json.load(f), out


class TestPusk(Osnova):
    def test_typovi(self):
        import openpyxl
        _, p, out = self.pusk()
        self.assertEqual([(x["porih"], x["kilkist"]) for x in p["porohy"]["suddia"]], [(1, 4), (10, 3), (30, 2), (60, 1), (100, 1)])
        self.assertEqual([x["kilkist"] for x in p["porohy"]["inshi"]], [1, 0, 0, 0, 0])
        self.assertEqual(p["suddia"]["chastka_ponad_porih"], 33.3)                 # наявний показник не змінився
        ws = list(openpyxl.load_workbook(out + ".xlsx")["Пороги"].iter_rows(values_only=True))
        self.assertEqual(ws[1], ("усі", "усі", 1, 4, 66.67, 1, 50))
        vydy = [r for r in ws[1:] if r[0] != "усі"]
        for porih, k in ((1, 4), (30, 2)):                                          # сума за видами = усього
            self.assertEqual(sum(r[3] for r in vydy if r[2] == porih), k)
        with open(out + ".abzats.txt", encoding="utf-8") as f:
            t = f.read()
        self.assertIn("6 судових рішень судді [ПІБ] (усіх видів і форм)", t)
        self.assertIn("надійшло 2 з них (близько 33 %), через понад 30 днів – 2 (близько 33 %), через понад 60 днів – 1, через понад 100 днів – 1.", t)
        self.assertIn("до яких відкрито загальний доступ. Не пізніше", t)
        self.assertIn("ПЕРЕД ВИКОРИСТАННЯМ", t)
        self.assertNotIn("Вигадько", t)

    def test_svoi_porohy_i_period(self):
        _, p, out = self.pusk("--porohy", "5,10", "--porih", "10", "--from", "2026-01-01", "--to", "2026-11-10", "--form", "5", "--include-removed")
        self.assertEqual([x["porih"] for x in p["porohy"]["suddia"]], [5, 10])
        with open(out + ".abzats.txt", encoding="utf-8") as f:
            t = f.read()
        self.assertIn("ухвалених з 01.01.2026 до 10.11.2026", t)
        self.assertIn("(форми: ухвала)", t)
        self.assertIn("(зокрема документи без загального доступу). Не пізніше", t)
        self.assertNotIn("відкрито загальний доступ", t)

    def test_bez_suddi(self):
        with self.assertRaises(SystemExit) as c:
            self.pusk("--porohy", "5", suddia=None)
        self.assertIn("--judge", str(c.exception))


class TestNeodnoznachna(Osnova):
    RYADKY = NEPOVNYI

    def test_abzatsu_nemaie(self):
        """Особу не встановлено однозначно — чернетки немає, а старий файл попереднього запуску прибрано."""
        with open(os.path.join(self.work, "z.abzats.txt"), "w", encoding="utf-8") as f:
            f.write("старий")
        m, p, out = self.pusk()
        self.assertIsNone(p["abzats"])
        self.assertFalse(os.path.exists(out + ".abzats.txt"))
        self.assertTrue(any("чернетку абзацу" in u for u in m.UVAGA), m.UVAGA)


if __name__ == "__main__":
    unittest.main()

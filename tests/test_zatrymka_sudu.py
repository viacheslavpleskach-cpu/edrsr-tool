"""edrsr.py 4.11.0 (реєстр пропозицій № 413): zatrymka без --judge — показники суду загалом за періодами, без суддів.

Автор: В'ячеслав Плескач. 25.12.2026. Без мережі; справи й особи вигадані.
"""
import contextlib
import csv
import datetime as dt
import io
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_edrsr as T  # noqa: E402
import test_vydacha as V  # noqa: E402

E, dok, modul = V.E, V.dok, V.modul


def d(i, ukhval, nadiishov, suddia="Вигадько С.В.", **k):
    return dok(i, adjudication_date=ukhval + " 00:00:00+02", receipt_date=nadiishov + " 00:00:00+02",
               date_publ=nadiishov + " 00:00:00+02", judge=suddia, cause_num=f"757/{i % 1000}/26", **k)


RYADKY = {2026: [
    d(140000001, "2026-02-02", "2026-02-02"),                       # I півріччя: 0, 1, 40
    d(140000002, "2026-03-02", "2026-03-03", "Інакша О.П."),
    d(140000003, "2026-06-30", "2026-08-09"),
    d(140000004, "2026-07-01", "2026-07-02"),                       # II півріччя: 1, 6
    d(140000005, "2026-12-01", "2026-12-07", "Інакша О.П."),
    d(140000006, "2026-12-10", "2026-12-09")]}                      # надходження раніше ухвалення — не враховується


class TestPeriody(unittest.TestCase):
    def test_nazvy_i_kintsi(self):
        for data, krok, nazva, kinets in (("2026-06-30", "pivrichchia", "2026 I", "2026-06-30"), ("2026-07-01", "pivrichchia", "2026 II", "2026-12-31"),
                                          ("2026-12-31", "misiats", "2026-12", "2026-12-31"), ("2024-02-05", "misiats", "2024-02", "2024-02-29"),
                                          ("2026-05-05", "rik", "2026", "2026-12-31")):
            self.assertEqual(E._period(data, krok), nazva)
            self.assertEqual(E._kinets_periodu(nazva), dt.date.fromisoformat(kinets), nazva)


class TestSud(T.Base):
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(T, "DOCS", RYADKY), mock.patch.dict(T.DICTS, V.DOVIDNYKY):
            super().setUpClass()

    def pusk(self, *dod):
        m, out = modul(self.cache), os.path.join(self.work, "z")
        m.kyiv_now, m.this_year = lambda: dt.datetime(2026, 12, 24, 12), lambda: 2026
        with mock.patch.object(sys, "argv", ["edrsr.py", "zatrymka", "--years", "2026", "--court", "2606", "--local", self.local, "--out", out, *dod]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.main()
        with open(out + ".tsv.pidsumok.json", encoding="utf-8") as f:
            return m, json.load(f), out

    def test_pivrichchia(self):
        m, p, out = self.pusk()
        self.assertEqual((p["rezhym"], p["krok"], p["vyklucheno_bez_daty"], p["sud"]["dokumentiv"]), ("sud", "pivrichchia", 1, 5))
        a, b = p["periody"]
        self.assertEqual([(x["period"], x["dokumentiv"], x["mediana"], x["max"]) for x in (a, b)], [("2026 I", 3, 1, 40), ("2026 II", 2, 3.5, 6)])
        self.assertEqual((a["chastka_ponad_1"], a["chastka_ponad_5"], a["chastka_ponad_porih"], b["chastka_ponad_5"], b["chastka_ponad_porih"]),
                         (33.33, 33.33, 33.33, 50, 0))
        self.assertEqual((a["povnota"], p["nepovni_periody"], p["mezha_danykh"]), ("так", ["2026 II"], "2026-12-07"))
        self.assertTrue(any("не враховано" in u and u.startswith("1 документів") for u in m.UVAGA), m.UVAGA)

    def test_bez_suddiv(self):
        """Показники — лише по суду: ПІБ суддів немає ні в підсумку, ні в TSV, ні в Excel."""
        import openpyxl
        _, p, out = self.pusk()
        with open(out + ".tsv", encoding="utf-8") as f:
            tsv = f.read()
        wb = openpyxl.load_workbook(out + ".xlsx")
        self.assertEqual(wb.sheetnames, ["За періодами", "За видом і формою", "Джерела"])
        xls = " ".join(str(c) for ws in wb for r in ws.iter_rows(values_only=True) for c in r if c is not None)
        for tekst in (json.dumps(p, ensure_ascii=False), tsv, xls):
            self.assertNotIn("Вигадько", tekst)
            self.assertNotIn("Інакша", tekst)
        self.assertEqual([r["period"] for r in csv.DictReader(io.StringIO(tsv), delimiter="\t")], ["2026 I", "2026 II", "usoho"])

    def test_krok_i_porih(self):
        _, p, _ = self.pusk("--krok", "misiats", "--porih", "5")
        self.assertEqual([x["period"] for x in p["periody"]], ["2026-02", "2026-03", "2026-06", "2026-07", "2026-12"])
        self.assertEqual((p["porih"], p["sud"]["chastka_ponad_porih"]), (5, 40))
        _, p, _ = self.pusk("--krok", "rik")
        self.assertEqual([(x["period"], x["dokumentiv"]) for x in p["periody"]], [("2026", 5)])

    def test_porozhno_i_bez_sudu(self):
        with self.assertRaises(SystemExit) as e:
            self.pusk("--from", "2026-12-20")
        self.assertIn("не знайдено", str(e.exception))
        m = modul(self.cache)
        with mock.patch.object(sys, "argv", ["edrsr.py", "zatrymka", "--years", "2026", "--out", "z"]), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as e:
                m.main()
        self.assertIn("Задайте суд", str(e.exception))

    def test_z_suddeiu_yak_bulo(self):
        _, p, _ = self.pusk("--judge", "Вигадько С.В.", "--min-dok", "1")
        self.assertEqual((p["suddia"]["dokumentiv"], "periody" in p, p["identyfikatsiia"]), (3, False, "однозначна"))


if __name__ == "__main__":
    unittest.main()

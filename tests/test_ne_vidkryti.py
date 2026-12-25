"""edrsr.py 4.9.2–4.9.3 (реєстр пропозицій № 373, 374): status 0 — «імовірно, ще не відкрито» (останні дні), «доступ відкладено на рік»
(обшуки, негласні дії) чи «без загального доступу», а не «вилучено».

Автор: В'ячеслав Плескач. 24.12.2026. Без мережі; справи й особи вигадані.
"""
import contextlib
import datetime as dt
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_edrsr as T  # noqa: E402
import test_vydacha as V  # noqa: E402

E, dok, modul = V.E, V.dok, V.modul
SHCHE, VYL = "імовірно, ще не відкрито", "без загального доступу (status 0"


def d(i, nadiishov, publ, status="0", **k):
    return dok(i, receipt_date=nadiishov + " 00:00:00+02", date_publ=publ + " 00:00:00+02", status=status, **k)


# Останній день даних — середа 23.12.2026
RYADKY = {2026: [
    d(140000001, "2026-12-22", "2026-12-23", "1", cause_num="757/1/26"),
    d(140000002, "2026-12-23", "2026-12-23", cause_num="757/2/26"),       # щойно надійшов
    d(140000003, "2026-12-22", "2026-12-22", cause_num="757/3/26"),       # попередній робочий день, дати оприлюднення ще немає
    d(140000004, "2026-12-22", "2026-12-23", cause_num="757/4/26"),       # оприлюднений і закритий
    d(140000005, "2026-12-21", "2026-12-21", cause_num="757/5/26"),       # два робочі дні — уже не «останні дні»
    d(140000006, "2026-06-01", "2026-06-02", cause_num="757/6/26", category_code="40467")]}       # обшук, рік ще не минув


class Funktsii(unittest.TestCase):
    def test_robochi_dni(self):
        for a, b, n in (("2026-12-23", "2026-12-23", 0), ("2026-12-22", "2026-12-23", 1), ("2026-12-18", "2026-12-20", 0),      # п'ятниця → неділя
                        ("2026-12-18", "2026-12-21", 1), ("2026-12-17", "2026-12-21", 2), ("2026-12-23", "2026-12-22", 0)):
            self.assertEqual(E.robochykh_dniv(a, b), n, (a, b))

    def test_podil(self):
        kol = ("doc_id", "receipt_date", "date_publ", "archive_year", "category_code")
        r = [("1", "2026-12-18", "2026-12-18", "2026", "1"), ("2", "2026-12-16", "2026-12-16", "2026", "1"), ("3", None, None, "2026", "1"),
             ("4", "2026-12-20", "2026-12-20", "2025", "1"), ("5", "грудень", "грудень", "2026", None), ("7", "2026-12-18", "2026-12-18", "2026", "40467")]
        vyklyky = []
        vyl, nv = E.podil_status0(r, kol, {"2026": lambda: vyklyky.append(1) or "2026-12-20"})
        self.assertEqual(([x[0] for x in vyl], [x[0] for x in nv], len(vyklyky)), (["2", "3", "4", "5", "7"], ["1"], 1))     # рік без відомої дати — просто «без загального доступу»
        self.assertIsNone(E.nevidkryti_pidsumok([], kol))
        self.assertIn("надійшли 18.12.2026, імовірно", E.tekst_nevidkrytykh(E.nevidkryti_pidsumok(nv, kol)))
        E.podil_status0([("6", "2026-12-01", "2026-12-02", "2026", "1")], kol, {"2026": lambda: self.fail("зайве читання архіву")})


    def test_ostannii_den(self):
        """№ 388: за останній робочий день даних набір ще поповнюється."""
        m = modul()
        m.kyiv_now = lambda: dt.datetime(2026, 12, 25, 12)
        f = m.ostannii_den_nepovnyi
        for arh, ochik in (((2026, "2026-12-24", None), ["2026-12-24", "2026-12-24"]), ((2026, "2026-12-20", None), ["2026-12-18", "2026-12-20"]),   # неділя → з п'ятниці
                           ((2026, "2026-12-24", "2026-12-24"), ["2026-12-24"] * 2), ((2026, "2026-12-24", "2027-01-31"), ["2026-12-24"] * 2),
                           ((2026, "2026-12-24", "2026-12-17"), ["2026-12-24"] * 2), ((2026, "2026-12-24", "2026-12-16"), None),       # 5 і 6 робочих днів
                           ((2025, "2026-12-24", None), None), ((2026, "2026-12-10", None), None), ((2026, "2026-12-11", None), ["2026-12-11"] * 2),       # 15 і 14 днів
                           ((2026, "", None), None), ((2026, None, None), None), ((2026, "грудень", None), None)):
            self.assertEqual(f(*arh), ochik, arh)

    def test_vidkladeno_na_rik(self):
        m = modul()
        m.kyiv_now = lambda: dt.datetime(2026, 12, 24, 12)
        r = [("40467", "2025-12-25"), ("40467", "2025-12-24"), ("40473", "2026-06-01"), ("40470", "2026-06-01"), (None, "2026-06-01"), ("40467", None)]
        self.assertEqual(m.vidkladeno_na_rik(r, ("category_code", "receipt_date")), 2)       # рівно рік — уже не відкладено
        self.assertEqual(m.tekst_vidkladenykh(0), "")


class Arkhiv(T.Base):
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(T, "DOCS", RYADKY), mock.patch.dict(T.DICTS, V.DOVIDNYKY):
            super().setUpClass()

    def pusk(self, *argv):
        m, out = modul(self.cache), os.path.join(self.work, "n.tsv")
        m.kyiv_now, m.this_year = lambda: dt.datetime(2026, 12, 24, 12), lambda: 2026
        with mock.patch.object(sys, "argv", ["edrsr.py", *argv, "--local", self.local, "--out", out]), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.main()
        return [int(r["doc_id"]) - 140000000 for r in self.read("n.tsv")], m, json.loads(Path(out + ".pidsumok.json").read_text(encoding="utf-8"))

    def perevirka(self, m, p, vyl):
        nv = [u for u in m.UVAGA if SHCHE in u]
        self.assertEqual(len(nv), 1, m.UVAGA)
        self.assertTrue(nv[0].startswith("2 документів (status 0), що надійшли 22.12.2026–23.12.2026"), nv)
        self.assertEqual([u for u in m.UVAGA if VYL in u][0].startswith(vyl), True, m.UVAGA)
        self.assertEqual(p["imovirno_ne_vidkryti"], {"dokumentiv": 2, "nadiishly": ["2026-12-22", "2026-12-23"]})

    def test_meta(self):
        r, m, p = self.pusk("meta", "--years", "2026", "--court", "2606")
        self.assertEqual((r, p["vylucheno_status0"]), ([1], 5))                    # vylucheno_status0 — усі status 0, як і раніше
        self.perevirka(m, p, "ще 3 документів")
        self.assertEqual((p["vidkladeno_na_rik"], sum("з них 1 — ухвали про обшук" in u and "доступ відкладено на рік" in u for u in m.UVAGA)), (1, 1))
        self.assertFalse(any("вилучен" in u for u in m.UVAGA), m.UVAGA)
        r, m, p = self.pusk("meta", "--years", "2026", "--court", "2606", "--include-removed")
        self.assertEqual((sorted(r), [u for u in m.UVAGA if VYL in u]), ([1, 2, 3, 4, 5, 6], []))
        self.assertTrue(any(SHCHE in u for u in m.UVAGA) and any("status 0, тексту немає): 3" in x for x in m.ZHURNAL), m.ZHURNAL)

    def test_meta_lyshe_novi(self):
        """Саме випадок, що спричинив зміну: про «без загального доступу» не сказано зовсім."""
        _, m, p = self.pusk("meta", "--years", "2026", "--case", "757/2/26")
        self.assertEqual((len([u for u in m.UVAGA if SHCHE in u]), [u for u in m.UVAGA if VYL in u]), (1, []))
        _, m, p = self.pusk("meta", "--years", "2026", "--case", "757/6/26")
        self.assertEqual((p["imovirno_ne_vidkryti"], len([u for u in m.UVAGA if VYL in u])), (None, 1))
        _, m, p = self.pusk("meta", "--years", "2026", "--case", "757/4/26")
        self.assertEqual((p["vidkladeno_na_rik"], any("відкладено" in u for u in m.UVAGA)), (0, False))

    def test_ostannii_den_meta(self):
        tekst = "за останній день даних (23.12.2026) у наборі ще можуть з'явитися документи"
        for dod, ye in (((), 1), (("--to", "2026-12-23"), 1), (("--to", "2026-06-30"), 0), (("--case", "757/99999/26"), 1)):
            _, m, p = self.pusk("meta", "--years", "2026", "--court", "2606", *dod)
            self.assertEqual((sum(tekst in u for u in m.UVAGA), p["ostannii_den_nepovnyi"]), (ye, ["2026-12-23"] * 2 if ye else None), dod)

    def test_doc(self):
        _, m, p = self.pusk("doc", "--years", "2026", "--id", "140000001,140000002,140000003,140000004")
        self.assertEqual(p["vylucheno_status0"], 3)
        self.perevirka(m, p, "1 із знайдених документів")

    def test_nove(self):
        _, m, p = self.pusk("nove", "--vid", "2026-12-21")
        self.assertEqual(p["vylucheno_status0"], 4)
        self.perevirka(m, p, "ще 2 документів")

    def test_zatrymka(self):
        m, out = modul(self.cache), os.path.join(self.work, "z")
        m.kyiv_now, m.this_year = lambda: dt.datetime(2026, 12, 24, 12), lambda: 2026
        with mock.patch.object(sys, "argv", ["edrsr.py", "zatrymka", "--years", "2026", "--court", "2606", "--judge", "Вигадько С. В.", "--min-dok", "1", "--local", self.local, "--out", out]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.main()
        p = json.loads(Path(out + ".tsv.pidsumok.json" if os.path.exists(out + ".tsv.pidsumok.json") else out + ".pidsumok.json").read_text(encoding="utf-8"))
        self.assertEqual((p["vylucheno_status0"], p["imovirno_ne_vidkryti"]["dokumentiv"]), (5, 2))
        self.assertTrue(any(u.startswith("3 документів суду") and VYL in u for u in m.UVAGA), m.UVAGA)
        self.assertTrue(any(SHCHE in u and "у показники не увійшли" in u for u in m.UVAGA), m.UVAGA)


if __name__ == "__main__":
    unittest.main()

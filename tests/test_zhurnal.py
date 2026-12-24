"""Журнал появи й відкриття записів (zhurnal_indeks.py) і команда edrsr.py poiava — реєстр пропозицій № 375.

Автор: В'ячеслав Плескач. 24.12.2026. Без мережі; справи й особи вигадані.
"""
import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zhurnal_indeks as Z  # noqa: E402
import test_vydacha as V  # noqa: E402


def tykho(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return f(*a, **k)


class Teka(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t, self.pub, self.nn = Path(t.name), str(Path(t.name) / "pub"), 0

    def zbirka(self, den, docs, roky=(2025, 2026), novi_do=None, chastyna="potochna"):
        """docs: {doc_id: status} або {doc_id: (status, рік)}."""
        self.nn += 1
        d = self.t / f"ix{self.nn}"
        d.mkdir()
        rr = [(i, *(v if isinstance(v, tuple) else (v, 2026))) for i, v in docs.items()]
        con = Z.E.need("duckdb").connect()
        con.execute("CREATE TABLE t (doc_id VARCHAR, status VARCHAR, archive_year VARCHAR)")
        if rr:
            con.executemany("INSERT INTO t VALUES (?, ?, ?)", [(str(i), str(s), str(y)) for i, s, y in rr])
        con.execute(f"COPY t TO '{d}/sud_00.parquet' (FORMAT parquet)")
        (d / "chastyna.json").write_text(json.dumps({"chastyna": chastyna, "zibrano": f"{den}T09:23", "novi_do": novi_do or den, "roky": list(roky)}), encoding="utf-8")
        return str(d)

    def krok(self, ix, **k):
        """onovyty → perevir → publikuj (локально). → опис або текст зупинки."""
        out = str(self.t / f"out{self.nn}_{len(list(self.t.glob('out*')))}")
        try:
            meta, baza = Z.zavantazh_bazu(self.pub, Z.REPO, out + ".baza")
            o = tykho(Z.onovyty, ix, out, meta, baza, **k)
        except Z.Zupynka as e:
            return str(e)
        if o:
            self.assertEqual(Z.perevir(out), [])
        os.makedirs(self.pub, exist_ok=True)
        with mock.patch.object(sys, "argv", ["z", "publikuj", "--dir", out, "--lokalno", self.pub]):
            tykho(Z.main)
        return o

    def podii(self):
        m = json.loads(Path(self.pub, Z.META).read_text(encoding="utf-8"))
        return Z.E.need("duckdb").connect().execute(f"SELECT doc_id, zriz, podiia FROM read_parquet('{self.pub}/{m['tag']}/podii.parquet')").fetchall(), m


class Zbyrach(Teka):
    def test_podii(self):
        self.krok(self.zbirka("2026-12-24", {1: 1, 2: 0, 3: 1, 4: 0}), pochaty=True)
        self.assertEqual(self.podii()[0], [])
        self.krok(self.zbirka("2026-12-25", {1: 1, 2: 1, 3: 0, 5: 0, 6: 1}))                # 2 відкрито, 3 закрито, 4 зник, 5 і 6 нові
        self.krok(self.zbirka("2026-12-26", {1: 1, 2: 1, 3: 0, 4: 0, 5: 1, 6: 1}))          # 4 повернувся, 5 відкрито
        p, m = self.podii()
        self.assertEqual(p, [(2, 1, 2), (3, 1, 3), (4, 1, 4), (4, 2, 0), (5, 1, 0), (5, 2, 2), (6, 1, 1)])
        self.assertEqual([(z["n"], z["poperednii"], z["zibrano"], z["kilkist"]) for z in m["zrizy"]],
                         [(1, "2026-12-24T09:23", "2026-12-25T09:23", {"0": 1, "1": 1, "2": 1, "3": 1, "4": 1}), (2, "2026-12-25T09:23", "2026-12-26T09:23", {"0": 1, "2": 1})])
        self.assertEqual((m["bazovyi"]["zibrano"], m["podii"]), ("2026-12-24T09:23", 7))

    def test_bez_zmin(self):
        """Змін немає — реліз той самий, але межа «ще не було» зсувається до останнього порівняння."""
        self.krok(self.zbirka("2026-12-24", {1: 1}), pochaty=True)
        self.krok(self.zbirka("2026-12-25", {1: 1}))
        _, m = self.podii()
        self.assertEqual((m["tag"], m["ostannii"]["zibrano"], len(list(Path(self.pub).glob("z-*")))), ("z-20261224-0923", "2026-12-25T09:23", 1))
        self.krok(self.zbirka("2026-12-26", {1: 1, 2: 0}))
        self.assertEqual(self.podii()[1]["zrizy"][0]["poperednii"], "2026-12-25T09:23")

    def test_perekhid_roku(self):
        """2025 рік виходить із поточної частини: його документи не «зникли», а документи 2027 року — нові."""
        self.krok(self.zbirka("2026-12-31", {1: (1, 2025), 2: 1}), pochaty=True)
        self.krok(self.zbirka("2027-01-01", {2: 1, 3: (0, 2027)}, roky=(2026, 2027)))
        self.assertEqual(self.podii()[0], [(3, 1, 0)])

    def test_davnishyi_rik_ne_novyi(self):
        self.krok(self.zbirka("2026-12-24", {2: 1}, roky=(2026,)), pochaty=True)
        self.krok(self.zbirka("2026-12-25", {1: (1, 2025), 2: 1, 3: 1}))
        self.assertEqual(self.podii()[0], [(3, 1, 1)])

    def test_zakhyst(self):
        """Журнал не стирається: кожна сумнівна ситуація — зупинка, чинний опис без змін."""
        a = self.zbirka("2026-12-24", {i: 1 for i in range(5000)})
        self.assertIn("журналу ще немає", self.krok(a))
        self.krok(a, pochaty=True)
        do = Path(self.pub, Z.META).read_text(encoding="utf-8")
        self.assertIn("стер би його історію", self.krok(a, pochaty=True))
        b = self.zbirka("2026-12-25", {i: 1 for i in range(3000)})
        self.assertIn("зникло 2000 з 5000", self.krok(b))
        self.assertIn("лише за поточною частиною", self.krok(self.zbirka("2026-12-25", {1: 1}, chastyna="arkhiv")))
        self.assertIn("немає документів", self.krok(self.zbirka("2026-12-25", {})))
        self.assertIsNone(self.krok(self.zbirka("2026-12-25", {i: 1 for i in range(5001)}, novi_do="2026-12-23")))       # старіший архів ДСА
        with mock.patch.object(Z, "MEZHA_NOVYKH", 5):
            self.assertIn("нових документів 6", self.krok(self.zbirka("2026-12-25", {i: 1 for i in range(5006)})))
        with mock.patch.object(Z, "MEZHA_STATUSIV", 5):
            self.assertIn("змін статусу 6", self.krok(self.zbirka("2026-12-25", {i: int(i > 5) for i in range(5000)})))
        self.assertEqual(Path(self.pub, Z.META).read_text(encoding="utf-8"), do)
        self.assertEqual(self.krok(b, velyki=True)["zrizy"][0]["kilkist"], {"4": 2000})
        p = next(Path(self.pub).glob("z-20261225*/stan.parquet"))
        p.write_bytes(p.read_bytes() + b"x")
        self.assertIn("sha256 не збігається", self.krok(self.zbirka("2026-12-26", {1: 1})))

    def test_avto_pochatok(self):
        """Щоденна збірка: журнал створюється сам лише тоді, коли немає ні опису, ні релізів."""
        ix = self.zbirka("2026-12-24", {1: 1})
        for relizy, ok in ((["z-20261224-0923"], False), ([], True)):
            out = str(self.t / f"avto{ok}")
            with mock.patch.object(Z, "http", return_value=None), mock.patch.object(Z, "relizy_zhurnalu", return_value=relizy), \
                    mock.patch.object(sys, "argv", ["z", "onovyty", "--ix", ix, "--out", out, "--pochaty-auto"]):
                if ok:
                    tykho(Z.main)
                else:
                    self.assertRaisesRegex(SystemExit, "є релізи журналу", tykho, Z.main)
            self.assertEqual(os.path.exists(os.path.join(out, "zhurnal.json")), ok)

    def test_zbii_merezhi_ne_ye_vidsutnistiu(self):
        """Опис не прочитано через збій (не 404) — зупинка, а не «журналу немає»."""
        with mock.patch.object(Z, "http", side_effect=OSError("503")), \
                mock.patch.object(sys, "argv", ["z", "onovyty", "--ix", "x", "--out", str(self.t / "o"), "--pochaty-auto"]):
            self.assertRaises(OSError, tykho, Z.main)

    def test_publikatsiia_github(self):
        """Чинний опис змінив паралельний запуск — публікацію зупинено до створення релізу; звичайна — реліз, файли, опис, старі релізи."""
        import base64
        self.krok(self.zbirka("2026-12-24", {1: 1}), pochaty=True)
        meta, baza = Z.zavantazh_bazu(self.pub, Z.REPO, str(self.t / "b"))
        out = str(self.t / "gh")
        tykho(Z.onovyty, self.zbirka("2026-12-25", {1: 1, 2: 0}), out, meta, baza)
        chuzhyi = {**meta, "zrizy": [{"n": 1, "zibrano": "2026-12-25T07:20", "poperednii": "2026-12-24T09:23", "novi_do": "2026-12-25", "kilkist": {"0": 1}}]}
        for chynnyi, ok in ((chuzhyi, False), (meta, True)):
            vyklyky = []

            def api(method, url, tok, data=None, raw=None, ctype=""):
                vyklyky.append((method, url.split("?")[0].split("/")[-1]))
                if method == "GET" and "contents" in url:
                    return {"content": base64.b64encode(json.dumps(chynnyi).encode()).decode(), "sha": "s"}
                if method == "GET":
                    return [{"tag_name": f"z-2026120{i}-0923", "id": i} for i in range(1, 10)] + [{"tag_name": "p-1", "id": 99}]
                if method == "PUT":
                    self.assertEqual((data["sha"], json.loads(base64.b64decode(data["content"]))["podii"]), ("s", 1))
                return {"upload_url": "https://u/x{?name}"}
            with mock.patch.object(Z.I, "api", api), mock.patch.object(Z.I, "token", return_value="t"), \
                    mock.patch.object(sys, "argv", ["z", "publikuj", "--dir", out]):
                if ok:
                    tykho(Z.main)
                    self.assertEqual([x for x in vyklyky if x[0] == "DELETE"], [("DELETE", "2"), ("DELETE", "z-20261202-0923"), ("DELETE", "1"), ("DELETE", "z-20261201-0923")])
                    self.assertLess(vyklyky.index(("POST", "x")), vyklyky.index(("PUT", Z.META)))         # опис — після файлів
                else:
                    self.assertRaisesRegex(SystemExit, "змінився після порівняння", tykho, Z.main)
                    self.assertEqual({x[0] for x in vyklyky}, {"GET"})


class Poiava(Teka):
    def setUp(self):
        super().setUp()
        self.krok(self.zbirka("2026-12-24", {140000001: 1, 140000002: 0}, novi_do="2026-12-23"), pochaty=True)
        self.krok(self.zbirka("2026-12-25", {140000001: 1, 140000002: 0, 140000003: 0}, novi_do="2026-12-24"))
        self.krok(self.zbirka("2026-12-26", {140000001: 1, 140000002: 1, 140000003: 1}, novi_do="2026-12-25"))

    def pusk(self, rows, zhurnal=None):
        vkh, out, m = self.t / "v.tsv", str(self.t / "p.tsv"), V.modul(self.t / "kesh")
        with open(vkh, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, ["doc_id", "cause_num", "receipt_date", "status", "archive_year"], delimiter="\t")
            w.writeheader()
            w.writerows(rows)
        m.ZHURNAL_IX = zhurnal or self.pub
        with mock.patch.object(sys, "argv", ["edrsr.py", "poiava", "--in", str(vkh), "--out", out]):
            tykho(m.main)
        with open(out, encoding="utf-8", newline="") as f:
            return {int(r["doc_id"]) - 140000000: r for r in csv.DictReader(f, delimiter="\t")}, m, json.loads(Path(out + ".pidsumok.json").read_text(encoding="utf-8"))

    def test_poiava(self):
        d = lambda i, nad, rik="2026": dict(doc_id=140000000 + i, cause_num=f"757/{i}/26", receipt_date=nad, status="1", archive_year=rik)
        r, m, p = self.pusk([d(1, "2026-12-01"), d(2, "2026-12-01"), d(3, "2026-12-24"), d(4, "2026-12-26"), d(5, "2024-05-01", "2024")])
        self.assertEqual([r[i]["poiava"] for i in (1, 2, 3, 4, 5)], ["до початку журналу (2026-12-24)"] * 2 + ["зафіксовано", "у журналі ще немає (останній зріз 2026-12-26 09:23)", "рік не охоплено журналом (з 2025)"])
        self.assertEqual([r[3][k] for k in ("poiava_vid", "poiava_do", "status_poiavy", "vidkryto_vid", "vidkryto_do", "zakryto_do")],
                         ["2026-12-24 09:23", "2026-12-25 09:23", "0", "2026-12-25 09:23", "2026-12-26 09:23", ""])
        self.assertEqual((r[2]["vidkryto_do"], r[2]["poiava_do"], r[1]["vidkryto_do"]), ("2026-12-26 09:23", "", ""))
        self.assertEqual((p["dokumentiv"], p["zafiksovano"], p["zhurnal"]["tag"]), (5, 1, "z-20261226-0923"))
        self.assertTrue(any("журнал ведеться з 2026-12-24 09:23" in u for u in m.UVAGA) and any("для 4 документів дати появи" in u for u in m.UVAGA), m.UVAGA)

    def test_nedostupnyi(self):
        with self.assertRaisesRegex(SystemExit, "Журнал появи записів недоступний"):
            self.pusk([], zhurnal=str(self.t / "nemaie"))
        m = V.modul(self.t)
        with mock.patch.object(sys, "argv", ["edrsr.py", "poiava", "--id", "1", "--case", "1/1/26", "--out", "x"]):
            self.assertRaisesRegex(SystemExit, "одне з", tykho, m.main)


if __name__ == "__main__":
    unittest.main()

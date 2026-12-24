"""edrsr.py: джерело річного архіву, особа судді, повнота вибірки за фільтрами, реквізити, тексти, тип публікації, номери ЄРДР.

Автор: В'ячеслав Плескач. 22.12.2026 (штучні вади, mutatsii.py зі sdi-tools). Кожен тест ловить ваду, через яку стара база пройшла
б без попередження, документ зник би з вибірки мовчки або реквізит чи цитата були б чужими. Без мережі; справи й особи вигадані.
Тести з «484» у назві, test_dsa_nedostupna і test_novyi_rik на edrsr.py 4.8.3 падають: перехід на старіший архів без попередження, перелік справ в одному рядку файла,
код фільтра, якого немає в реєстрі.
"""
import contextlib
import csv
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

SKRYPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "edrsr.py")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_edrsr as T  # noqa: E402

with open(SKRYPT, "rb") as _f:
    _KOD = compile(_f.read(), SKRYPT, "exec")


def modul(kesh=None):
    """Свіжий екземпляр скрипта: попередження, межі перевірки й стан індексу — нові."""
    m = types.ModuleType("edrsr_vydacha")
    m.__file__ = SKRYPT
    exec(_KOD, m.__dict__)
    if kesh:
        m.CACHE = str(kesh)
    m.log = lambda *a: m.ZHURNAL.append(" ".join(map(str, a)))
    m.ZHURNAL = []
    return m


E = modul()


class Dzherelo(unittest.TestCase):
    """Який архів року взято і чи сказано про це: ДСА, портал, кеш."""

    def setUp(self):
        self.nova_teka()

    def nova_teka(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)

    def rik(self, dsa="2026-12-21T00:00:00Z", portal="2026-12-20T00:00:00", dzherelo="auto", zbii=(), kesh=None, m=None, svizhe=False):
        """→ (версія в теці року, опис джерела або текст зупинки, модуль, адреси завантажень). dsa / portal: дата, None — недоступне."""
        m = m or modul(self.t)
        m.SOURCE, m.SVIZHE, zav = dzherelo, svizhe, []
        d = self.t / "x2026"

        def build(z, tk, stamp, rik):
            Path(tk).mkdir(exist_ok=True)
            Path(tk, "documents.parquet").write_bytes(b"PAR1PAR1")
            Path(tk, ".stamp").write_text(stamp)
        if kesh:
            build(None, d, kesh, 2026)

        def dsa_resource(y):
            if dsa is None:
                raise IOError("503 ДСА")
            return "DSA", "dsa:1", "21.12.2026", 1, m.utc_ts(dsa)

        def portal_pkg(y, quick=False):
            if portal is None:
                raise IOError("data.gov.ua не відповідає")
            r = {"name": "edrsr_data_2026.zip", "url": "POR", "id": "R", "last_modified": portal}
            if not portal:
                return {"metadata_modified": "2020-01-01T00:00:00", "resources": [r]}
            return {"metadata_modified": "2020-01-01T00:00:00", "resources": [dict(r, url="STAR", last_modified="2025-01-01T00:00:00"), dict(r, name="x.csv", url="CSV", last_modified="2027-01-01"),
                                                                              dict(r, name="inshyi.zip", url="INSH", last_modified="2027-01-01T00:00:00"), r]}

        def download(u, z, y, w):
            zav.append(u)
            if u in zbii:
                raise IOError("curl 18")
        with mock.patch.object(m, "dsa_resource", dsa_resource), mock.patch.object(m, "portal_pkg", portal_pkg), mock.patch.object(m, "download", download), mock.patch.object(m, "build_year", build):
            try:
                tk, label = m.year_dir(2026)
            except SystemExit as e:
                return None, str(e.code), m, zav
        self.assertEqual(tk, str(d))
        return (d / ".stamp").read_text(), label, m, zav

    def test_svizhishe_dzherelo(self):
        for dsa, portal, ochik in (("2026-12-21T00:00:00Z", "2026-12-20T00:00:00", "dsa:1"), ("2026-12-21T00:00:00Z", "2026-12-21T12:00:00", "dsa:1"), ("2026-12-21T00:00:00Z", "2026-12-21T12:00:01", "R:2026-12-21T12:00:01")):
            with self.subTest(portal):
                self.nova_teka()
                s, label, m, zav = self.rik(dsa, portal)
                self.assertEqual((s, len(zav), m.UVAGA), (ochik, 1, []))
                self.assertIn("сайт ДСА (court.gov.ua/opendata, набір 1), архів оновлено 21.12.2026" if ochik == "dsa:1" else "data.gov.ua, архів оновлено 2026-12-21", label)
                self.assertEqual(bool(m.MEZHI.get("vybir_dzherela")), ochik != "dsa:1")

    def test_chas_versii_nevidomyi(self):
        s, _, m, _ = self.rik(dsa="", portal="2026-12-21T00:00:00")
        self.assertEqual((s, "чи свіжіший він, не встановлено" in m.MEZHI["vybir_dzherela"][0]), ("dsa:1", True))
        self.nova_teka()
        s, _, m, _ = self.rik(portal="", dsa=None)
        self.assertEqual((s, "[2026] дата ресурсу невідома, для порівняння взято дату набору" in m.UVAGA), ("R:2020-01-01T00:00:00", True))

    def test_lyshe_odne_dzherelo(self):
        for dz, ochik in (("dsa", "dsa:1"), ("portal", "R:2026-12-20T00:00:00")):
            self.nova_teka()
            s, _, m, _ = self.rik(dzherelo=dz)
            self.assertEqual((s, m.UVAGA), (ochik, []))
        self.nova_teka()
        s, label, _, _ = self.rik(dsa=None, dzherelo="dsa")
        self.assertEqual((s, "Джерела недоступні (сайт ДСА: 503 ДСА) і кешу немає" in label), (None, True))

    def test_dsa_nedostupna(self):
        """Портал замість ДСА — з попередженням у кожному запуску: «перевірено» на 6 год не записується."""
        for i in range(2):
            s, label, m, zav = self.rik(dsa=None)
            self.assertEqual((s, len(zav)), ("R:2026-12-20T00:00:00", 1 - i))
            self.assertEqual(m.UVAGA, ["[2026] сайт ДСА недоступний (сайт ДСА: 503 ДСА) — беру архів із data.gov.ua (може бути застарілим)"], i)

    def test_perekhid_na_starishyi_484(self):
        """Архів ДСА новіший, але не завантажився: взято портал — з попередженням, зокрема й коли його версія вже в кеші."""
        for i in range(2):
            s, label, m, _ = self.rik(zbii=("DSA",))
            self.assertEqual(s, "R:2026-12-20T00:00:00")
            self.assertEqual(m.UVAGA, ["[2026] сайт ДСА (завантаження): curl 18 — взято інше джерело: data.gov.ua, архів оновлено 2026-12-20 (може бути старішим)"], i)
        s, _, m, _ = self.rik(portal="2026-12-30T00:00:00", zbii=("POR",))
        self.assertEqual((s, m.UVAGA[0].startswith("[2026] data.gov.ua (завантаження): curl 18 — взято інше джерело: сайт ДСА")), ("dsa:1", True))

    def test_kesh_koly_dzherela_nedostupni(self):
        s, label, m, _ = self.rik(dsa=None, portal=None, kesh="dsa:0:" + "х" * 50)
        self.assertEqual(label, "локальний кеш (dsa:0:" + "х" * 34 + "); data.gov.ua і сайт ДСА недоступні під час запуску")
        self.assertEqual((len(m.UVAGA), "джерела недоступні (сайт ДСА: 503 ДСА; data.gov.ua: data.gov.ua не відповідає) — використано локальний кеш (dsa:0" in m.UVAGA[0]), (1, True))
        s, label, m, _ = self.rik(zbii=("DSA", "POR"), kesh="dsa:0")
        self.assertEqual((s, "використано локальний кеш" in m.UVAGA[-1]), ("dsa:0", True))
        self.assertEqual(self.rik(dsa=None, portal=None, m=m, kesh="k")[1][:14], "локальний кеш ")
        self.assertEqual(m.PORTAL_DOWN, "data.gov.ua не відповідає")

    def test_staryi_kesh_onovliuietsia(self):
        """Версія в кеші не та, що в джерелі, — рік завантажується; та сама — ні; недавня перевірка — без звернення до джерела."""
        self.assertEqual(self.rik(kesh="dsa:0")[0::3], ("dsa:1", ["DSA"]))
        (self.t / "x2026" / ".perevireno.json").unlink()
        s, label, m, zav = self.rik()
        self.assertEqual((s, zav, m.UVAGA), ("dsa:1", [], []))
        s, label, m, zav = self.rik(dsa="2026-12-22T00:00:00Z")
        self.assertIn("; версію в джерелі перевірено ", label)
        p = self.t / "x2026" / ".perevireno.json"
        z = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual((z["dzherelo"], z["stamp"], z["label"]), ("auto", "dsa:1", "сайт ДСА (court.gov.ua/opendata, набір 1), архів оновлено 21.12.2026"))
        p.write_text(json.dumps({**z, "ts": z["ts"] - 6 * 3600 - 5}))
        self.assertNotIn("версію в джерелі перевірено", self.rik()[1])
        self.assertIn("версію в джерелі перевірено", self.rik()[1])
        self.assertNotIn("версію в джерелі перевірено", self.rik(svizhe=True)[1])
        self.assertNotIn("версію в джерелі перевірено", self.rik(dzherelo="dsa")[1])

    def test_resurs_dsa(self):
        """Архів ДСА: саме того року; порожній чи обрізаний — помилка, а не «оновлено»."""
        m, zah = modul(self.t), {"Content-Length": "200000", "Last-Modified": "Mon, 21 Dec 2026 01:00:00 GMT", "ETag": "e"}
        pas = {"Файли": [{"edrsr_data_2025.zip": "http://d/U25"}, {"edrsr_data_2026.zip": "http://d/U26"}, {"opys.txt": "http://d/T"}]}

        def pusk(zah, pas=pas):
            with mock.patch.object(m, "http_get", lambda u, t=0: json.dumps(pas)), mock.patch.object(m, "dsa_page_no", return_value=7), mock.patch.object(m.urllib.request, "urlopen", lambda q, **k: types.SimpleNamespace(headers=zah)):
                return m.dsa_resource(2026)
        self.assertEqual(pusk(zah), ("http://d/U26", "dsa:7:Mon, 21 Dec 2026 01:00:00 GMT:e:200000", "21.12.2026", 7, m.utc_ts("2026-12-21T01:00:00Z")))
        self.assertNotEqual(pusk({**zah, "Content-Length": "200001"})[1], pusk(zah)[1])
        for z in ({**zah, "Content-Length": "99999"}, {k: v for k, v in zah.items() if k != "Content-Length"}):
            self.assertRaisesRegex(OSError, "порожній або битий", pusk, z)
        self.assertEqual(pusk(zah, {"Файли": [{"dani.zip": "http://d/Z"}]})[0], "http://d/Z")
        self.assertRaisesRegex(LookupError, "немає архіву за 2026 рік", pusk, zah, {"Файли": [{"opys.txt": "http://d/T"}]})

    def test_novyi_rik(self):
        """Рік, якого немає в скрипті: набір саме цього року — найновіша сторінка ДСА або набір порталу, а не сусідній рік."""
        import urllib.request
        naz = "Єдиний державний реєстр судових рішень за {} рік. x"
        aa = [[naz.format(r), "", "", "", f'<a href="/dsa/inshe/oddata/{n}/">'] for r, n in ((2031, 8001), (2030, 9999), (2031, 8007), (2031, 8003))]
        nabir = {"name": "ediniy-derzhavniy-reestr-za-2031-rik_7636", "metadata_modified": "2031-02-01", "resources": [{"name": "edrsr_data_2031.zip"}]}
        zapyty, spannia = [], []

        def urlopen(req, **k):
            zapyty.append(req)
            if aa is None:
                raise IOError("502")
            return io.BytesIO(json.dumps({"aaData": aa}).encode())
        m = modul(self.t)
        nabory = [dict(nabir, metadata_modified="2031-01-01", name="staryi_1"), nabir, {"name": "inshyi_5", "metadata_modified": "2031-05-01", "resources": [{"name": "edrsr_data_2030.zip"}]}]
        with mock.patch.object(urllib.request, "urlopen", urlopen), mock.patch("time.sleep", spannia.append):
            m.http_get = lambda u, t: json.dumps({"result": {"results": nabory}}).encode()
            self.assertEqual(m.dsa_page_no(2031), 8007)
            self.assertIn("q_ver=arbitr", zapyty[0].data.decode())
            self.assertEqual(m.dsa_page_no(max(m.DSA)), m.DSA[max(m.DSA)])
            self.assertEqual(m.portal_pkg(2031), nabir)
            self.assertRaisesRegex(LookupError, "не знайдено набору ЄДРСР за 2032 рік", m.portal_pkg, 2032)
            aa = None
            self.assertEqual(m.dsa_page_no(2031), 7636)
            m.http_get = mock.Mock(side_effect=IOError("503"))
            self.assertRaisesRegex(LookupError, "за 2031 рік .*каталог не відповів: 502", m.dsa_page_no, 2031)
            self.assertEqual((spannia, m.http_get.call_count), ([], 1))
            self.assertRaisesRegex(IOError, "data.gov.ua не відповідає", m.portal_pkg, 2031)
            self.assertEqual((spannia, m.http_get.call_count), ([15], 3))

    def test_zavantazhennia(self):
        """Не ZIP замість архіву — помилка, а не порожній рік."""
        m, z = modul(self.t), self.t / "a.zip"
        for vmist, ok in ((b"<html>", False), (None, True)):
            if ok:
                T.make_zip(str(z), 2024)
                vmist = z.read_bytes()

            def run(cmd, check):
                self.assertTrue(check)
                Path(cmd[cmd.index("-o") + 1]).write_bytes(vmist)
            with mock.patch.object(m.subprocess, "run", run):
                if ok:
                    m.download("U", str(z), 2024, "ДСА")
                else:
                    self.assertRaises(Exception, m.download, "U", str(z), 2024, "ДСА")


class Indeks(unittest.TestCase):
    """Опис і файли індексу: застаріла частина, інший вміст файла, відсутня група — не «0 документів»."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)

    def ix(self, dzherelo="auto", vik_p=1, vik_a=1, zminy=None, chastyny=None, **k):
        """Модуль з індексом: вік частин у годинах; zminy — поля поточної частини."""
        m = modul(self.t / "kesh")
        z = m.time.time()
        ch = {n: dict(chastyna=n, zibrano="2026-12-22T01:00", zibrano_utc=z - v * 3600, files={}, tag=n[0], roky=r, dzherela={"2026": "ДСА 21.12"})
              for n, v, r in (("potochna", vik_p, [2025, 2026]), ("arkhiv", vik_a, list(range(2006, 2025))))}
        ch["potochna"].update(zminy or {})
        (self.t / "meta.json").write_text(json.dumps({"format": 1, "chastyny": ch if chastyny is None else chastyny, **k}), encoding="utf-8")
        m.INDEKS, m.SOURCE = str(self.t), dzherelo
        return m

    def test_zastarila_chastyna(self):
        for vp, va, staryi, uv in ((47, 1, set(), 0), (49, 1, {"potochna"}, 1), (1, 14 * 24 - 1, set(), 0), (1, 14 * 24 + 1, set(), 1), (49, 400, {"potochna"}, 2)):
            with self.subTest(vp=vp, va=va):
                m = self.ix(vik_p=vp, vik_a=va)
                self.assertEqual((m.indeks()["staryi"], len(m.UVAGA)), (staryi, uv))
                self.assertIs(m.indeks(), m.indeks())
                self.assertEqual(m.ix_chastyna_roku(2026) is None, bool(staryi))
                self.assertEqual(m.ix_chastyna_roku(2006)["chastyna"], "arkhiv")
        m = self.ix(vik_p=49, vik_a=400)
        m.indeks()
        self.assertEqual(m.UVAGA, ["поточну частину індексу зібрано 2026-12-22 01:00 — понад 2 доби тому; роки 2025–2026 взято з річних архівів (давні роки — з індексу)",
                                   "архівну частину індексу зібрано 2026-12-22 01:00 — понад 2 тижні тому; зміни статусу давніх рішень після цієї дати можуть бути не враховані"])

    def test_strohyi_rezhym(self):
        """--dzherelo indeks: застаріла частина, --svizhe чи рік поза індексом — зупинка, а не мовчазний перехід."""
        for vik, rik, ochik in ((49, 2026, "частина potochna для 2026 р. застаріла"), (1, 2005, "2005 р. немає в жодній частині")):
            m = self.ix("indeks", vik_p=vik)
            with self.assertRaises(SystemExit) as e:
                m.indeks() and m.ix_chastyna_roku(rik)
            self.assertIn(ochik, str(e.exception.code))
        m = self.ix("indeks")
        m.SVIZHE = True
        self.assertRaisesRegex(SystemExit, "несумісна з --svizhe", m.ix_chastyna_roku, 2026)
        self.assertEqual(m.ix_chastyna_roku(2010)["chastyna"], "arkhiv")
        m = self.ix()
        m.SVIZHE = True
        self.assertEqual((m.ix_chastyna_roku(2026), m.ix_chastyna_roku(2005)), (None, None))
        m = self.ix("dsa")
        self.assertEqual((m.indeks(), m.ix_chastyna_roku(2026)), (None, None))

    def test_neprydatnyi_opys(self):
        for k in (dict(format=2), dict(chastyny={}), *(dict(zminy={x: None}) for x in ("zibrano_utc", "zibrano", "files", "tag")), dict(zminy={"roky": [2026, 2025]})):
            with self.subTest(k):
                m = self.ix(**k)
                self.assertIsNone(m.indeks())
                self.assertIn("індекс недоступний", m.ZHURNAL[-1])
                self.assertIsNone(m.ix_chastyna_roku(2026))
                self.assertRaisesRegex(SystemExit, "--dzherelo indeks: індекс недоступний", self.ix("indeks", **k).indeks)

    def test_poperedzhennia_zbiracha(self):
        m = self.ix(zminy={"poperedzhennia": ["ДСА 502"]})
        m.ix_chastyna_roku(2026)
        m.ix_chastyna_roku(2010)
        self.assertEqual(m.UVAGA, ["[індекс, частина potochna, збірка 2026-12-22 01:00] ДСА 502"])
        self.assertEqual(m.MEZHI["indeks_chastyny"], ["potochna: реліз p, збірка 2026-12-22 01:00; попереджень збирача 1", "arkhiv: реліз a, збірка 2026-12-22 01:00"])
        self.assertEqual(m.ix_label(m.indeks()["meta"]["chastyny"]["potochna"], 2026), "індекс edrsr-indeks (potochna, збірка 2026-12-22 01:00); ДСА 21.12")

    def test_faily(self):
        """Файл з іншим вмістом, ніж в описі, — помилка; відсутня група, не названа порожньою, — помилка, а не «немає рішень»."""
        import hashlib
        (self.t / "p").mkdir()
        (self.t / "p" / "a").write_bytes(b"dani")
        info = {"size": 4, "sha256": hashlib.sha256(b"dani").hexdigest()}
        m = self.ix(zminy={"files": {"a": info}})
        ch = m.indeks()["meta"]["chastyny"]["potochna"]
        self.assertEqual((Path(m.ix_file(ch, "a")).read_bytes(), m.ix_file(ch, "b")), (b"dani", None))
        Path(m.ix_file(ch, "a")).unlink()
        (self.t / "p" / "a").write_bytes(b"inak")
        self.assertRaisesRegex(OSError, "sha256 не збігається", m.ix_file, ch, "a")
        self.assertEqual([x.name for x in (self.t / "kesh/indeks/p").iterdir() if not x.name.endswith(".sha")], [])
        (self.t / "p" / "a").write_bytes(b"dani")

        def f(names, **k):
            c = dict(ch, **k)
            try:
                return [os.path.basename(x) for x in m.ix_files(c, names)]
            except m.IxNepovnyi as e:
                return str(e)
        self.assertEqual(f(["a", "a", "sud_01"], porozhni=["sud_01"]), ["a"])
        self.assertEqual(f(["sud_01"], porozhni=["sud_01"]), [])
        self.assertIn("в описі частини немає файлів sud_02", f(["a", "sud_02"], porozhni=["sud_01"]))
        self.assertEqual(f([f"sud_{i}" for i in range(7)], porozhni=[]), "в описі частини немає файлів sud_0, sud_1, sud_2, sud_3, sud_4 і ще 2")
        self.assertEqual(f([f"sud_{i}" for i in range(5)], porozhni=[]), "в описі частини немає файлів sud_0, sud_1, sud_2, sud_3, sud_4")
        self.assertIn("відсутній оголошений файл дня novi_2026-12-21.parquet", f(["a", "novi_2026-12-21.parquet"], porozhni=["novi_2026-12-21.parquet"]))
        for blok, ochik in (("0010", "немає файлів"), ("0012", "немає файлів"), ("0009", "[]"), ("0013", "[]")):          # doc_id поза межами частини — не вада опису
            self.assertIn(ochik, str(f([f"doc_{blok}.parquet"], porozhni=[], doc_bloky=[10, 12])), blok)
        self.assertNotIn("indeks_bez_porozhnikh", m.MEZHI)
        self.assertEqual((f(["a", "x"]), "indeks_bez_porozhnikh" in m.MEZHI), (["a"], True))

    def test_mezhi_doc_id(self):
        m = modul(self.t)
        for y, (lo, hi) in m.DOC_MEZHI.items():
            self.assertIn(y, m.years_of_doc(lo))
            self.assertIn(y, m.years_of_doc(hi))
            self.assertLess(lo, hi)
        self.assertEqual((m.years_of_doc(120000000), m.years_of_doc(1)), ([2024], []))
        self.assertEqual(m.years_of_doc(10 ** 9), list(range(m.this_year(), max(m.DOC_MEZHI) - 1, -1)))
        (self.t / "x2027").mkdir()
        (self.t / "x2027" / ".mezhi.json").write_text('{"min": 142295375, "max": 150000000}')
        (self.t / "x2026").mkdir()
        (self.t / "x2026" / ".mezhi.json").write_text('{"min": 1, "max": null}')
        z = m.doc_mezhi()
        self.assertEqual((z[2027], z[2026]), ((142295375, 150000000), m.DOC_MEZHI[2026]))

    def test_chas(self):
        self.assertEqual((E.kyiv(None), bool(re.fullmatch(r"\d\d\.12\.2026 \d\d:\d\d", E.kyiv(E.utc_ts("2026-12-21T12:00:00Z"))))), ("?", True))
        self.assertEqual([E.utc_ts(x) for x in ("2026-12-21 12:00:00", "2026-12-21T14:00:00+02:00", "Mon, 21 Dec 2026 12:00:00 GMT")], [E.utc_ts("2026-12-21T12:00:00Z")] * 3)
        self.assertEqual([E.utc_ts(x) for x in ("", None, "вчора")], [None] * 3)


class Suddia(unittest.TestCase):
    def test_riven(self):
        t, s, n = "tochnyi", "skorochenyi", "nepovnyi"
        for q, v, ochik in (
                ("Вигадько С. В.", "Вигадько С.В.", t), ("С. В. Вигадько", "Вигадько С. В.", t), ("Вигадько СВ", "Вигадько С. В.", t), ("Вигадько Сергій Володимирович", "Сергій Володимирович Вигадько", t), ("Вигадько Сергій Володимирович", "Вигадько С. В.", s),
                ("Вигадько С. В.", "Сергій Володимирович Вигадько", s), ("Вигадько", "Вигадько С. В.", n), ("Вигадько С.", "Вигадько С. В.", n), ("Вигадько С. В.", "Вигадько С.", n), ("Вигадько С.", "Вигадько С.", n), ("Вигадько С. В.", "Вигадько", n), ("Вигадько Сергій", "Вигадько С. В.", n),
                ("Вигадько Сергій", "Вигадько С.", n), ("Вигадько Сергій", "Сергій Вигадько", n), ("Вигадько С. В.", "Вигадько С. А.", None), ("Вигадько С. В.", "Вигадько СА", None), ("Вигадько С. В.", "Вовченко С. В.", None), ("Вигадько Сергій Володимирович", "Вигадько Степан Вікторович", None),
                ("Вигадько А.", "Вигадько С. В.", None), ("Мар’яна О. П.", "Мар'яна О. П.", t), ("", "Вигадько С. В.", None), ("Вигадько С. В.", None, None)):
            with self.subTest(f"{q} | {v}"):
                self.assertEqual((E.judge_riven(q, v), E.judge_match(q, v)), (ochik, ochik is not None))

    def test_kilka_i_hrupy(self):
        self.assertEqual([E.riven_zapytu(q, "Вигадько С. В.") for q in ("Іванов І. І.; Вигадько", "Вигадько; Вигадько С. В.", "Вигадько С. В.; Вигадько", "Іванов І. І.", "", None)], ["nepovnyi", "tochnyi", "tochnyi", None, None, None])
        g = E.hrupuvaty_pib(["Вигадько С. В.", "Вигадько Сергій Володимирович", "Вигадько С.", "Вигадько Степан Вікторович", "Іванов І. І."])
        self.assertEqual([(x["zapysy"], x["neodnoznachno"]) for x in g],
                         [(["Вигадько С. В.", "Вигадько Сергій Володимирович"], True), (["Вигадько С."], True), (["Вигадько Степан Вікторович"], True), (["Іванов І. І."], False)])


R = ["900", "2606", "5", "2", "100", "757/1/24-к", "2024-05-01 00:00:00+03", "2024-05-02 00:00:00+03", "Вигадько С. В.", "https://od.reyestr.court.gov.ua/files/1.rtf", "1", "2024-05-03 00:00:00+03"]


def dok(i, **k):
    d = dict(zip(T.COLS, R), doc_id=str(i), doc_url=f"https://od.reyestr.court.gov.ua/files/{i}.rtf", **k)
    return [d[c] for c in T.COLS]


RYADKY = {
    2024: [dok(900), dok(120000001, court_code="4824", justice_kind="1", judgment_code="3", cause_num="757/1/24-ц", adjudication_date="2024-05-02 00:00:00+03", judge="Вигадько Сергій Володимирович"),
           dok(120000002, category_code="200", cause_num="757/2/24", adjudication_date="2024-05-03 00:00:00+03", judge="Вигадько С. А."), dok(120000003, status="0", cause_num="757/3/24-к"), dok(120000004, judge="Вигадько С.", cause_num="990S\u0421G\u0421/4/24")],
    2025: [dok(900, judge="Вигадько С. В.", receipt_date="2025-01-02 00:00:00+03"), dok(125000001, court_code="0999", cause_num="757/1/24–к", adjudication_date="2025-05-03 00:00:00+03", judge="Іванов І. І.")],
}

DOVIDNYKY = {
    "courts.csv": [["court_code", "name", "instance_code", "region_code"], ["2606", "Печерський районний суд міста Києва", "3", "26"], ["4824", "Київський апеляційний суд", "2", "26"], ["0310", "Горішньоплавнівський міський суд Полтавської області", "3", "16"],
    ["0311", "Котовський міськрайонний суд Одеської області", "3", "16"], ["0312", "Київський районний суд м. Одеси", "3", "16"]],
    "judgment_forms.csv": [["judgment_code", "name"], ["5", "Ухвала"], ["3", "Рішення"]], "justice_kinds.csv": [["justice_kind", "name"], ["1", "Цивільне"], ["2", "Кримінальне"]],
    "cause_categories.csv": [["category_code", "name"], ["100", "Інше"], ["200", "Друга"]]}


class Vybirka(T.Base):
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(T, "DOCS", RYADKY), mock.patch.dict(T.DICTS, DOVIDNYKY):
            super().setUpClass()

    def pusk(self, *argv, dod=(), sjohodni=None):
        """→ (рядки, модуль із попередженнями й журналом, код зупинки)."""
        m, out = modul(self.cache), os.path.join(self.work, "v.tsv")
        for f in Path(self.work).glob("v.tsv*"):
            f.unlink()
        kod = None
        if sjohodni:
            m.kyiv_now, m.this_year = lambda: sjohodni, lambda: sjohodni.year
        with mock.patch.object(sys, "argv", ["edrsr.py", *argv, "--local", self.local, "--out", out, *dod]), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                m.main()
            except SystemExit as e:
                kod = e.code
        return (self.read("v.tsv") if os.path.exists(out) else None), m, kod

    def meta(self, *argv, roky="2024-2025"):
        rows, m, kod = self.pusk("meta", *(["--years", roky] if roky else []), *argv)
        self.assertIsNone(kod)
        self.m = m
        return [int(r["doc_id"]) for r in rows]

    def test_poriadok(self):
        self.assertEqual([r["adjudication_date"] for r in self.pusk("meta", "--years", "2024-2025", "--court", "2606,4824,999")[0]], ["2024-05-01", "2024-05-01", "2024-05-02", "2024-05-03", "2025-05-03"])

    def test_filtry(self):
        a, b, c, d, e = 120000001, 120000002, 120000003, 120000004, 125000001
        for argv, ochik in (
                (("--court", "2606"), [900, d, b]), (("--court", "4824,2606"), [900, d, a, b]), (("--court", "999"), [e]), (("--kind", "1"), [a]), (("--kind", "1, 2", "--court", "4824"), [a]), (("--form", "3"), [a]), (("--cat", "200"), [b]), (("--instance", "2"), [a]),
                (("--instance", "2,3"), [900, d, a, b]), (("--from", "2024-05-02", "--to", "03.05.2024"), [a, b]), (("--to", "2024-05-01"), [900, d]), (("--from", "2025-05-03"), [e]), (("--case", "757/1/24"), [900, a, e]), (("--case", "757/1/24—к"), [900, a, e]), (("--case", "757/%/24"), [b]), (("--case", "757/%/24,757/1/24"), [900, a, b, e]),
                (("--case", "990SCGC/4/24"), [d]), (("--judge-like", "вигадько с."), [900, d, b]), (("--judge", "Вигадько С. В."), [900, d, a]), (("--judge", "Вигадько Сергій Володимирович", "--court", "4824"), [a]), (("--judge", "Вигадько С. А.; Іванов"), [d, b, e]), (("--judge", "Немає"), []),
                (("--court-name", "Печерський"), [900, d, b]), (("--court-name", "Київський апеляційний; Печерський"), [900, d, a, b]), (("--include-removed", "--court", "2606"), [900, c, d, b])):
            with self.subTest(argv):
                self.assertEqual(sorted(self.meta(*argv)), sorted(ochik))
        self.assertEqual(self.meta("--case", "757/1/24", roky="2025"), [900, e])
        self.assertEqual(self.meta("--case", "757/1/24", roky=None), [900, a, e])                # рік — з номера справи

    def test_zapyt_nomer(self):
        """4.9.0 (повний аудит 23.12.2026, № 2): різні записи того самого номера — однаковий результат."""
        etalon = self.meta("--case", "757/1/24-к")
        self.assertEqual(etalon, [900, 120000001, 125000001])
        for z in ("№ 757/1/24-к", "№757/1/24-к", "справа № 757/1/24-к", "у справі № 757/1/24", "«757/1/24-к»", "757/1/24-к;", "757/1/24;757/1/24-к"):
            self.assertEqual(self.meta("--case", z), etalon, z)
            self.assertEqual([x for x in self.m.UVAGA if "не знайдено" in x], [], z)
        dvi = sorted(self.meta("--case", "757/1/24,990SCGC/4/24"))
        for z in ("757/1/24;990SCGC/4/24", "№ 757/1/24; № 990SCGC/4/24"):
            self.assertEqual(sorted(self.meta("--case", z)), dvi, z)

    def test_zapyt_nul_ne_movchaznyi(self):
        """№ 3: номери без документів названо поіменно; № 6: рік чотирма цифрами, номер провадження — підказка."""
        self.assertTrue(self.meta("--case", "757/1/24, 757/999/24"))
        self.assertTrue(any("757/999/24" in x and "757/1/24" not in x for x in self.m.UVAGA), self.m.UVAGA)
        for z, slovo in (("757/1/2024-к", "«757/1/24-к»"), ("1-кс/757/1/24", "номер провадження")):
            self.assertEqual(self.meta("--case", z), [], z)
            self.assertTrue(any(slovo in x for x in self.m.UVAGA), (z, self.m.UVAGA))
        for a in (("--case", "абв"), ("--case", ""), ("--court", "2606", "--judge", ""), ("--court", "2606", "--judge", "С.В.")):
            self.assertIsInstance(self.pusk("meta", "--years", "2024-2025", *a)[2], str, a)

    def test_zapyt_daty(self):
        self.assertEqual(self.meta("--from", "2024-05-03", "--to", "2024-05-02"), self.meta("--from", "2024-05-02", "--to", "2024-05-03"))
        self.meta("--from", "2024-05-03", "--to", "2024-05-02")
        self.assertTrue(any("пізніша" in x for x in self.m.UVAGA))

    def test_zapyt_funktsii(self):
        for n in ("990SCGC/16/25", "1-кп-2223/24", "10/б-711", "2-1234/2010", "757/%/24"):
            self.assertEqual(E.nomery_zapytu("справа № " + n), ([n], []), n)
            self.assertEqual(E.pidkazka_nomera(n), "", n)

    def test_zapyt_verkhovnyi_sud(self):
        """№ 4: код 9901 — лише 2017–2018 роки; попередження називає коди чинних судів."""
        con = E.need("duckdb").connect()
        con.execute("CREATE TABLE courts (court_code VARCHAR, name VARCHAR)")
        con.executemany("INSERT INTO courts VALUES (?, ?)", [("9901", "Верховний Суд"), ("9999", "Верховний Суд України"), ("9991", "Вищий адміністративний суд України"),
                                                             ("9921", "Касаційний адміністративний суд Верховного Суду"), ("9951", "Велика Палата Верховного Суду")])
        m = modul()
        self.assertEqual(m.resolve_court_names(con, "Верховний Суд"), ["9901"])
        self.assertTrue(any("9921,9951" in x and "9991" not in x for x in m.UVAGA), m.UVAGA)
        m = modul()
        self.assertEqual(m.resolve_court_names(con, "Велика Палата"), ["9951"])
        self.assertEqual(m.UVAGA, [])

    def test_zapyt_vyraz(self):
        with self.assertRaises(SystemExit) as x:
            E.cmd_grep(types.SimpleNamespace(pattern="(а", case_sensitive=False))
        self.assertIn("Неправильний регулярний вираз", str(x.exception))

    def test_rekvizyty(self):
        """Рядок вибірки: назви з довідників, найновіша версія документа, адреса давнього документа — пошук за номером."""
        rows, m, _ = self.pusk("meta", "--years", "2024-2025", "--case", "757/1/24")
        self.assertEqual(rows[0], {
            "doc_id": "900", "cause_num": "757/1/24-к", "adjudication_date": "2024-05-01", "receipt_date": "2025-01-02", "judge": "Вигадько С. В.", "court_code": "2606", "court_name": "Печерський районний суд міста Києва", "judgment_code": "5",
            "judgment_form": "Ухвала", "justice_kind": "2", "justice_kind_name": "Кримінальне", "category_code": "100", "category_name": "Інше", "status": "1", "doc_url": "https://od.reyestr.court.gov.ua/files/900.rtf",
            "web_url": "https://reyestr.court.gov.ua/?reg_numb=900", "archive_year": "2025", "date_publ": "2024-05-03"})
        self.assertEqual(rows[1]["web_url"], "https://reyestr.court.gov.ua/Review/120000001")
        self.assertTrue(any("для 1 давніх документів" in u for u in m.UVAGA))
        p = json.loads(Path(self.work, "v.tsv.pidsumok.json").read_text(encoding="utf-8"))
        self.assertEqual((p["dokumentiv"], p["vylucheno_status0"], p["roky"]), (3, 0, [2024, 2025]))
        d = Path(self.work, "v.tsv.dzherela.txt").read_text(encoding="utf-8")
        self.assertEqual([x in d for x in ("2024", "2025", "edrsr_data_2024.zip")], [True] * 3)

    def test_nevidomyi_kod_484(self):
        """Префікс справи замість коду суду, назва форми замість коду: «0 документів» — лише з попередженням."""
        for a in (("--court", "757"), ("--form", "ухвала"), ("--kind", "7"), ("--cat", "9"), ("--instance", "перша")):
            with self.subTest(a):
                self.assertEqual(self.meta("--court", "2606", *a) if a[0] != "--court" else self.meta(*a), [])
                self.assertEqual([u.split(":")[0] for u in self.m.UVAGA], [f"{a[0]} {a[1].zfill(4) if a[0] == '--court' else a[1]}"])
        for a in (("--court", "2606"), ("--court", "999"), ("--court", "4824", "--form", "3", "--kind", "1", "--instance", "2")):       # 0999 — у документах є, у довіднику немає
            self.meta(*a)
            self.assertFalse(any("такого коду немає" in u for u in self.m.UVAGA), a)

    def test_poperedzhennia_pro_osobu(self):
        self.meta("--judge", "Вигадько")
        u = "\n".join(self.m.UVAGA)
        self.assertIn("неповний збіг ПІБ (лише прізвище чи частина ініціалів)", u)
        self.assertRegex(u, r"належать щонайменше [23] різним суддям|можливі тезки")
        self.meta("--judge", "Вигадько С. В.")
        self.assertIn("неповний збіг ПІБ (лише прізвище чи частина ініціалів): Вигадько С. — 1. ", "\n".join(self.m.UVAGA))
        z = json.loads(Path(self.work, "v.tsv.pidsumok.json").read_text(encoding="utf-8"))["suddia_zapysy"]
        self.assertEqual({x["zapys"]: (x["dokumentiv"], x["zbig"]) for x in z}, {"Вигадько С. В.": (1, "точний"), "Вигадько Сергій Володимирович": (1, "скорочений"), "Вигадько С.": (1, "неповний")})
        self.meta("--court", "2606", "--judge", "Вигадько С. А.")
        self.assertNotIn("можливі тезки", "\n".join(self.m.UVAGA))

    def test_vylucheni_i_napysannia(self):
        self.assertEqual(self.meta("--case", "757/3/24"), [])
        self.assertIn("ще 1 документів за цими умовами — без загального доступу (status 0", self.m.UVAGA[0])
        self.meta("--case", "990SCGC/4/24")
        self.assertIn("номер справи в реєстрі записано іншими літерами, ніж у запиті (у [дужках] — кириличні): 990S[С]G[С]/4/24", "\n".join(self.m.UVAGA))
        self.meta("--case", "757/2/24")
        self.assertEqual(self.m.UVAGA, [])

    def test_nazva_sudu(self):
        """Стара й нова назви суду — той самий код; неоднозначна чи невідома назва — зупинка."""
        def sud(n):
            rows, m, kod = self.pusk("meta", "--years", "2024", "--court-name", n)
            return kod or next(x for x in m.ZHURNAL if x.startswith("Суд: ") and " → " in x)[-4:]
        for n, ochik in (("Комсомольський міський суд Полтавської", "0310"), ("Горішньоплавнівський", "0310"), ("Подільський міськрайонний суд Одеської області", "0311"), ("Котовський", "0311"), ("Київський районний суд міста Одеси", "0312"), ("київський апеляційний", "4824")):
            self.assertEqual(sud(n), ochik, n)
        self.assertIn("відповідає кільком судам", sud("Київ"))
        self.assertIn("не знайдено в довіднику", sud("Немає такого"))

    def test_tezky(self):
        """Різні повні ПІБ, різні ініціали, той самий запис у кількох судах — кожне зі своїм попередженням."""
        def r(i, judge, sud="2606"):
            return dok(120001000 + i, judge=judge, court_code=sud, cause_num=f"1/{i}/24")
        dani = [r(1, "Коваль Іван Петрович"), r(2, "Коваль Ігор Павлович"), r(3, "Мельник І. П."), r(4, "Мельник І. О."), r(5, "Бондар А. А."), r(6, "Бондар А. А.", "4824"), r(7, "Бондар А. А.", "4824"), r(8, "Шевчук О. О."), r(9, "Шевчук О. О.")]
        loc = tempfile.mkdtemp(dir=self.tmp)
        T.make_zip(os.path.join(loc, "edrsr_data_2024.zip"), 2024, rows=dani)
        with mock.patch.object(type(self), "local", loc), mock.patch.object(type(self), "cache", loc + "_k"):
            for judge, ochik in (("Коваль", "кілька різних повних ПІБ судді — можливі тезки"), ("Мельник", "записи ПІБ, що збіглися, належать щонайменше 2 різним суддям (різні ініціали): Мельник І. О. — 1; Мельник І. П. — 1"),
                                 ("Бондар А. А.", "запис «Бондар А. А.» є в 2 судах — це можуть бути різні судді (або відрядження): 4824 — 2; 2606 — 1".replace("4824", "Київський апеляційний суд").replace("2606", "Печерський районний суд міста Києва"))):
                self.meta("--judge", judge, roky="2024")
                u = [x for x in self.m.UVAGA if "неповний збіг" not in x]
                self.assertEqual((len(u), re.sub(r"(належать.*?: )(.*?)(; )(.*?)(\. Вк)", lambda z: z[1] + "; ".join(sorted((z[2], z[4]))) + z[5], u[0])[:len(ochik)]), (1, ochik))
            self.meta("--judge", "Шевчук О. О.", roky="2024")
            self.assertEqual(self.m.UVAGA, [])

    def test_courts(self):
        """Команда courts: код за назвою (зокрема старою), за кодом і за префіксом справ; префікс — найчастіший."""
        def courts(*a):
            m, o = modul(self.cache), io.StringIO()
            with mock.patch.object(sys, "argv", ["edrsr.py", "courts", "--year", "2024", "--local", self.local, *a]), contextlib.redirect_stdout(o):
                m.main()
            return [x.split("\t") for x in o.getvalue().splitlines()[1:]]
        for _ in range(2):                                                                  # вдруге — з файла префіксів
            self.assertEqual(courts("--name", "Печерський"), [["2606", "Печерський районний суд міста Києва", "Перша", "м. Київ", "757", "100.0", "2024"]])
        self.assertEqual([x[0] for x in courts("--name", "Комсомольський міський")], ["0310"])
        self.assertEqual([x[0] for x in courts("--code", "310, 4824")], ["0310", "4824"])
        self.assertEqual([x[0] for x in courts("--prefix", "757")], ["2606", "4824"])
        self.assertEqual((courts("--name", "Немає"), len(courts())), ([], 5))

    def test_doc(self):
        rows, m, _ = self.pusk("doc", "--years", "2024-2025", "--id", "900, №125000001; https://reyestr.court.gov.ua/Review/120000003, щось, 777, 900")
        self.assertEqual(sorted(r["doc_id"] for r in rows), ["120000003", "125000001", "900"])
        u = "\n".join(m.UVAGA)
        for x in ("не розпізнано як doc_id (1 з 6 елементів запиту): щось", "doc_id 777, 900: для номерів до 23,9 млн", "1 із знайдених документів — без загального доступу"):
            self.assertIn(x, u)
        self.assertEqual(m.MEZHI["ne_znaideno"]["doc_id"], ["777"])
        self.assertTrue(any(x.startswith("Знайдено 3 з 4") and x.endswith("не знайдено: 777") for x in m.ZHURNAL), m.ZHURNAL)

    def test_nove_z_arkhiviv(self):
        """Без індексу: архіви минулого й поточного року; підтверджено лише до останньої дати оприлюднення в них."""
        import datetime as dt
        rows, m, _ = self.pusk("nove", "--vid", "2024-05-01", "--court", "2606,4824,999", sjohodni=dt.datetime(2025, 5, 5))
        self.assertEqual(sorted(r["doc_id"] for r in rows), sorted(str(x) for x in (900, 120000001, 120000002, 120000004, 125000001)))
        self.assertEqual([r["archive_year"] for r in rows if r["doc_id"] == "900"], ["2025"])
        d = m.MEZHI["dni"]
        self.assertEqual((d["pidtverdzheno"], d["ne_pidtverdzheno"]), (["2024-05-01", "2024-05-03"], ["2024-05-04", "2025-05-05"]))
        self.assertTrue(any(u.startswith("без індексу перевірено лише архіви 2024–2025 років") for u in m.UVAGA), m.UVAGA)

    def test_zatrymka(self):
        """Показники судді й інших суддів — окремо за видом і формою; медіана, p90, максимум і частка — за означенням."""
        self.assertEqual(E._stat([None, 10, 0, 20, 40, 30], 20), {"dokumentiv": 5, "mediana": 20, "p90": 36.0, "max": 40, "chastka_ponad_porih": 40.0})
        self.assertEqual((E._stat([], 1), E._stat([3, 4], 3)["mediana"], E._stat([7], 7)["p90"]), ({"dokumentiv": 0}, 3.5, 7))
        dani = [dok(120001000 + i, judge=su, justice_kind=v, judgment_code=f, cause_num=f"1/{i}/24", receipt_date=f"2024-05-{1 + d:02d} 00:00:00+03")
                for i, (su, v, f, d) in enumerate((("Вигадько С. В.", "1", "3", 1), ("Вигадько С. В.", "1", "3", 2), ("Вигадько С. В.", "1", "3", 11), ("Вигадько С. В.", "2", "5", 4), ("Іванов І. І.", "1", "3", 5), ("Іванов І. І.", "1", "3", 7)))]
        loc = tempfile.mkdtemp(dir=self.tmp)
        with mock.patch.dict(T.DICTS, DOVIDNYKY):
            T.make_zip(os.path.join(loc, "edrsr_data_2024.zip"), 2024, rows=dani)
        with mock.patch.object(type(self), "local", loc), mock.patch.object(type(self), "cache", loc + "_k"):
            _, m, kod = self.pusk("zatrymka", "--years", "2024", "--court", "2606", "--judge", "Вигадько С. В.", "--min-dok", "1", "--porih", "4")
        self.assertIsNone(kod)
        p = json.loads(next(x for x in Path(self.work).glob("v.tsv*pidsumok.json") if "za_vydom" in x.read_text(encoding="utf-8")).read_text(encoding="utf-8"))
        z = {(x["vyd"], x["forma"]): (x["suddia"], x["inshi"]) for x in p["za_vydom_i_formoiu"]}
        self.assertEqual(z, {("Цивільне", "Рішення"): (E._stat([1, 2, 11], 4), E._stat([5, 7], 4)), ("Кримінальне", "Ухвала"): (E._stat([4], 4), {"dokumentiv": 0})})
        self.assertEqual((p["suddia"], p["inshi"], p["mezha_danykh"]), (E._stat([1, 2, 4, 11], 4), E._stat([5, 7], 4), "2024-05-12"))
        self.assertEqual(p["nepovni_misiatsi"], ["2024-05"])
        self.assertTrue(any("для місяців ухвалення 2024-05 пізні надходження" in u for u in m.UVAGA))
        with mock.patch.object(type(self), "local", loc), mock.patch.object(type(self), "cache", loc + "_k"):
            for suddia, min_dok, misce in (("Вигадько С. В.", 1, 2), ("Іванов І. І.", 1, 1), ("Іванов І. І.", 2, 1), ("Іванов І. І.", 3, None)):
                _, m, _ = self.pusk("zatrymka", "--years", "2024", "--court", "2606", "--judge", suddia, "--min-dok", str(min_dok))
                z = [x for x in m.ZHURNAL if "місце судді за медіаною" in x]
                self.assertEqual([re.search(r"однакове місце\): (\d+)", x)[1] for x in z], [str(misce)] if misce else [])
                self.assertEqual(any("менше порогу 3: місце в рейтингу не обчислюється" in u for u in m.UVAGA), misce is None)

    def test_fail_sprav_484(self):
        """Перелік справ у будь-якому записі — усі номери; таблиця без колонки з номерами — зупинка, а не «0 документів»."""
        f = os.path.join(self.work, "s.txt")
        dva = ["757/1/24-к", "757/2/24"]
        for vmist, ochik in (
                ("757/1/24-к\n757/2/24\n757/1/24-к\n", dva), ("757/1/24-к, 757/2/24", dva), ("757/1/24-к;757/2/24\n", dva), ("757/1/24-к\t757/2/24", dva), ("757/1/24-к;757/2/24\n757/3/24;\n", [*dva, "757/3/24"]), ("\ufeffcase_number\tx\n757/1/24-к\t1/2\n\n757/2/24\t3\n", dva),
                ('"№";"Номер справи"\n"1";"757/1/24-к"\n"2";"757/2/24"\n', dva), ("x,Справа\n1,757/1/24-к\n2,757/2/24\n", dva), ('sprava\tuch\n757/1/24-к\t"Іванов\nПетро 5/5"\n757/2/24\tА\n', dva), ('cause_num\tuch\n757/1/24-к\t"Альфа\n757/2/24\tА\n', dva),
                ("757/1/24-к;Іванов\n757/2/24;Петренко\n", dva), ("назва;x\n757/1/24-к;1\n757/2/24;2\n", dva), ("2-98-09;А\n", ["2-98-09"]), ("\n", []),
                # 4.8.6: пробіл між номерами; лапки без ком; примітка після одного номера лишається як є
                ("757/1/24-к 757/2/24\n", dva), ('"757/1/24-к"\n«757/2/24»\n', dva), ("case_number\tx\n757/1/24-к  757/2/24\t1\n", dva), ("757/1/24 -к\n", ["757/1/24 -к"]),
                # 4.8.7: два номери через кому в клітинці; заголовок CSV зі скісною рискою; «справа №»
                ("case_number\tx\n757/1/24-к, 757/2/24\t1\n", dva), ("№ з/п,Номер справи\n1,757/1/24-к\n2,757/2/24\n", dva), ("справа № 757/1/24-к\n№757/2/24\n", dva)):
            with self.subTest(vmist):
                with open(f, "w", encoding="utf-8") as h:
                    h.write(vmist)
                self.assertEqual(E.spravy_z_failu(f), ochik)
        for vmist in ("№;суд\n1;Печерський\n", "1;2\n3;4\n"):
            with open(f, "w", encoding="utf-8") as h:
                h.write(vmist)
            with self.assertRaises(SystemExit) as e:
                E.spravy_z_failu(f)
            self.assertIn("немає колонки з номерами справ", str(e.exception.code))
        with open(f, "w", encoding="utf-8") as h:
            h.write("757/1/24-к, 757/2/24")
        self.assertEqual(self.meta("--case-file", f), [900, 120000001, 120000002, 125000001])



class Vydacha(unittest.TestCase):
    """doc і nove за індексом у справжньому форматі: які дні й частини перевірено, хто потрапив у вибірку, що названо непідтвердженим."""

    SJOHODNI = "2026-12-16"                                                                # середа
    DNI = ["2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"]           # 12–13.12 — вихідні

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)

    def ix(self, zminy=None, arkhiv=None, vik=1, bez=()):
        import duckdb
        con, z = duckdb.connect(), E.time.time()
        ch = {}
        riadky = {
            "potochna": [(140000001, "2026-12-10", {}), (140000002, "2026-12-14", dict(court_code="4824", justice_kind="1", judgment_code="3", judge="Вигадько Сергій Володимирович", cause_num="757/2/26")),
                         (140000003, "2026-12-15", dict(status="0")), (140000004, "2026-12-15", dict(judge="Вигадько С. А.", cause_num="757/4/26")), (140000005, "2026-12-16", dict(judge="Іванов І. І.", cause_num="757/5/26"))],
            "arkhiv": [(120000009, "2026-12-14", dict(cause_num="757/9/24", judge="Іванов І. І."))]}
        for n, roky in (("potochna", [2025, 2026]), ("arkhiv", list(range(2006, 2025)))):
            d = self.t / "ix" / n[0]
            d.mkdir(parents=True, exist_ok=True)
            for f, (kol, *r) in {"courts": (("court_code", "name", "instance_code", "region_code"), ("2606", "Печерський районний суд міста Києва", "3", "26"), ("4824", "Київський апеляційний суд", "2", "26")),
                                 "judgment_forms": (("judgment_code", "name"), ("5", "Ухвала"), ("3", "Рішення")), "justice_kinds": (("justice_kind", "name"), ("1", "Цивільне"), ("2", "Кримінальне")),
                                 "cause_categories": (("category_code", "name"), ("100", "Інше")), "regions": (("region_code", "name"), ("26", "м. Київ")), "instances": (("instance_code", "name"), ("3", "Перша"), ("2", "Апеляційна"))}.items():
                (d / (f + ".csv")).write_text("\n".join("\t".join(x) for x in (kol, *r)) + "\n", encoding="utf-8")
            hrupy = {}
            for i, den, k in riadky[n]:
                x = dict(zip(T.COLS, dok(i, **k)), date_publ=den + " 00:00:00+02", archive_year=str(roky[-1]))
                x["k"] = E.case_key(x["cause_num"])
                for f in (f"novi_{den}", f"doc_{i // 10 ** 6:04d}", f"sprava_{E.ix_shard(x['k'], 4):03d}"):
                    hrupy.setdefault(f, []).append(x)
            for f, rr in hrupy.items():
                kol = ["doc_id", "k"] if f.startswith("doc_") else list(rr[0])
                con.execute("COPY (SELECT * FROM (VALUES " + ",".join("(" + ",".join(E.sq(str(r[c])) for c in kol) + ")" for r in rr) + f") t({','.join(kol)})) TO '{d}/{f}.parquet' (FORMAT parquet)")
            dni = sorted({r[1] for r in riadky[n]} | (set(self.DNI) if n == "potochna" else set()))
            for den in dni:
                if f"novi_{den}" not in hrupy:
                    con.execute(f"COPY (SELECT * FROM read_parquet('{d}/novi_{riadky[n][0][1]}.parquet') WHERE false) TO '{d}/novi_{den}.parquet' (FORMAT parquet)")
            ch[n] = dict(chastyna=n, zibrano="2026-12-16T01:00", zibrano_utc=z - vik * 3600, tag=n[0], roky=roky, dzherela={}, shardiv=4, grup=4, doc_krok=10 ** 6, kliuch_versiia=E.KLIUCH_VERSIIA, novi_dni=dni, dni_dzherela=dni,
                         novi_vid="2026-12-10", novi_do=self.SJOHODNI, porozhni=[f"sprava_{x:03d}.parquet" for x in range(4)] + ["doc_0140.parquet", "doc_0120.parquet"], doc_bloky=[116, 124] if n == "arkhiv" else [124, 145])
            ch[n]["files"] = {x.name: {"size": x.stat().st_size, "sha256": E.sha256_failu(x)} for x in d.iterdir()}
            ch[n]["porozhni"] = [x for x in ch[n]["porozhni"] if x not in ch[n]["files"]]
        ch["potochna"].update(zminy or {})
        ch["arkhiv"].update(arkhiv or {})
        for x in bez:
            del ch[x]
        (self.t / "ix/meta.json").write_text(json.dumps({"format": 1, "chastyny": ch}), encoding="utf-8")

    def pusk(self, *argv):
        """→ (doc_id вибірки або текст зупинки, модуль, підсумок)."""
        import datetime as dt
        m, out = modul(self.t / "kesh"), self.t / "v.tsv"
        for f in self.t.glob("v.tsv*"):
            f.unlink()
        m.kyiv_now = lambda: dt.datetime.fromisoformat(self.SJOHODNI + "T10:00:00")
        with mock.patch.dict(os.environ, EDRSR_INDEKS=str(self.t / "ix")), mock.patch.object(sys, "argv", ["edrsr.py", *argv, "--out", str(out)]), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            m.INDEKS = str(self.t / "ix")
            m.year_dir = self.rik_nemaie
            m.prefetch = lambda *a: None
            try:
                m.main()
            except SystemExit as e:
                return str(e.code), m, None
        with open(out, encoding="utf-8", newline="") as f:
            self.rows = list(csv.DictReader(f, delimiter="\t"))
        with open(str(out) + ".pidsumok.json", encoding="utf-8") as f:
            return [int(r["doc_id"]) - 14 * 10 ** 7 for r in self.rows], m, json.load(f)

    def rik_nemaie(self, y, local=None):
        sys.exit(f"архів {y}")

    def test_nove_filtry(self):
        """Усі документи періоду з обох частин за датою оприлюднення; кожен фільтр звужує саме за своїм полем."""
        self.ix()
        a = 120000009 - 14 * 10 ** 7
        for argv, ochik in (((), [1, a, 2, 4, 5]), (("--court", "2606"), [1, a, 4, 5]), (("--court", "4824, 2606"), [1, a, 2, 4, 5]), (("--court-name", "Київський апеляційний"), [2]), (("--kind", "1"), [2]), (("--kind", "1, 2"), [1, a, 2, 4, 5]),
                            (("--form", "3"), [2]), (("--case", "757/2/26"), [2]), (("--case", "757/2/26-ц,757/9/24"), [a, 2]), (("--case", "757/%/26"), [2, 4, 5]), (("--case", "757/%/26,757/9/24"), [a, 2, 4, 5]), (("--judge", "Вигадько С. В."), [1, 2]),
                            (("--judge", "Петренко"), []), (("--include-removed",), [1, a, 2, 3, 4, 5]), (("--vid", "2026-12-14"), [a, 2, 4, 5]), (("--vid", "15.12.2026"), [4, 5]), (("--dniv", "1"), [5]), (("--dniv", "2"), [4, 5])):
            with self.subTest(argv):
                r, m, p = self.pusk("nove", *(() if "--vid" in argv or "--dniv" in argv else ("--vid", "2026-12-10")), *argv)
                self.assertEqual(r, ochik)
                self.assertEqual((p["dokumentiv"], p["pidtverdzheno_do"], p["nastupnyi_vid"]), (len(ochik), "2026-12-16", "2026-12-17"))
                self.assertEqual(any("без загального доступу (status 0" in u for u in m.UVAGA), argv in ((), ("--court", "2606"), ("--court", "4824, 2606"), ("--kind", "1, 2"), ("--judge", "Вигадько С. В."), ("--vid", "2026-12-14"), ("--vid", "15.12.2026"), ("--dniv", "2")))
        self.assertEqual({k: self.rows[0][k] for k in ("court_name", "judgment_form", "date_publ", "archive_year")}, {"court_name": "Печерський районний суд міста Києва", "judgment_form": "Ухвала", "date_publ": "2026-12-15", "archive_year": "2026"})

    def test_nove_suddia(self):
        self.ix()
        _, m, p = self.pusk("nove", "--vid", "2026-12-10", "--judge", "Вигадько")
        self.assertEqual(sorted(x["zapys"] for x in p["suddia_zapysy"]), ["Вигадько С. А.", "Вигадько С. В.", "Вигадько Сергій Володимирович"])
        u = "\n".join(m.UVAGA)
        self.assertIn("неповний збіг ПІБ", u)
        self.assertIn("належать щонайменше двом різним особам", u)
        _, m, _ = self.pusk("nove", "--vid", "2026-12-10", "--judge", "Іванов І. І.")
        self.assertEqual(m.UVAGA, [])

    def test_nove_pokryttia(self):
        """Підтверджений період закінчується перед першим непідтвердженим днем; наступний запуск — саме з нього."""
        bez_16 = [d for d in self.DNI if d != self.SJOHODNI]
        for zminy, arkhiv, vid, ochik, dali in (
                ({}, {}, "2026-12-10", ["2026-12-10", "2026-12-16"], "2026-12-17"),
                (dict(novi_do="2026-12-15"), {}, "2026-12-10", ["2026-12-10", "2026-12-15"], "2026-12-16"),
                ({}, dict(novi_do="2026-12-14"), "2026-12-10", ["2026-12-10", "2026-12-14"], "2026-12-15"),
                (dict(novi_do="2026-12-15"), {}, "2026-12-16", None, "2026-12-16"),
                (dict(novi_dni=bez_16, dni_dzherela=bez_16), {}, "2026-12-10", None, None)):
            with self.subTest(zminy=zminy, arkhiv=arkhiv, vid=vid):
                self.ix(zminy, arkhiv)
                r, m, p = self.pusk("nove", "--vid", vid)
                if dali is None:                                                           # файл дня є, а в переліку днів його немає
                    self.assertIn("суперечність novi_dni і files", r)
                    continue
                d = p["mezhi_perevirky"]["dni"]
                self.assertEqual((d["zapytano"], d["pidtverdzheno"], p["nastupnyi_vid"], d["ne_pidtverdzheno"]), ([vid, self.SJOHODNI], ochik, dali, None if dali > self.SJOHODNI else [dali, self.SJOHODNI]))
                self.assertEqual(any("повноту перевірки не підтверджено" in u for u in m.UVAGA), dali <= self.SJOHODNI)
        self.ix(bez=["arkhiv"])
        r, m, p = self.pusk("nove", "--vid", "2026-12-10")
        self.assertEqual((r, p["mezhi_perevirky"]["dni"]["pidtverdzheno"], "arkhiv: частини немає, період не перевірено" in m.UVAGA), ([1, 2, 4, 5], None, True))
        self.ix({"dni_dzherela": self.DNI[1:]})
        self.assertIn("суперечність dni_dzherela", self.pusk("nove", "--vid", "2026-12-10")[0])

    def test_nove_mezhi(self):
        """Період ширший за вікно індексу, застаріла частина чи --svizhe — річні архіви або зупинка, а не часткова видача."""
        self.ix()
        r, m, _ = self.pusk("nove", "--vid", "2026-12-09")
        self.assertEqual(r, "архів 2025")
        self.assertIn("індекс зберігає дні оприлюднення лише з 2026-12-10", m.UVAGA[-1])
        self.assertEqual(self.pusk("nove", "--vid", "2026-12-10", "--svizhe")[0], "архів 2025")
        for argv, ochik in ((("--vid", "2026-12-09"), "індекс зберігає дні оприлюднення з 2026-12-10"), (("--vid", "2026-12-10", "--svizhe"), "несумісне")):
            self.assertIn(ochik, self.pusk("nove", *argv, "--dzherelo", "indeks")[0])
        self.assertIn("пізніше за сьогодні", self.pusk("nove", "--vid", "2026-12-17")[0])
        self.ix(vik=49)
        self.assertEqual(self.pusk("nove", "--vid", "2026-12-10")[0], "архів 2025")
        self.assertIn("недоступна чи застаріла", self.pusk("nove", "--vid", "2026-12-10", "--dzherelo", "indeks")[0])

    def test_doc_z_indeksu(self):
        self.ix()
        r, m, p = self.pusk("doc", "--id", "140000003,140000001,120000009")
        self.assertEqual((sorted(r), p["ne_znaideno"], p["vylucheno_status0"]), ([120000009 - 14 * 10 ** 7, 1, 3], [], 1))
        self.assertIn("1 із знайдених документів — без загального доступу (status 0), тексту немає", m.UVAGA)
        r, m, p = self.pusk("doc", "--id", "140000001,140000077", "--dzherelo", "indeks")
        self.assertEqual((r, p["ne_znaideno"], p["mezhi_perevirky"]["neperevireno"]["doc_id"]), ([1], ["140000077"], ["140000077"]))
        self.assertTrue(any("1 doc_id не знайдено в індексі (140000077)" in u for u in m.UVAGA))
        self.assertEqual(self.pusk("doc", "--id", "140000001,140000077")[0], "архів 2026")   # немає в індексі — далі архів року, до якого належить номер
        self.assertEqual(self.pusk("doc", "--id", "140000001", "--svizhe")[0], "архів 2026")
        self.ix(vik=49)
        self.assertEqual(self.pusk("doc", "--id", "140000001")[0], "архів 2026")
        self.assertIn("застаріла частина", self.pusk("doc", "--id", "140000001", "--dzherelo", "indeks")[0])
        self.assertEqual(self.pusk("doc", "--id", "120000009")[0], [120000009 - 14 * 10 ** 7])

    def test_doc_prohalyna(self):
        """Номер у прогалині між межами років — перевіряються обидва сусідні роки; невідомий номер — усі роки без меж."""
        self.ix(bez=["arkhiv"])
        for i, ochik in ((86739912, {2019, 2020}), (71349134, {2018}), (120000009, {2024})):
            m = modul(self.t / "kesh")
            m.this_year = lambda: 2026
            z = m.years_of_doc(i)
            nashi = []
            m.CACHE, m.SOURCE = str(self.t / "k2"), "dsa"

            def yd(y, local=None, nashi=nashi):
                nashi.append(y)
                d = self.t / f"r{y}"
                d.mkdir(exist_ok=True)
                if not (d / "documents.parquet").exists():
                    import duckdb
                    duckdb.connect().execute("COPY (SELECT " + ",".join(f"'1' AS {c}" for c in T.COLS) + f") TO '{d}/documents.parquet' (FORMAT parquet)")
                    for f in (self.t / "ix/p").glob("*.csv"):
                        (d / f.name).write_bytes(f.read_bytes())
                return str(d), "архів"
            m.year_dir, m.prefetch = yd, lambda *a: None
            with contextlib.redirect_stdout(io.StringIO()):
                m.cmd_doc(types.SimpleNamespace(id=str(i), years=None, local=None, out=str(self.t / "v.tsv")))
            with self.subTest(i, mezhi=z):
                self.assertLessEqual(ochik, set(nashi))
                self.assertEqual(m.MEZHI["ne_znaideno"], {"doc_id": [str(i)], "perevireni_roky_arkhiviv": nashi, "indeks": "не використано"})
                if z:
                    self.assertEqual(set(nashi), ochik)


class Spravy(unittest.TestCase):
    def test_kliuchi(self):
        self.assertEqual([E.case_key(x) for x in ("757/1/24—К", " 757 / 1/24", "757/1\u00ad/24-ц", "10/б-711", None)], ["757/1/24", "757/1/24", "757/1/24", "10/б-711", ""])
        self.assertEqual([E.sufiks_spravy(x) for x in ("757/1/24–К", "757/1/24", "10/б-711", None)], ["к", "", "", ""])

    def test_roky(self):
        y = E.this_year()
        for cs, pershyi in ((["757/1/24–к"], 2024), (["757/1/24 - к", "757/1/20"], 2020), (["757/1/05"], 2006), ([f"1/1/{(y + 1) % 100:02d}"], None if y + 1 - 100 < 2006 else y)):
            r = E.years_from_case(cs)
            self.assertEqual(r and (r[0], r[-1]), (pershyi or 2006, y), cs)
        for cs in (["757/1"], ["757/1/24", "без року"], []):
            self.assertIsNone(E.years_from_case(cs))

    def test_obiednannia(self):
        def r(n, v="2"):
            return {"cause_num": n, "justice_kind": v}
        m = modul()
        self.assertEqual({k: len(v) for k, v in m.obiednaty_spravy([r("1/1/24-к"), r("1/1/24"), r("1/2/24", ""), r("1/2/24-ц", "1")]).items()}, {"1/1/24": 2, "1/2/24": 2})
        self.assertEqual(m.UVAGA, [])
        self.assertEqual(sorted(m.obiednaty_spravy([r("1/1/24-к"), r("1/1/24-ц"), r("1/1/24")])), ["1/1/24##", "1/1/24#к#", "1/1/24#ц#"])
        self.assertIn("1 номерів справ збігаються без суфікса, але мають різні суфікси чи види судочинства", m.UVAGA[0])
        self.assertEqual(sorted(m.obiednaty_spravy([r("1/1/24", "1"), r("1/1/24", "2")])), ["1/1/24##1", "1/1/24##2"])


MOTYVY = "Суд, оцінивши докази, дійшов висновку. " * 20                     # ≈780 знаків
REZ = "УХВАЛИВ:\nСкаргу залишити без задоволення.\n"


class Teksty(unittest.TestCase):
    def vyd(self, t):
        v = modul().vyd_publikatsii(t)
        return v["publikatsiia"], v["motyvy_znakiv"], v["zghadky"]

    def test_vyd_publikatsii(self):
        """Лише вступна й резолютивна частини — не повний текст: висновок «мотивів немає» за ним робити не можна."""
        for t, ochik in (
                ("УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY + REZ, "povna"), ("УХВАЛА\nВ С Т А Н О В И Л А\n" + MOTYVY + "\nП О С Т А Н О В И Л А\nСкаргу відхилити.\n", "povna"), ("УХВАЛА\nВСТАНОВИВ:\nКоротко.\n" + REZ, "ne_vstanovleno"), ("УХВАЛА\n" + REZ, "ne_vstanovleno"),
                ("УХВАЛА\n(вступна та резолютивна частини)\n" + REZ, "skorochena"), ("УХВАЛА\nпроголошує вступну і резолютивну частини.\n" + REZ, "skorochena"), ("УХВАЛА\nУ порядку ч. 2 ст. 376 КПК вступна та резолютивна частини.\n" + REZ, "skorochena"),
                ("УХВАЛА\n" + REZ + "Повний текст ухвали буде складено 05.05.2025.\n", "skorochena"), ("УХВАЛА\n" + REZ + "Оголошення повного тексту відбудеться о 10:00.\n", "skorochena"),
                ("УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY + REZ + "Вступну та резолютивну частини проголошено 01.05.2025.\n", "povna"), ("УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY + REZ + "Якщо проголошено лише вступну та резолютивну частини, строк з дня вручення.\n", "povna"),
                ("УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY * 2 + REZ + "Повний текст буде складено.\n", "povna"), ("УХВАЛА\n(вступна та резолютивна частини)\nВСТАНОВИВ:\n" + MOTYVY * 2 + REZ, "ne_vstanovleno"),
                ("УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY + "УХВАЛИВ:\nС\n", "ne_vstanovleno"), ("УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY, "ne_vstanovleno"), ("УХВАЛА\n" + "Слово без заголовка. " * 150 + "Відповідно до закону.\n" + REZ, "povna"), ("УХВАЛА\n" + "Слово без заголовка. " * 150 + REZ, "ne_vstanovleno")):
            with self.subTest(t[:70] + "…" + t[-60:]):
                self.assertEqual(self.vyd(t)[0], ochik)
        self.assertEqual(self.vyd("УХВАЛА\nВСТАНОВИВ:\nАбв.\n" + REZ)[1], 4)
        t = "УХВАЛА\nВСТАНОВИВ:\nАпелянт цитує: «проголошує вступну та резолютивну частини».\n" + MOTYVY + REZ
        self.assertEqual(self.vyd(t)[0::2], ("povna", 1))

    def test_kandydat_povnoho(self):
        """Кандидат повного тексту — лише той самий суд, справа, дата й форма і схожа резолютивна частина."""
        rez = "УХВАЛИВ:\nСкаргу ОСОБА_{} на ухвалу слідчого судді від 01.05.2024 залишити без задоволення, а ухвалу — без змін.\n"
        r = [dict(doc_id=str(i), court_code="1", cause_num="1/1/24-к", adjudication_date="2024-05-01", judgment_code="5") for i in range(1, 7)]
        r[2]["court_code"], r[3]["adjudication_date"], r[4]["cause_num"] = "2", "2024-05-02", "1/2/24"
        teksty = ["УХВАЛА\n(вступна та резолютивна частини)\n" + rez.format(1) + " " * 5 + "Повний текст ухвали буде складено пізніше протягом п'яти днів. " * 3] + ["УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY + rez.format(7)] * 4 + ["УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY + "УХВАЛИВ:\nКлопотання прокурора задовольнити повністю й застосувати запобіжний захід.\n"]
        with tempfile.TemporaryDirectory() as t:
            m = modul()
            m.zberehty_teksty(t, list(zip(r, teksty)))
            p = m.publikatsii(t, r)
            self.assertEqual([x["publikatsiia"] for x in p.values()], ["skorochena"] + ["povna"] * 5)
            self.assertEqual([x["prydatnist_motyvy"] for x in p.values()], ["ni"] + ["tak"] * 5)
            self.assertEqual((len(p["1"]["kandydaty"]), p["1"]["kandydaty"][0][:3]), (2, "2 ("))
            self.assertEqual(m.pidsumok_publikatsii(p)["skorocheni_id"], ["1"])

    def test_poshuk_frahmentiv(self):
        """Фрагмент — дослівний, із заданим контекстом; --invert — лише за придатними текстами; без тексту — у попередженні."""
        m = modul()
        r = [dict(doc_id=str(i), cause_num=f"{i}/1/24", adjudication_date="2024-05-01", judgment_form="Ухвала", web_url=f"https://reyestr.court.gov.ua/Review/{i}", doc_url="") for i in range(1, 5)]
        with tempfile.TemporaryDirectory() as t:
            m.write_tsv(t + "/v.tsv", list(r[0]), [list(x.values()) for x in r])
            m.zberehty_teksty(t + "/tx", [(m.read_tsv(t + "/v.tsv")[i], x) for i, x in enumerate(("УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY + "Розумний\n строк  порушено.\n" + REZ, "УХВАЛА\nВСТАНОВИВ:\n" + MOTYVY + REZ, "УХВАЛА\n(вступна та резолютивна частини)\n" + REZ * 9))])

            def grep(**k):
                n = modul()
                n.cmd_grep(types.SimpleNamespace(**{**dict(pattern="розумн\\w* строк", inp=t + "/v.tsv", dir=t + "/tx", out=t + "/h.tsv", case_sensitive=False, invert=False, context=5, max_per_doc=9), **k}))
                with open(t + "/h.tsv", encoding="utf-8") as f, open(t + "/h.tsv.docs.tsv", encoding="utf-8") as g:
                    return [list(x.values()) for x in csv.DictReader(f, delimiter="\t")], [x["doc_id"] for x in csv.DictReader(g, delimiter="\t")], "\n".join(n.UVAGA)
            h, d, u = grep()
            self.assertEqual((h, d), ([["1", "1/1/24", "2024-05-01", "Ухвала", "Розумний строк", "вку. Розумний строк пору", "https://reyestr.court.gov.ua/Review/1"]], ["1"]))
            for x in ("1 документів вибірки без тексту — пошук їх не охоплює", "1 документів без збігу — скорочені публікації"):
                self.assertIn(x, u)
            h, d, u = grep(invert=True)
            self.assertEqual((h, d, "--invert: 1 документів без збігу — скорочені публікації" in u), ([], ["2"], True))
            self.assertEqual(grep(case_sensitive=True)[1], [])
            self.assertEqual(len(grep(pattern="висновку", max_per_doc=3)[0]), 6)
            Path(t, "tx", "2.txt").write_text("підмінено", encoding="utf-8")                      # змінений після завантаження — не читається
            self.assertIn("2 документів вибірки без тексту", grep()[2])

    def test_zavantazhennia_tekstiv(self):
        """Не завантажене, без адреси, неповне — у попередженнях і підсумку; вдалий повтор прибирає перелік помилок."""
        import urllib.request
        sait = {"1": ("{\\rtf1\\ansi УХВАЛА\\par " + MOTYVY + "}").encode("cp1251"), "2": b"x" * 299, "4": ("<html><p>УХВАЛА</p>" + "<b></b>" * 60 + "</html>").encode("cp1251"), "5": ("<html><p>УХВАЛА " + MOTYVY * 2 + "</p></html>").encode("cp1251")}
        sproby = []

        def urlopen(url, **k):
            i = re.search(r"(\d+)\.rtf", url).group(1)
            sproby.append(i)
            if i not in sait:
                raise IOError("HTTP Error 404: Not Found")
            return io.BytesIO(sait[i])
        with tempfile.TemporaryDirectory() as t, mock.patch.object(urllib.request, "urlopen", urlopen), mock.patch("time.sleep"):
            kol = ["doc_id", "cause_num", "adjudication_date", "judgment_form", "status", "doc_url", "web_url"]
            E.write_tsv(t + "/v.tsv", kol, [[i, f"{i}/1/24", "2024-05-01", "Ухвала", "1", f"https://od.reyestr.court.gov.ua/files/{i}.rtf" if i != "6" else "", ""] for i in "123456"])

            def texts():
                sproby.clear()
                m = modul()
                m.cmd_texts(types.SimpleNamespace(inp=t + "/v.tsv", dir=t + "/tx", threads=1, keep_rtf=False))
                return m, json.loads(Path(t, "v.tsv.pidsumok.json").read_text(encoding="utf-8"))["teksty"]
            m, p = texts()
            u = "\n".join(m.UVAGA)
            for x in ("2 текстів не завантажено", "1 текстів можуть бути неповними", "1 документів вибірки без посилання на текст"):
                self.assertIn(x, u)
            self.assertNotIn("попередньої версії вилучено", u)
            self.assertEqual({k: p[k] for k in ("vhid", "z_posylanniam", "bez_posylannia", "vzhe_buly", "zavantazheno_zaraz", "pomylky", "pomylky_id", "bez_posylannia_id", "mozhlyvo_nepovni", "balans_zbihaietsia", "zastarili_vylucheno")},
                             dict(vhid=6, z_posylanniam=5, bez_posylannia=1, vzhe_buly=0, zavantazheno_zaraz=3, pomylky=2, pomylky_id=["2", "3"], bez_posylannia_id=["6"], mozhlyvo_nepovni=1, balans_zbihaietsia=True, zastarili_vylucheno=0))
            self.assertEqual([x.split("\t")[0] for x in Path(t, "tx/_fails.tsv").read_text(encoding="utf-8").splitlines()], ["2", "3"])
            self.assertEqual(sproby.count("3"), 1)
            self.assertEqual(sorted(x.stem for x in Path(t, "tx").glob("[0-9]*.txt")), ["1", "4", "5"])
            self.assertTrue(Path(t, "tx/1.txt").read_text(encoding="utf-8").startswith("УХВАЛА\nСуд, оцінивши"))
            sait.update({"2": sait["1"], "3": sait["1"]})
            Path(t, "tx/5.txt").write_text("змінено", encoding="utf-8")
            m, p = texts()
            self.assertEqual((sorted(sproby), p["vzhe_buly"], p["zavantazheno_zaraz"], p["zastarili_zamineno"], p["pomylky"], Path(t, "tx/_fails.tsv").exists()), (["2", "3", "5"], 2, 3, 1, 0, False))
            Path(t, "tx/5.txt").write_text("змінено", encoding="utf-8")
            del sait["5"]
            m, p = texts()
            self.assertEqual((Path(t, "tx/5.txt").exists(), p["zastarili_vylucheno"], any("1 наявних текстів попередньої версії вилучено" in x for x in m.UVAGA)), (False, 1, True))

    def test_html(self):
        self.assertEqual(E.html_to_text("<html><style>p{x}</style><p>Суд&nbsp;&laquo;А&raquo;</p><!-- к --><script>v</script><div>1<br/>2</div></html>"), "Суд «А»\n 1\n2\n".replace("\n 1", "\n1"))

    def test_nepovni(self):
        with tempfile.TemporaryDirectory() as t:
            for i, n, html in (("1", 299, 0), ("2", 300, 0), ("3", 999, 1), ("4", 1000, 1)):
                Path(t, i + ".txt").write_text("я" * n, encoding="utf-8")
                if html:
                    Path(t, i + ".html.flag").touch()
            self.assertEqual(sorted(E.nepovni_teksty(t, ["1", "2", "3", "4", "5"])), ["1", "3"])


N1, N2, N3 = "12024100000000001", "12024100000000777", "42023000000000005"


class Erdr(unittest.TestCase):
    def test_pokazhchyk(self):
        """Покажчик ЄРДР: реквізити під своїми назвами, описки окремо, а вік збірки й неохоплені документи — у попередженнях."""
        import datetime as dt
        import duckdb
        with tempfile.TemporaryDirectory() as t:
            d = Path(t, "e-1")
            d.mkdir()
            con = duckdb.connect()

            def zapys(nazva, kol, rr):
                con.execute("COPY (SELECT * REPLACE (CAST(doc_id AS BIGINT) AS doc_id" + (", CAST(adjudication_date AS DATE) AS adjudication_date" if "adjudication_date" in kol else "") + ") FROM (VALUES "
                            + ",".join("(" + ",".join(E.sq(str(x)) for x in r) + ")" for r in rr) + f") t({','.join(kol)})) TO '{d}/{nazva}_2024.parquet' (FORMAT parquet)")
            akt = ["doc_id", "cause_num", "adjudication_date", "court_name", "judge", "judgment_form"]
            zapys("pary", ["erdr", "k", "pozytsiia", "zviazok", *akt], [(N1, "757/1/24", "shapka", "provadzhennia_akta", 11, "757/1/24-к", "2024-05-01", "Суд", "Вигадько С. В.", "Ухвала"), (N3, "757/1/24", "tekst", "zghadka", 12, "757/1/24-к", "2024-05-02", "Суд", "Вигадько С. В.", "Вирок"),
                                                                      (N1, "757/2/24", "tekst", "zghadka", 13, "757/2/24", "2023-05-02", "Суд", "Вигадько С. В.", "Ухвала")])
            zapys("opysky", ["nomer", *akt], [(N1[:-1], 14, "757/4/24", "2024-06-01", "Суд 2", "Іванов І. І.", "Ухвала"), ("999", 15, "757/5/24", "2024-06-01", "Суд", "Іванов І. І.", "Ухвала")])
            zapys("dok", ["doc_id", "publikatsiia"], [(11, "skorochena"), (12, "povna")])

            def pusk(zibrano="2026-12-20T10:00", kilkist=None, **k):
                meta = {"format": 1, "tag": "e-1", "zibrano": zibrano, "perevireno": None, "sudy": {"2606": "Печерський"}, "roky": [2024], "vyd": "кримінальні", "vidbytky_vid": "2026-12-01", "kilkist": {"2024": kilkist or dict(nemaie_failu=0, bez_adresy=0, neprydatnyi_tekst=0, bez_nomera=0, vylucheno=0, ne_zavantazheno=0)},
                        "files": {x.name: {"bytes": x.stat().st_size, "sha256": E.sha256_failu(x)} for x in d.iterdir()}}
                Path(t, "erdr_meta.json").write_text(json.dumps(meta), encoding="utf-8")
                m = modul(t + "/kesh")
                m.ERDR_IX, m.kyiv_now = t, lambda: dt.datetime(2026, 12, 22, 12)
                m.cmd_erdr_ix(types.SimpleNamespace(**{**dict(nomer=None, case=None, out=t + "/e.tsv", maks_sprav=None), **k}))
                with open(t + "/e.tsv", encoding="utf-8") as f:
                    return list(csv.DictReader(f, delimiter="\t")), "\n".join(m.UVAGA), m
            r, u, m = pusk(nomer=N1)
            self.assertEqual([{k: x[k] for k in ("erdr", "doc_id", "cause_num", "adjudication_date", "court_name", "judge", "judgment_form", "web_url", "pozytsiia", "publikatsiia")} for x in r],
                             [dict(erdr=N1, doc_id="11", cause_num="757/1/24-к", adjudication_date="2024-05-01", court_name="Суд", judge="Вигадько С. В.", judgment_form="Ухвала", web_url="https://reyestr.court.gov.ua/Review/11", pozytsiia="shapka", publikatsiia=E.NAZVY_PUBLIKATSII["skorochena"])])
            for x in ("1 пар покажчика відкинуто", "1 документів містять число на одну цифру відмінне", "1 документів із номером — скорочені публікації"):
                self.assertIn(x, u)
            for x in ("понад 3 доби", "збігів у покажчику ЄРДР не виявлено", "номер ЄРДР має 17 цифр", "зібрано до збирача", "не охоплено"):
                self.assertNotIn(x, u)
            with open(t + "/e.imovirni.tsv", encoding="utf-8") as f:
                self.assertEqual(list(csv.DictReader(f, delimiter="\t")), [dict(erdr=N1, nomer_u_teksti=N1[:-1], doc_id="14", cause_num="757/4/24", adjudication_date="2024-06-01", court_name="Суд 2", judge="Іванов І. І.", judgment_form="Ухвала", web_url="https://reyestr.court.gov.ua/Review/14")])
            r, u, _ = pusk(case="757/1/24")
            self.assertEqual(sorted((x["erdr"], x["doc_id"]) for x in r), [(N1, "11"), (N3, "12")])
            r, u, _ = pusk(nomer=N2, zibrano="2026-12-19T11:00", kilkist=dict(nemaie_failu=3, bez_adresy=4, neprydatnyi_tekst=5, bez_nomera=6, vylucheno=7, ne_zavantazheno=8))
            self.assertEqual(r, [])
            for x in ("понад 3 доби тому", "збігів у покажчику ЄРДР не виявлено", "(404): 3, і тих, що не завантажилися (повтор — під час дорахунку): 8", "4 документів мають загальний доступ", "5 документів мають порожній чи закороткий текст"):
                self.assertIn(x, u)
            self.assertNotIn("понад 3 доби", pusk(nomer=N2, zibrano="2026-12-19T13:00")[1])
            self.assertIn(f"номер ЄРДР має 17 цифр; {N1[:-1]}", pusk(nomer=N1[:-1])[1])
            next(Path(t, "kesh/erdr/e-1").glob("pary_2024.parquet")).unlink()
            z = (d / "pary_2024.parquet").read_bytes()
            m = modul(t + "/kesh")
            m.ERDR_IX = t
            (d / "pary_2024.parquet").write_bytes(z[:-1] + b"x")
            self.assertRaisesRegex(SystemExit, "sha256 не збігається", m.erdr_ix_teka)

    def an(self, t, rik="2024-05-01"):
        a = E.erdr_analiz(t, rik)
        return {n: (e["zviazok"], e["pozytsiia"], e["zghadok"]) for n, e in a["nomery"].items()}, [(n, p.split(" — ")[0].split(":")[0]) for n, p in a["vidkynuti"]], a["zamina"]

    def test_zviazok(self):
        """Номер провадження акта — перший із контекстом ЄРДР у шапці; інші — згадки чи не підтверджені числа."""
        t = f"УХВАЛА\nКод {N3}. Кримінальне провадження, внесене до ЄРДР за № {N1}\nВСТАНОВИВ:\nМатеріали виділено з кримінального провадження № {N2}. " + "Обґрунтування рішення суду. " * 30 + f"\nУХВАЛИВ:\nПровадження № {N1} закрити повністю.\n"
        self.assertEqual(self.an(t)[0], {N3: ("kandydat", "shapka", 1), N1: ("provadzhennia_akta", "shapka", 2), N2: ("zghadka", "motyvuvalna", 1)})
        t = f"УХВАЛА\nВСТАНОВИВ:\nПровадження № {N2}, далі провадження № {N1}. " + "Слово. " * 40 + "\nУХВАЛИВ:\nСкаргу відхилити.\n"
        self.assertEqual({k: v[0] for k, v in self.an(t)[0].items()}, {N2: "provadzhennia_akta", N1: "zghadka"})
        self.assertEqual(self.an(f"УХВАЛА\nУХВАЛИВ:\nПровадження № {N1} закрити.\n")[0][N1][1], "rezoliutyvna")
        self.assertEqual(self.an(f"провадження № {N1} " + "слово " * 99 + f"провадження № {N2}")[0], {N1: ("provadzhennia_akta", "shapka", 1), N2: ("zghadka", "motyvuvalna", 1)})

    def test_skorochennia_485(self):
        """№ 329: «проваджень», «проваджені», «кп» — теж контекст ЄРДР і початок описки; «КП «…»» (підприємство) — ні. На 4.8.4 падає."""
        for pered in ("матеріали кримінальних проваджень №", "у кримінальному проваджені №", "в рамках кп №", "у КП №  ", "у к/п ", "(к.п. № ", "(к.п.№", "кп№", "в рамках КП № № ", "у кп за № ", "дані ЄРДР № ", "реєстр досудових розслідувань № "):
            self.assertEqual({k: v[0] for k, v in self.an(f"УХВАЛА\nРозглянуто {pered}{N1}.")[0].items()}, {N1: "provadzhennia_akta"}, pered)
            if "№" in pered:
                self.assertEqual(E.OPYSKA_RE.findall(f"Розглянуто {pered}{N1[:-1]} від"), [N1[:-1]], pered)
        for pered in ("відомості, внесені до реєстру 01.02.2024, № ", "матеріали досудового розслідування № ", f"ухвали (к/п {N3}), (№ 5) та "):
            self.assertNotEqual(self.an(f"УХВАЛА\nРозглянуто {pered}{N1}.")[0][N1][0], "kandydat", pered)
        for pered in ("КП «Водоканал», код ", "КП «Водоканал» № ", "(а.к.п. 27), № ", "СКП № ", "справі № "):
            self.assertEqual({k: v[0] for k, v in self.an(f"УХВАЛА\nРозглянуто {pered}{N1}.")[0].items()}, {N1: "kandydat"}, pered)
            self.assertEqual(E.OPYSKA_RE.findall(f"Розглянуто {pered}{N1[:-1]} від"), [], pered)
        t = f"УХВАЛА\nСкарга у кп № {N1}, раніше кримінальне провадження № {N2}."                    # номер акта — перший, а не другий
        self.assertEqual({k: v[0] for k, v in self.an(t)[0].items()}, {N1: "provadzhennia_akta", N2: "zghadka"})

    def test_vidkynuti(self):
        for t, prych in ((f"ЄРДР № 12011100000000001", "рік 2011"), (f"ЄРДР № 12025100000000001", "рік 2025"), (f"рахунок № {N1}", "сторонній контекст"), (f"IBAN {N1}", "сторонній контекст"), (f"договору № {N1}", "сторонній контекст")):
            n, v, _ = self.an(t)
            self.assertEqual((n, [x[1] for x in v]), ({}, [prych]), t)
        self.assertEqual(list(self.an("ЄРДР № 1 2024 1000 0000 0001 і 912024100000000001")[0]), [N1])
        self.assertEqual(list(self.an(f"ЄРДР № {N1}", None)[0]), [N1])
        self.assertEqual(self.an(f"ЄРДР № {N1}, № 12024100000000002, № {N2}")[2], [(N1, "12024100000000002")])

    def test_opysky(self):
        self.assertEqual([E.odna_tsyfra(o, N1) for o in (N1[:5] + N1[6:], N1 + "0", N1, N1[:-2], N2[:-1])], [True, True, False, False, False])
        o = N1[:-1]
        self.assertEqual([E.imovirnyi_nomer(o, a, b) for a, b in (([N1], []), ([], [N1]), ([N2], [N1]), ([N1, o + "2"], [N1]), ([N2], []))], [(N1, "dokument"), (N1, "sprava"), (N1, "sprava"), ("", "kilka"), ("", "")])

    def test_vyvid(self):
        r = [dict(doc_id=str(i), cause_num=c, adjudication_date=f"2024-05-0{i}", court_name="Суд", judge="А", judgment_form="Ухвала", web_url=f"https://reyestr.court.gov.ua/Review/{i}", justice_kind="2", doc_url="") for i, c in ((1, "1/1/24-к"), (2, "1/1/24"), (3, "1/3/24"), (4, "1/4/24"))]
        kin = "\nВСТАНОВИВ:\n" + MOTYVY + REZ
        with tempfile.TemporaryDirectory() as t:
            m = modul()
            m.write_tsv(t + "/v.tsv", list(r[0]), [list(x.values()) for x in r])
            m.zberehty_teksty(t + "/tx", list(zip(m.read_tsv(t + "/v.tsv"), (f"УХВАЛА\nЄРДР № {N1}" + kin, f"УХВАЛА\nЄРДР № {N1}; провадження № {N1[:-1]}" + kin, f"УХВАЛА\nЄРДР № {N1}, ЄРДР № {N2}, рахунок № {N3}" + kin))))
            m.cmd_erdr(types.SimpleNamespace(inp=t + "/v.tsv", dir=t + "/tx", out=t + "/e.tsv", nomer=None, case=None, maks_sprav=None))
            with open(t + "/e.tsv", encoding="utf-8") as f:
                v = [(x["erdr"], x["sprav"], x["dokumentiv"], x["spravy"], x["doc_id"], x["zviazok"].split(" (")[0], x["publikatsiia"]) for x in csv.DictReader(f, delimiter="\t")]
            sp, a = "1/1/24-к; 1/3/24", "номер провадження акта"
            self.assertEqual(v, [(N1, "2", "3", sp, "1", a, "повна"), (N1, "2", "3", sp, "2", a, "повна"), (N1, "2", "3", sp, "3", a, "повна"), (N2, "1", "1", "1/3/24", "3", "згадка іншого провадження", "повна")])
            with open(t + "/e.opysky.tsv", encoding="utf-8") as f:
                o = [(x["doc_id"], x["nomer_u_teksti"], x["imovirnyi"], x["imovirnyi_z"]) for x in csv.DictReader(f, delimiter="\t")]
            self.assertEqual(o, [("2", N1[:-1], N1, "dokument"), ("3", N3, "", "")])
            p = json.loads(Path(t, "e.tsv.pidsumok.json").read_text(encoding="utf-8"))
            self.assertEqual((p["bez_tekstu"], p["opysky"], p["vidkynuto_chysel"], p["spilni_za_nomeramy_provadzhennia"]), (1, 1, 1, {N1: ["1/1/24-к", "1/3/24"]}))
            m = modul()
            m.cmd_erdr(types.SimpleNamespace(inp=t + "/v.tsv", dir=t + "/tx", out=t + "/e.tsv", nomer=N2, case=None, maks_sprav=1))
            with open(t + "/e.tsv", encoding="utf-8") as f:
                self.assertEqual([x["erdr"] for x in csv.DictReader(f, delimiter="\t")], [N2])


if __name__ == "__main__":
    unittest.main()

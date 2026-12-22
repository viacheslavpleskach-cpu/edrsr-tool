"""Службові файли кешу, порожні, обрізані чи не того типу (втрата живлення, чужий запис): edrsr.py 4.8.2.

Автор: В'ячеслав Плескач. 22.12.2026. Без мережі; дані вигадані. На edrsr.py 4.8.1 кожен тест падає (traceback або команда не
працює, доки кеш не вилучити вручну).
"""
import contextlib
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_edrsr as T  # noqa: E402

E = T.E
NE_TI = (b"", b'"text"', b"5", b"[1]", b"null")      # порожній; рядок; число; список; null
SPR = "757/28368/24-к"
BEZ_MEREZHI = dict.fromkeys(("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"), "http://127.0.0.1:9")


class KeshRoku(T.Base):
    def cli_r(self, *a, local=True):
        r = subprocess.run([sys.executable, "-I", T.SCRIPT, *a, *(["--local", self.local] if local else [])], cwd=self.work, capture_output=True, encoding="utf-8", timeout=300,
                           env={**os.environ, **BEZ_MEREZHI, "EDRSR_CACHE": self.cache})
        self.assertNotIn("Traceback", r.stderr, r.stderr[-1500:])
        return r

    def rezultat(self, **k):
        f = Path(self.work, "o.tsv")
        f.unlink(missing_ok=True)
        r = self.cli_r("meta", "--years", "2024", "--case", SPR, "--out", "o.tsv", **k)
        return r, f.read_text(encoding="utf-8") if f.exists() else None

    def test_poshkodzhenyi_rik_hotuietsia_znovu(self):
        dobre = self.rezultat()[1]
        self.assertGreater(len(dobre.splitlines()), 1)
        d = Path(self.cache, "x2024")
        for f in ("documents.parquet", "courts.csv", ".mezhi.json"):
            for porozhnii in (True, False):
                with self.subTest(f, porozhnii=porozhnii):
                    b = (d / f).read_bytes()
                    (d / f).write_bytes(b"" if porozhnii else b[:len(b) // 2])
                    if f == "documents.parquet" and not porozhnii:          # без архіву й мережі — зупинка, а не часткова видача
                        r, rez = self.rezultat(local=False)
                        self.assertEqual((r.returncode != 0, rez), (True, None), r.stderr[-500:])
                    r, rez = self.rezultat()
                    self.assertEqual((r.returncode, rez), (0, dobre), r.stderr[-500:])
                    self.assertIn("кеш року x2024 пошкоджений", r.stderr)
                    self.assertEqual((d / f).read_bytes() if f != "documents.parquet" else b, b)
        os.remove(d / "courts.csv")                                          # зниклий файл — теж
        self.assertEqual(self.rezultat()[1], dobre)
        for vmist in (*NE_TI[:4], b'{"documents.parquet"'):                   # сам перелік розмірів
            (d / E.ROZMIRY).write_bytes(vmist)
            self.assertEqual(self.rezultat()[1], dobre)
        os.remove(d / E.ROZMIRY)                                             # тека, підготовлена до 4.8.2, лишається придатною
        r, rez = self.rezultat()
        self.assertEqual((rez, "пошкоджений" in r.stderr, (d / E.ROZMIRY).exists()), (dobre, False, False))
        (d / "documents.parquet").write_bytes((d / "documents.parquet").read_bytes()[:-9])
        self.assertEqual(self.rezultat()[1], dobre)
        self.assertTrue((d / E.ROZMIRY).exists())

    def test_nedavno_pereviryty(self):
        self.rezultat()
        d = os.path.join(self.cache, "x2024")
        dobryi = {"label": "архів", "dzherelo": E.SOURCE, "stamp": E.cached_stamp(d), "ts": E.time.time()}
        p = Path(E._perevirka_path(d))
        p.write_text(json.dumps(dobryi))
        self.assertIn("архів; версію в джерелі перевірено", E.nedavno_pereviryty(d))
        for vmist in (*NE_TI, b'{"label', *(json.dumps({**dobryi, "ts": x}).encode() for x in ("x", None)),
                      *(json.dumps({k: v for k, v in dobryi.items() if k != kk}).encode() for kk in dobryi)):
            with self.subTest(vmist[:60]):
                p.write_bytes(vmist)
                self.assertIsNone(E.nedavno_pereviryty(d))
        os.remove(p)

    def test_prefiksy_sudiv(self):
        def courts():
            return self.cli_r("courts", "--name", "Печерський", "--year", "2024").stdout
        dobre = courts()
        f = glob.glob(self.cache + "/prefiksy_*.tsv")[0]
        b = Path(f).read_bytes()
        for vmist in (b"", b[:5]):
            Path(f).write_bytes(vmist)
            self.assertEqual(courts(), dobre)
            self.assertEqual(sorted(Path(f).read_bytes().splitlines()), sorted(b.splitlines()))

    def test_pidsumok_i_manifest(self):
        with contextlib.redirect_stderr(io.StringIO()) as e:
            for vmist in (*NE_TI, b'{"a": 1, "b'):
                with self.subTest("підсумок", vmist=vmist):
                    p = os.path.join(self.work, "p.json")
                    Path(p).write_bytes(vmist)
                    E.onovyty_pidsumok(p, x=1)
                    self.assertEqual(json.loads(Path(p).read_text(encoding="utf-8"))["x"], 1)
            d = os.path.join(self.work, "tx")
            for vmist in (*NE_TI, *(json.dumps({"format": E.MANIFEST_FORMAT, **x}).encode() for x in ({"teksty": {"1": "x"}}, {"teksty": {"1": None}}, {"teksty": {}, "pdf": "x"},
                                                                                                     {"teksty": [1]}))):
                with self.subTest("маніфест", vmist=vmist):
                    shutil.rmtree(d, ignore_errors=True)
                    E.zberehty_teksty(d, [({"doc_id": "1"}, "текст")])
                    Path(d, E.MANIFEST).write_bytes(vmist)
                    self.assertFalse(E.teksty_dijsni(d, [{"doc_id": "1"}])[0])           # не перевірений — не використовується
                    E.prybraty_tekst(d, E.manifest_tekstiv(d), "1")
        self.assertIn("p.json", e.getvalue())


class OpysIndeksu(T.IndeksTests):
    """Опис випуску індексу чи ЄРДР не того типу: --dzherelo indeks — зупинка з причиною, auto — річні архіви; без traceback."""

    def ix_r(self, *a, **env):
        r = subprocess.run([sys.executable, "-I", T.SCRIPT, *a], cwd=self.work, env={**self.renv, **env}, capture_output=True, encoding="utf-8", timeout=300)
        self.assertNotIn("Traceback", r.stderr, r.stderr[-1500:])
        return r

    def test_fail_keshu_toho_samoho_rozmiru(self):
        """4.8.3: файл індексу того самого розміру з іншим вмістом — попередження й нове завантаження, а не traceback чи інша видача."""
        def meta():
            r = self.ix_r("meta", "--case", SPR, "--out", "s.tsv", "--dzherelo", "indeks")
            self.assertEqual(r.returncode, 0, r.stderr[-800:])
            return Path(self.work, "s.tsv").read_bytes(), r.stderr
        dobre = meta()[0]
        self.assertGreater(len(dobre.splitlines()), 1)
        faily = [Path(p) for p in glob.glob(self.renv["EDRSR_CACHE"] + "/indeks/*/*") if not p.endswith(".sha")]
        self.assertTrue(faily)
        self.assertEqual(meta(), (dobre, meta()[1]))
        for nazva, zmina in (("нулі", lambda b: bytes(len(b))), ("один байт", lambda b: b[:len(b) // 2] + bytes([b[len(b) // 2] ^ 255]) + b[len(b) // 2 + 1:])):
            for zapys in (True, False):                                      # з записаною сумою і без неї (кеш до 4.8.3)
                with self.subTest(nazva, zapys=zapys):
                    b = {f: f.read_bytes() for f in faily}
                    for f in faily:
                        f.write_bytes(zmina(b[f]))
                        if not zapys:
                            Path(f"{f}.sha").unlink(missing_ok=True)
                    rez, zhurnal = meta()
                    self.assertEqual(rez, dobre)
                    self.assertIn("sha256 не збігається з описом", zhurnal)
                    self.assertEqual({f: f.read_bytes() for f in faily}, b)
                    self.assertNotIn("sha256 не збігається", meta()[1])

    def test_kesh_tsilyi(self):
        p = os.path.join(self.work, "f.bin")
        Path(p).write_bytes(b"abc")
        sha, polichylo = E.sha256_bytes(b"abc"), []
        spravzhnia = E.sha256_failu
        E.sha256_failu = lambda x: polichylo.append(x) or spravzhnia(x)
        self.addCleanup(setattr, E, "sha256_failu", spravzhnia)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual([E.kesh_tsilyi(p, 3, sha) for _ in range(3)], [True] * 3)
            self.assertEqual(len(polichylo), 1)                              # далі — за записом
            for zly in (b"", b"x", sha.encode(), b"\xff"):                   # зіпсований запис — порахувати знову
                Path(p + ".sha").write_bytes(zly)
                self.assertTrue(E.kesh_tsilyi(p, 3, sha))
            self.assertEqual(len(polichylo), 5)
            os.utime(p, ns=(1, 1))
            self.assertTrue(E.kesh_tsilyi(p, 3, sha))
            self.assertFalse(E.kesh_tsilyi(p, 4, sha))
            self.assertFalse(E.kesh_tsilyi(p, 3, E.sha256_bytes(b"abd")))     # інший випуск того самого розміру
            Path(p).write_bytes(b"abd")
            self.assertFalse(E.kesh_tsilyi(p, 3, sha))
            self.assertFalse(E.kesh_tsilyi(p + "nemaie", 3, sha))

    def test_meta_indeksu(self):
        p = Path(self.tmp, "pub", "meta.json")
        b = p.read_bytes()
        self.addCleanup(p.write_bytes, b)
        dob = json.loads(b)

        def ch(**k):
            return json.dumps({**dob, "chastyny": {n: {x: y for x, y in {**v, **k}.items() if y is not None} for n, v in dob["chastyny"].items()}}).encode()
        for vmist in (*NE_TI, b"{}", b[:len(b) // 2], *(json.dumps({**dob, "chastyny": x}).encode() for x in ("x", ["x"], {"potochna": "x"}, {})),
                      ch(zibrano_utc="x"), ch(roky=None), ch(roky=[]), ch(files="x"), ch(tag=5)):
            with self.subTest(vmist[:80]):
                p.write_bytes(vmist)
                r = self.ix_r("meta", "--case", SPR, "--out", "c.tsv", "--dzherelo", "indeks")
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("ндекс", r.stderr.strip().splitlines()[-1])

    def test_meta_erdr(self):
        d = Path(self.tmp, "erdr_zla")
        d.mkdir(exist_ok=True)
        for vmist in (*NE_TI, b"{}", b'{"format": 1, "ta', b'{"format":1,"tag":"e-1","files":"x"}', b'{"format":1,"tag":"e-1","files":{"a":"x"}}', b'{"format":1,"tag":5,"files":{}}',
                      b'{"format":1,"tag":"e-1","files":{"a":{"bytes":1}}}'):
            with self.subTest(vmist):
                (d / "erdr_meta.json").write_bytes(vmist)
                r = self.ix_r("erdr", "--nomer", "12024000000000994", "--out", "e.tsv", EDRSR_ERDR=str(d))
                self.assertNotEqual(r.returncode, 0)
                self.assertRegex(r.stderr.strip().splitlines()[-1], "окажчик|покажчика ЄРДР")


for _k in (KeshRoku, OpysIndeksu):          # лише власні тести, без успадкованих
    for _n in dir(_k):
        if _n.startswith("test") and _n not in vars(_k):
            setattr(_k, _n, None)
del _k, _n

if __name__ == "__main__":
    unittest.main()

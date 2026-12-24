"""edrsr.py: друга частина тестів видачі — джерело й версія року, назви судів, межі перевірки, тексти, Excel, zatrymka, PDF, ЄРДР.

Автор: В'ячеслав Плескач. 23.12.2026 (повний прогін mutatsii.py 1.1). Кожен тест ловить ваду, яку решта тестів пропускала і через яку
реквізит, цитата, підсумок чи перелік були б хибними або неповними без попередження. Без мережі; справи й особи вигадані.
"""
import contextlib
import csv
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_edrsr as T  # noqa: E402
import test_vydacha as V  # noqa: E402

E, modul, NS = V.E, V.modul, types.SimpleNamespace
N1, N2 = V.N1, V.N2


def tsv(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


class Teka(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)


class Rik(Teka):
    def test_tablytsi_rokiv(self):
        """Пропущений рік чи той самий набір у двох роках: архів чужого року видавався б за потрібний."""
        for t in (E.PORTAL, E.DSA, E.DOC_MEZHI):
            self.assertEqual(sorted(t), list(range(2006, max(E.DSA) + 1)))
            self.assertEqual(len(set(t.values())), len(t))
        m = E.DOC_MEZHI
        self.assertEqual({y: m[y][0] - m[y - 1][1] for y in m if y > 2010 and y != 2016 and m[y][0] - m[y - 1][1] != 1}, {2017: 4, 2020: 8})

    def test_zipsovanyi_perelik_rozmiriv(self):
        d = self.t / "x2026"
        d.mkdir()
        (d / ".stamp").write_text("dsa:1")
        (d / "documents.parquet").write_bytes(b"PAR1PAR1")
        for vmist in ("{", "[1]"):
            (d / E.ROZMIRY).write_text(vmist)
            m = modul(self.t)
            self.assertEqual((m.cached_stamp(str(d)), len(m.UVAGA)), ("", 1), vmist)

    def test_local_a_ne_kesh(self):
        """--local: архів із теки, хоча рік у кеші щойно звірено з сайтом."""
        m, d = modul(self.t / "k"), self.t / "k" / "x2026"
        d.mkdir(parents=True)
        (d / ".stamp").write_text("dsa:1")
        (d / "documents.parquet").write_bytes(b"PAR1PAR1")
        m.zapysaty_perevirku(str(d), "сайт ДСА")
        self.assertIn("сайт ДСА", m.year_dir(2026)[1])
        z = self.t / "edrsr_data_2026.zip"
        z.write_bytes(b"x")
        with mock.patch.object(m, "build_year") as b:
            self.assertIn("локальний архів edrsr_data_2026.zip", m.year_dir(2026, str(self.t))[1])
        self.assertEqual(b.call_args[0][0], str(z))

    def test_resurs_portalu_bez_last_modified(self):
        m, zav = modul(self.t), []
        m.SOURCE = "portal"
        r = [dict(name="edrsr_data_2026.zip", url=u, id=u, created=c) for u, c in (("STAR", "2026-01-01T00:00:00"), ("NOVYI", "2026-12-01T00:00:00"), ("SER", "2026-06-01T00:00:00"))]
        with mock.patch.object(m, "portal_pkg", lambda y, quick=False: {"metadata_modified": "2026-12-02T00:00:00", "resources": r}), mock.patch.object(m, "download", lambda u, *a: zav.append(u)), mock.patch.object(m, "build_year"):
            m._year_dir(2026)
        self.assertEqual(zav, ["NOVYI"])

    def test_mezhi_za_kozhnym_rokom(self):
        """Застереження про джерело — за кожний рік, а не лише за останній."""
        m = modul(self.t)
        with mock.patch.object(m, "dsa_resource", lambda y: ("D", f"dsa:{y}", "01.12.2026", 1, 1.0)), mock.patch.object(m, "download"), mock.patch.object(m, "build_year"), \
                mock.patch.object(m, "portal_pkg", lambda y, quick=False: {"metadata_modified": "", "resources": [dict(name=f"edrsr_data_{y}.zip", url="P", id="P", last_modified="2026-12-02T00:00:00")]}):
            for y in (2025, 2026):
                m._year_dir(y)
        self.assertEqual([x[:6] for x in m.MEZHI["vybir_dzherela"]], ["[2025]", "[2026]"])
        for ch in ("potochna", "arkhiv"):
            m.ix_zbii({"chastyna": ch}, OSError("збій"))
        self.assertEqual(m.MEZHI["zmina_dzherela"], [f"{x}: збій → ці роки з річних архівів" for x in ("potochna", "arkhiv")])

    def test_zbii_dvokh_chastyn(self):
        """Не читається одна частина індексу — її роки з архівів, а роки другої лишаються з індексу."""
        m = modul(self.t)
        self.assertEqual(m.ix_label({"chastyna": "potochna", "zibrano": "2026-12-16T01:00", "dzherela": {}}, 2026), "індекс edrsr-indeks (potochna, збірка 2026-12-16 01:00); ?")


class Vyb(T.Base):
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(T, "DOCS", V.RYADKY), mock.patch.dict(T.DICTS, V.DOVIDNYKY):
            super().setUpClass()

    pusk, meta = V.Vybirka.pusk, V.Vybirka.meta

    def test_mezhi_i_kolonky_roku(self):
        """Межі doc_id, обчислені під час підготовки року, — ті, за якими потім шукають рік документа."""
        m = modul(tempfile.mkdtemp(dir=self.tmp))                                                                   # власний кеш: рік готується саме тут
        d = m.year_dir(2024, self.local)[0]
        self.assertEqual(m.doc_mezhi()[2024], (900, 120000004))
        self.assertEqual(m.year_cols(d), T.COLS)
        with tempfile.TemporaryDirectory() as t:
            Path(t, "documents.parquet").write_bytes(Path(d, "documents.parquet").read_bytes())       # рік, підготовлений до 3.11
            self.assertEqual(m.year_cols(t), T.COLS)

    def test_kolonky_bez_znakhidok(self):
        rows = self.pusk("meta", "--years", "2024", "--case", "757/1/24")[0]
        self.assertEqual(list(E.OUT_COLS), list(rows[0]))

    def test_nazva_sudu_z_novishoho_roku(self):
        """Перейменований суд — під назвою з довідника найновішого року, хоч у якому році документ."""
        loc = tempfile.mkdtemp(dir=self.tmp)
        for y, n in ((2024, "Стара назва суду"), (2025, "Нова назва суду")):
            with mock.patch.dict(T.DICTS, {**V.DOVIDNYKY, "courts.csv": [V.DOVIDNYKY["courts.csv"][0], ["2606", n, "3", "26"]]}):
                T.make_zip(os.path.join(loc, f"edrsr_data_{y}.zip"), y, rows=[V.dok(120000001 if y == 2024 else 125000001)])
        with mock.patch.object(type(self), "local", loc), mock.patch.object(type(self), "cache", loc + "_k"):
            self.assertEqual({r["court_name"] for r in self.pusk("meta", "--years", "2024-2025", "--court", "2606")[0]}, {"Нова назва суду"})
            for n in ("Нова назва", "Стара назва"):
                self.assertEqual(len(self.pusk("meta", "--years", "2024-2025", "--court-name", n)[0]), 2, n)
            self.assertIn("не знайдено в довіднику", str(self.pusk("meta", "--years", "2024-2025", "--court-name", "Чужа", "--case", "757/1/24")[2]))

    def test_strohyi_rezhym(self):
        for argv in (("--case", "757/1/24"), ("--case", "757/%/24"), ("--kind", "1")):
            rows, m, kod = self.pusk("meta", "--years", "2024", *argv, dod=("--dzherelo", "indeks"))
            self.assertIsNone(rows)
            self.assertIn("--dzherelo indeks", str(kod))

    def test_vylucheni_vkliucheni(self):
        """З --include-removed документи є в результаті — попередження «не включено» було б неправдою."""
        rows, m, _ = self.pusk("meta", "--years", "2024", "--case", "757/3/24", "--include-removed")
        self.assertEqual((len(rows), [u for u in m.UVAGA if "не включено" in u]), (1, []))
        self.assertTrue(any("з них без загального доступу" in x for x in m.ZHURNAL))

    def test_doc_mezhi_zapytu(self):
        """Підсумок doc: що запитано, що розпізнано, що не знайдено і чи перевірено індекс."""
        _, m, _ = self.pusk("doc", "--years", "2024", "--id", "120000001, щось, 777, 777, 125000001")
        p = json.loads(Path(self.work, "v.tsv.pidsumok.json").read_text(encoding="utf-8"))["mezhi_perevirky"]
        self.assertEqual(p["zapyt"], {"elementiv": 5, "rozpiznano_id": 3, "nerozpiznano": ["щось"], "povtory": ["777"]})
        self.assertEqual(p["ne_znaideno"], {"doc_id": ["777", "125000001"], "perevireni_roky_arkhiviv": [2024], "indeks": "не використано"})

    def test_nove_inshe_napysannia(self):
        import datetime as dt
        _, m, _ = self.pusk("nove", "--vid", "2024-05-01", "--case", "990SCGC/4/24", sjohodni=dt.datetime(2025, 5, 5))
        self.assertTrue(any("іншими літерами" in u for u in m.UVAGA), m.UVAGA)
        self.assertIn("повторно оприлюднені документи років до 2024 не перевірялися", m.MEZHI["dni"]["prymitky"])

    def test_suddia_z_duzhkamy_488(self):
        """Вибірка судді за звичайним запитом охоплює й документи з нестандартним записом ПІБ. На 4.8.7 — «0 документів»."""
        loc = tempfile.mkdtemp(dir=self.tmp)
        with mock.patch.dict(T.DICTS, V.DOVIDNYKY):
            T.make_zip(os.path.join(loc, "edrsr_data_2024.zip"), 2024, rows=[V.dok(120000001 + i, judge=x) for i, x in enumerate(("Вигаданко (С.А.) С. А.", "Вигаданко (В.Д.) В. Д.", "Вигаданко C.A.", "Вигаданко С.А. С. А."))])
        with mock.patch.object(type(self), "local", loc), mock.patch.object(type(self), "cache", loc + "_k"):
            self.assertEqual(self.meta("--court", "2606", "--judge", "Вигаданко С. А.", roky="2024"), [120000001, 120000003, 120000004])
        self.assertEqual(self.m.UVAGA, [])

    def test_pidkazka_za_nulia_489(self):
        """За ПІБ нічого немає, а схоже прізвище в суді є — воно в попередженні, зокрема коли інший суддя запиту знайшовся."""
        ye = lambda: [u for u in self.m.UVAGA if "не знайдено жодного запису ПІБ" in u]
        self.assertEqual(self.meta("--court", "2606", "--judge", "Вигадько Б. Б."), [])
        self.assertEqual(ye(), ["за --judge «Вигадько Б. Б.» не знайдено жодного запису ПІБ, але за рештою умов є схожі прізвища: «Вигадько С.», «Вигадько С. А.», «Вигадько С. В.». Перевірте написання; якщо це та сама особа, додайте цей запис до --judge через «;»"])
        self.assertEqual(self.meta("--judge", "Іванов І. І.; Вигадько Б. Б."), [125000001])
        self.assertEqual((len(ye()), "«Вигадько Б. Б.»" in ye()[0]), (1, True))
        for q in ("Вигадько С. В.", "Немає", "Вигадько Б. Б.; Вигадько С. А."):
            self.meta("--court", "2606", "--judge", q)
            self.assertEqual(len(ye()), q.startswith("Вигадько Б."), q)
        _, m, kod = self.pusk("zatrymka", "--years", "2024", "--court", "2606", "--judge", "Вигадько Б. Б.")
        self.assertIn("є схожі прізвища: «Вигадько С.», «Вигадько С. В.»", str(kod))

    def test_prefiksy_pislia_onovlennia(self):
        """Файл префіксів, старіший за архів року, обчислюється знову."""
        def courts():
            m, o = modul(self.cache), io.StringIO()
            with mock.patch.object(sys, "argv", ["edrsr.py", "courts", "--year", "2024", "--local", self.local, "--code", "2606"]), contextlib.redirect_stdout(o):
                m.main()
            return o.getvalue().splitlines()[1].split("\t")[4]
        self.assertEqual(courts(), "757")
        f = Path(self.cache, "prefiksy_2024.tsv")
        f.write_text("court_code\tpre\tshare\n2606\t999\t100.0\n")
        self.assertEqual(courts(), "999")
        os.utime(f, (1, 1))
        self.assertEqual(courts(), "757")


class Ix(Teka):
    """Індекс у справжньому форматі (фікстура — test_vydacha.Vydacha)."""

    SJOHODNI, DNI = V.Vydacha.SJOHODNI, V.Vydacha.DNI
    ix, pusk, rik_nemaie = V.Vydacha.ix, V.Vydacha.pusk, V.Vydacha.rik_nemaie

    def nazva(self, chastyna, *sudy):
        """Інший довідник судів в одній із частин."""
        f, mf = self.t / "ix" / chastyna[0] / "courts.csv", self.t / "ix" / "meta.json"
        f.write_text("court_code\tname\tinstance_code\tregion_code\n" + "".join(f"{k}\t{n}\t3\t26\n" for k, n in sudy), encoding="utf-8")
        m = json.loads(mf.read_text(encoding="utf-8"))
        m["chastyny"][chastyna]["files"]["courts.csv"] = {"size": f.stat().st_size, "sha256": E.sha256_failu(f)}
        mf.write_text(json.dumps(m), encoding="utf-8")

    def test_nazvy_z_potochnoi(self):
        """Назва суду — з поточної частини; ліквідований суд, якого в ній немає, знаходиться за довідником архівної."""
        self.ix()
        self.nazva("arkhiv", ("2606", "Давня назва"), ("0999", "Ліквідований суд"))
        self.pusk("nove", "--vid", "2026-12-10", "--court", "2606")
        self.assertEqual({r["court_name"] for r in self.rows}, {"Печерський районний суд міста Києва"})
        sprava = ("--years", "2024-2026", "--case", "757/9/24,757/4/26")
        self.assertEqual(self.pusk("meta", *sprava)[0], [120000009 - 14 * 10 ** 7, 4])
        self.assertEqual({r["court_name"] for r in self.rows}, {"Печерський районний суд міста Києва"})
        self.assertEqual(len(self.pusk("meta", *sprava, "--court-name", "Печерський")[0]), 2)
        self.assertEqual(self.pusk("meta", *sprava, "--court-name", "Ліквідований")[0], [])
        self.assertIn("не знайдено в довіднику", self.pusk("meta", *sprava, "--court-name", "Чужий")[0])

    def test_zbii_chastyny(self):
        """Пошкоджена частина індексу: її роки — з архівів; у строгому режимі — зупинка."""
        self.ix()
        for f in (self.t / "ix" / "a").glob("sprava_*"):
            f.write_bytes(b"x")
        argv = ("--years", "2024-2026", "--case", "757/9/24,757/4/26")
        self.assertEqual(self.pusk("meta", *argv)[0], "архів 2024")
        self.assertIn("перевірку зупинено", self.pusk("meta", *argv, "--dzherelo", "indeks")[0])

    def test_local_ne_indeks(self):
        self.ix()
        self.assertEqual(self.pusk("nove", "--vid", "2026-12-10", "--local", str(self.t))[0], "архів 2025")
        self.assertEqual(self.pusk("doc", "--id", "140000001", "--local", str(self.t))[0], "архів 2026")

    def test_doc_indeks_perevireno(self):
        self.ix()
        with mock.patch.object(type(self), "rik_nemaie", lambda s, y, local=None: (str(s.rik()), "архів")):
            r, m, p = self.pusk("doc", "--id", "140000001,140000077")
        self.assertEqual((r, p["mezhi_perevirky"]["ne_znaideno"]), ([1], {"doc_id": ["140000077"], "perevireni_roky_arkhiviv": [2026], "indeks": "перевірено"}))

    def rik(self):
        import duckdb
        d = self.t / "rik"
        d.mkdir(exist_ok=True)
        duckdb.connect().execute("COPY (SELECT " + ",".join(f"'1' AS {c}" for c in T.COLS) + f") TO '{d}/documents.parquet' (FORMAT parquet)")
        for f in (self.t / "ix/p").glob("*.csv"):
            (d / f.name).write_bytes(f.read_bytes())
        return d

    def test_tekst_pidsumku_nove(self):
        """Готове речення підсумку: кількість, підтверджений і непідтверджений періоди, наступна дата, неповнота архівної частини."""
        arkh = " Примітка: архівну частину (повторно оприлюднені документи років 2006–2024) зібрано 2026-12-16, дні оприлюднення в ній — до 2026-12-14."
        for zminy, arkhiv, argv, ochik in (
                ({}, {}, (), "За 10.12.2026–16.12.2026 знайдено документів: 5. Примітка: arkhiv: днів без оприлюднених документів у джерелі 6 (вихідні чи рідкі публікації архівної частини; покриття не переривають). "
                                "Примітка: potochna: днів без оприлюднених документів у джерелі 2 (вихідні чи рідкі публікації архівної частини; покриття не переривають)."),
                (dict(novi_do="2026-12-15"), {}, ("--case", "757/77/26"), "За 10.12.2026–16.12.2026 у перевіреній частині збігів не виявлено. Безперервно перевірено до 15.12.2026. За 16.12.2026–16.12.2026 повноту перевірки не підтверджено (наступний запуск — з --vid 2026-12-16)."),
                ({}, dict(novi_do="2026-12-14"), (), "За 10.12.2026–16.12.2026 знайдено документів: 5. Безперервно перевірено до 14.12.2026. За 15.12.2026–16.12.2026 повноту перевірки не підтверджено (наступний запуск — з --vid 2026-12-15)." + arkh),
                (dict(novi_vid="2026-12-11"), {}, ("--vid", "2026-12-11"), None)):
            with self.subTest(zminy=zminy, arkhiv=arkhiv, argv=argv):
                self.ix(zminy, arkhiv)
                r, m, p = self.pusk("nove", *(() if "--vid" in argv else ("--vid", "2026-12-10")), *argv)
                if ochik is None:
                    self.assertEqual(p["mezhi_perevirky"]["dni"]["pidtverdzheno"], ["2026-12-11", "2026-12-16"])
                    continue
                chastyny = lambda s: sorted(re.split(r" (?=Примітка: )", s))
                zaive = [x for x in chastyny(p["pidsumok_tekst"]) if x not in chastyny(ochik)]
                self.assertEqual([x for x in chastyny(ochik) if x not in chastyny(p["pidsumok_tekst"])], [])
                self.assertTrue(all("без оприлюднених документів" in x or "без підтвердження" in x for x in zaive), zaive)
                self.assertEqual(p["mezhi_perevirky"]["dni"]["prymitky"], [x[10:].rstrip(".") for x in re.split(r" (?=Примітка: )", p["pidsumok_tekst"])[1:]])


class Suddia(unittest.TestCase):
    def test_zapysy_reiestru_488(self):
        """Записи ПІБ, що трапляються в реєстрі (прізвища змінено): звичайний запит знаходить їх, інша особа — ні. На 4.8.7 падає."""
        for zapys, *zapyty in (
                ("Вигаданко (С.А.) С. А.", "Вигаданко С. А.", "Вигаданко Світлана Андріївна"), ("Нова(Давня) Н. Г.", "Нова Н. Г.", "Давня Н. Г."), ("Нова (Давня) Н. Г.", "Нова Ніна Григорівна"), ("Нова(Давня) (Третя) Н. Є.", "Третя Н. Є."), ("Нова З.М. (Давня З.М.)", "Давня З. М.", "Нова З. М."),
                ("Нова(Давня) Надія Михайлівна", "Нова Н. М.", "Давня Надія Михайлівна", "Нова Надія Михайлівна"), ("Перша - Друга А. В.", "Перша-Друга А. В."), ("Перша–Друга А. В.", "Перша-Друга А. В."), ("Вигаданко В.М. В. М.", "Вигаданко В. М."), ("Вигаданко І. І. І. І.", "Вигаданко І. І."),
                ("Вигаданко Л.I.", "Вигаданко Л. І."), ("Iвигаданко C.C.", "Івигаданко С. С."), ("Вигаданко Iван Васильович", "Вигаданко І. В.", "Вигаданко Іван Васильович"), ('Вигадан"ян Т. В.', "Вигадан'ян Т. В."), ("Вигадан»ян Тетяна Володимирівна", "Вигадан’ян Т. В."), ("Вигаданко 0.І.", "Вигаданко О. І."), ("Вигаданко 0.3.", "Вигаданко О. З."),
                ("Вигаданко Інна Анатоліївна с", "Вигаданко І. А.", "Вигаданко Інна Анатоліївна"), ("Вигаданко Сергій В оло димирович", "Вигаданко С. В."), ("Вигаданко Сергій В.", "Вигаданко С. В."), ("Вигаданко* М. С.", "Вигаданко М. С."), ("Вигаданко Н. Д.*", "Вигаданко Н. Д."),
                ("Вигаданко І.М. (переведена)", "Вигаданко І. М."), ("Вигаданко І.М.(звiльнений)", "Вигаданко І. М."), ("Вигаданко Ольга Ігорівна (звільнена)", "Вигаданко Ольга Ігорівна"), ("Вигаданко М.В. - переведена", "Вигаданко М. В."), ("Вигаданко (С. В.)", "Вигаданко С. В.")):
            for q in zapyty:
                self.assertIn(E.judge_riven(q, zapys), E.SYLNI_PIB, (q, zapys))
                self.assertIn(E.judge_riven(zapys, q), E.SYLNI_PIB, (q, zapys))
            for q in ("Вигаданко Ю. Ю.", "Нова Ю. Ю.", "Давня Ю. Ю.", "Перша-Друга Ю. Ю.", "Інший С. А."):
                self.assertIsNone(E.judge_riven(q, zapys), (q, zapys))
        self.assertIsNone(E.judge_riven("Переведена І. М.", "Вигаданко І.М. (переведена)"))
        self.assertEqual(E.judge_riven("Вигаданко", "Вигаданко (С.А.) С. А."), "nepovnyi")
        for x in ("звільн", "декр", "переведений до ГС м. Києва", "суддя ВСУ", "2 склад"):                               # примітка — не друге прізвище
            self.assertEqual(E.jparse(f"Вигаданко І.В.({x})")[0], {("вигаданко", "ів")}, x)
        self.assertEqual([len(E.hrupuvaty_pib(x)) for x in (["Нова Н. Г.", "Нова(Давня) Н. Г."], ["Вигаданко (С.А.) С. А.", "Вигаданко (В.Д.) В. Д."])], [1, 2])


    def test_skhozhi_489(self):
        z = ["Мельниченко О. О.", "Мельничук О. О.", "Коваль Іван Сергійович", "Петрук Сергій Іванович", "Мельниченко П. П.", None]
        self.assertEqual(E.skhozhi_pib("Мельниченко Ю. Ю.", z), ["Мельниченко О. О.", "Мельниченко П. П.", "Мельничук О. О."])
        self.assertEqual(E.skhozhi_pib("Мельниченко О. О.", z), ["Мельниченко П. П.", "Мельничук О. О."])                 # той, що відповідає, — не підказка
        self.assertEqual((E.skhozhi_pib("Гнатюк Ганна Іванівна", ["Щур Ірина Іванівна"]), E.skhozhi_pib("Мельниченко Ю. Ю.", z, 1)), ([], ["Мельниченко О. О."]))
        self.assertEqual((E.bez_zbihu_pib(None, z), E.bez_zbihu_pib("Коваль І. С.; ", z)), ([], []))


class Sud(unittest.TestCase):
    def test_tochna_nazva_sered_kilkokh(self):
        """Назва одного суду входить у назву іншого — береться саме той, що названо, а не сусідній."""
        import duckdb
        con = duckdb.connect()
        con.execute("CREATE TABLE courts AS SELECT * FROM (VALUES ('0001', 'Вигаданий районний суд'), ('0002', 'Вигаданий районний суд м. Києва'), ('0003', 'Дібровський районний суд міста Києва'), ('0004', 'Дібровський районний суд міста Києва (філія)')) t(court_code, name)")
        for n, kod in (("Вигаданий районний суд", "0001"), ("вигаданий  районний суд міста Києва", "0002"), ("Дібровський районний суд м. Києва", "0003"), ("Дібровський філія", "0004")):
            self.assertEqual(modul().resolve_court_names(con, n), [kod], n)
        self.assertRaisesRegex(SystemExit, "відповідає кільком судам", modul().resolve_court_names, con, "Вигаданий районний")
        self.assertEqual((modul().resolve_court_names(con, "Немає", soft=True), E.find_courts(con, " ")), (None, ([], [])))

    def test_adresa_tekstu(self):
        for u, ochik in (("https://od.reyestr.court.gov.ua/files/1.rtf", True), ("http://od.reyestr.court.gov.ua:80/files/1.rtf", True), ("https://od.reyestr.court.gov.ua:abc/1", False), ("https://od.reyestr.court.gov.ua:8443/1", False), ("https://inshyi.example/1", False)):
            self.assertEqual(bool(E.adresa_dozvolena(u, E.TEXT_HOSTY)), ochik, u)


class Sprava(unittest.TestCase):
    def test_kliuchi_ponad_mezhu(self):
        """Понад 64 написання: як у запиті, усі латинські, усі кириличні — саме ці три."""
        m = modul()
        self.assertEqual(m.case_keys("A\u0421M\u041eETX7\u0416/1/24"), ["a\u0441m\u043eetx7\u0436/1/24", "acmoetx7\u0436/1/24", "\u0430\u0441\u043c\u043e\u0435\u0442\u04457\u0436/1/24"])
        self.assertIn("перевірено лише 3 написання", m.UVAGA[0])

    def test_vyd_za_nazvoiu(self):
        r = [dict(cause_num="1/1/24", justice_kind_name=x) for x in ("Цивільне", "Кримінальне")]
        self.assertEqual(len(modul().obiednaty_spravy(r)), 2)

    def test_fail_sprav(self):
        for h in ("case_number", "cause_num", "номер справи", "№ справи", "nomer_spravy", "sprava", "справа", "case"):
            self.assertEqual(E.nomery_z_tekstu(f"n\t{h}\n1\t757/1/24\n"), (["757/1/24"], None), h)
        self.assertEqual(E.nomery_z_tekstu("757/1/24;Іванов\n757/2/24\n")[0], ["757/1/24", "757/2/24"])       # рядок без другої колонки
        self.assertEqual(E.nomery_z_tekstu("757/1/24;2-98-09\n757/2/24;А\n")[0], ["757/1/24", "757/2/24"])

    def test_pidsumok_z_mezhamy(self):
        """Наступний етап (texts, report) доповнює межі перевірки попереднього, а не губить свої."""
        with tempfile.TemporaryDirectory() as t:
            f = t + "/p.json"
            Path(f).write_text('{"mezhi_perevirky": {"a": 1}}')
            m = modul()
            m.mezha("b", 2)
            m.onovyty_pidsumok(f, x=3)
            self.assertEqual(json.loads(Path(f).read_text()), {"mezhi_perevirky": {"a": 1, "b": 2}, "x": 3})
            os.remove(f)
            m.onovyty_pidsumok(f)
            self.assertIn("немає", json.loads(Path(f).read_text(encoding="utf-8"))["pidsumok_poperednioho_etapu"])


def dani_tekstiv():
    """Чотири документи: повний; скорочена публікація; неповний HTML; без тексту."""
    r = [dict(doc_id=str(i), cause_num=f"{i}/1/24", adjudication_date="2024-05-01", judgment_form="Ухвала", status="1", receipt_date="2024-05-02", date_publ="2024-05-03", doc_url=f"https://od.reyestr.court.gov.ua/files/{i}.rtf",
              web_url=f"https://reyestr.court.gov.ua/Review/{i}") for i in range(1, 5)]
    return r, ["УХВАЛА\nВСТАНОВИВ:\n" + V.MOTYVY + V.REZ, "УХВАЛА\n(вступна та резолютивна частини)\n" + V.REZ * 9, "УХВАЛА\nВСТАНОВИВ:\n" + V.MOTYVY[:500] + "\n" + V.REZ]


class Teksty(Teka):
    def tx(self, m):
        r, t = dani_tekstiv()
        m.write_tsv(str(self.t / "v.tsv"), list(r[0]), [list(x.values()) for x in r])
        m.zberehty_teksty(str(self.t / "tx"), list(zip(r, t)))
        (self.t / "tx" / "3.html.flag").touch()
        return r

    def test_versiia_dokumenta(self):
        """Змінилися адреса тексту, статус чи дата — готовий текст стосується іншої версії й не використовується."""
        m = modul()
        r = self.tx(m)[0]
        man = m.manifest_tekstiv(str(self.t / "tx"))
        self.assertTrue(m.tekst_dijsnyi(str(self.t / "tx"), man, r))
        for k in ("doc_url", "status", "receipt_date", "date_publ"):
            self.assertIsNone(m.tekst_dijsnyi(str(self.t / "tx"), man, dict(r, **{k: "інше"})), k)
        self.assertNotEqual(m.vidbytok_doc(r), m.vidbytok_doc(dict(r, doc_id="9")))
        self.assertEqual((m.teksty_dijsni(str(self.t / "tx"), [dict(r, status="0")]), len(m.UVAGA)), (({}, ["1"]), 1))
        self.assertIn("1 файлів TXT", m.UVAGA[0])

    def test_rtf_i_pdf(self):
        """Змінений RTF не використовується; разом із застарілим текстом зникає і його PDF."""
        m, d = modul(), str(self.t)
        r = dani_tekstiv()[0][0]
        man = {"teksty": {"1": m.zapysaty_tekst(d, r, "текст", b"{rtf}")}, "pdf": {"1": {}}}
        self.assertEqual([os.path.basename(m.tekst_dijsnyi(d, man, r)[k]) for k in ("txt", "rtf")], ["1.txt", "1.rtf"])
        self.assertTrue(m.tekst_dijsnyi(d, man, r, z_rtf=True))
        (self.t / "1.rtf").write_bytes(b"{inshyi}")
        x = m.tekst_dijsnyi(d, man, r)
        self.assertEqual((x["rtf"], x["rtf_sha"], m.tekst_dijsnyi(d, man, r, z_rtf=True)), (None, None, None))
        (self.t / "_pdf").mkdir()
        (self.t / "_pdf/1.pdf").touch()
        m.zapysaty_tekst(d, r, "текст", html=True)
        self.assertTrue((self.t / "1.html.flag").exists())
        m.prybraty_tekst(d, man, "1")
        self.assertEqual(([x.name for x in self.t.rglob("*") if x.is_file()], man), ([], {"teksty": {}, "pdf": {}}))

    def test_abzatsy_html(self):
        """Кожен блоковий елемент — новий рядок: за окремим рядком розпізнаються заголовки частин рішення."""
        for t in ("p", "div", "tr", "li", "h2", "table"):
            self.assertEqual(E.html_to_text(f"<{t}>УХВАЛИВ</{t}>Скаргу"), "УХВАЛИВ\nСкаргу\n", t)
        self.assertEqual(E.html_to_text("<xml><w:x>Normal</w:x></xml>Суд"), "Суд\n")

    def test_oznaky_skorochennia(self):
        """Скорочена публікація в будь-якому звичному формулюванні — не «повна»; згадка в минулому часі — не ознака."""
        poch, povnyi = "УХВАЛА\nСуд {}.\nВСТАНОВИВ:\n" + V.MOTYVY + V.REZ, "УХВАЛА\nВСТАНОВИВ:\n" + V.MOTYVY + V.REZ + "{}.\n"
        vr = " вступну {} резолютивну частини"
        for t in (*("проголошує", "оголошує", "вирішив проголосити", "вирішив оголосити", "на підставі ст. 376 КПК виклав"),):
            for i in ("та", "і", "й"):
                self.assertEqual(E.vyd_publikatsii(poch.format(t + vr.format(i)))["publikatsiia"], "skorochena", (t, i))
        for t in ("проголошено", "оголошено", "проголосив", "проголосила", "проголосили", "оголосив", "оголосила", "оголосили"):
            self.assertEqual(E.vyd_publikatsii(povnyi.format("Суд за ст. 376 КПК " + t + vr.format("та")))["publikatsiia"], "povna", t)
        for t in ("Якщо", "У разі", "В разі"):
            self.assertEqual(E.vyd_publikatsii(povnyi.format(t + " суд оголошує лише" + vr.format("та") + ", строк обчислюється інакше"))["publikatsiia"], "povna", t)
        for t in (*(f"Повний {x} буде складено" for x in ("текст", "вирок")), "Повне рішення буде складено", "Повна ухвала буде складена", "Повна постанова буде складена", "Повні тексти будуть вручені", *(f"Повний текст {x}" for x in (
                "виготовляється", "складається", "складатиметься", "оголоситься", "проголоситься")), *(f"{x} повного тексту призначено на завтра" for x in ("Проголошення", "Оголошення", "Виготовлення", "Складення")),
                "Складення повного тексту відкласти", "Складення повного тексту о 10:30"):
            self.assertEqual(E.vyd_publikatsii(povnyi.format(t))["publikatsiia"], "skorochena", t)
        for t in ("цитує рішення", "наводить як цитата", "посилається на ухвалу іншого суду"):
            v = E.vyd_publikatsii("УХВАЛА\nВСТАНОВИВ:\nСкаржник " + t + ": оголошує" + vr.format("та") + ".\n" + V.MOTYVY + V.REZ)
            self.assertEqual((v["publikatsiia"], v["zghadky"]), ("povna", 1), t)

    def test_zaholovky_chastyn(self):
        for mot in ("ВСТАНОВИВ:", "ВСТАНОВИЛА:", "ВСТАНОВИЛИ:", "УСТАНОВИВ:", "Мотивувальна частина", "Мотиви, з яких виходить суд", "Оцінка суду", "Оцінка аргументів", "Позиція Верховного Суду", "Позиція суду", "Обставини справи:"):
            for rez in ("УХВАЛИВ:", "УХВАЛИЛА:", "УХВАЛИЛИ:", "ПОСТАНОВИВ:", "ЗАСУДИВ:", "ВИРІШИВ:", "ВИРІШИЛА\n"):
                v = E.vyd_publikatsii(f"АКТ\n{mot}\n{V.MOTYVY}\n{rez} Скаргу відхилити повністю.\n")
                self.assertEqual((v["publikatsiia"], 770 < (v["motyvy_znakiv"] or 0) < 830), ("povna", True), (mot, rez))
        for t in ("Відповідно до закону", "Оскільки доводи слушні", "Враховуючи доводи", "З огляду на доводи"):
            self.assertEqual(E.vyd_publikatsii("УХВАЛА\n" + "Слово без заголовка. " * 150 + t + ".\n" + V.REZ)["publikatsiia"], "povna", t)
        v = E.vyd_publikatsii("УХВАЛА\n" + V.REZ)["oznaka"], E.vyd_publikatsii("УХВАЛА\nВСТАНОВИВ:\nАбв.\n" + V.REZ)["oznaka"], E.vyd_publikatsii("УХВАЛА")["oznaka"]
        self.assertEqual(v, ("мотивувальної частини не знайдено", "мотивувальна частина лише 4 знаків", "немає підтвердженого завершення акта"))

    def test_vybir_kandydata(self):
        """Два однаково схожі повні тексти — «неоднозначно», а не навмання; інша форма чи суд — не кандидат."""
        rez = "УХВАЛИВ:\nСкаргу {} на ухвалу слідчого судді від {} залишити без задоволення, а ухвалу слідчого судді — без змін.\n"
        skor = "УХВАЛА\n(вступна та резолютивна частини)\n" + rez.format("ОСОБА_1", "ІНФОРМАЦІЯ_1 за адресою АДРЕСА_1, телефон НОМЕР_1") + "Слово про порядок. " * 20
        povn = "УХВАЛА\nВСТАНОВИВ:\n" + V.MOTYVY + rez.format("ОСОБА_9", "ІНФОРМАЦІЯ_9 за адресою АДРЕСА_9, телефон НОМЕР_9") + "Слово про порядок. " * 20
        insh = "УХВАЛА\nВСТАНОВИВ:\n" + V.MOTYVY + "УХВАЛИВ:\nСкаргу на ухвалу задовольнити, ухвалу скасувати, постановити нову ухвалу про відмову.\n" + "Слово про порядок. " * 20

        def kand(*rr):
            """rr: (реквізити, текст) — перший запис скорочений; → запис першого."""
            with tempfile.TemporaryDirectory() as t:
                m = modul()
                r = [dict(dict(doc_id=str(i), cause_num="1/1/24", adjudication_date="2024-05-01"), **x) for i, (x, _) in enumerate(rr, 1)]
                m.zberehty_teksty(t, [(a, b[1]) for a, b in zip(r, rr)])
                m.pub = m.publikatsii(t, r)
                self.m = m
                return m.pub["1"]
        k = dict(court_code="1", judgment_code="5")
        v = kand((k, skor), (k, povn))
        self.assertEqual((v["kandydat"], v["skhozhist"], v["kandydaty"]), ("2", 1.0, ["2 (1.0)"]))                 # знеособлені номери різні, а текст той самий
        v = kand((k, skor), (k, povn), (k, povn))
        self.assertEqual((v["kandydat"], v["skhozhist"]), ("неоднозначно: 3 (1.0), 2 (1.0)", ""))
        self.m.uvaga_publikatsii(self.m.pub, "t")
        self.assertIn("1 скорочених публікацій", self.m.UVAGA[0])
        self.assertIn("запропоновано для 0 (", self.m.UVAGA[0])
        self.assertEqual(kand((k, skor), (k, insh), (k, povn))["kandydat"], "3")
        for insha in (dict(k, judgment_code="3"), dict(k, court_code="2")):
            self.assertEqual(kand((k, skor), (insha, povn))["kandydaty"], [], insha)
        n = dict(court_name="А", judgment_form="Ухвала")                                                            # вибірка лише з назвами
        self.assertEqual(kand((n, skor), (n, povn))["kandydat"], "2")
        for insha in (dict(n, judgment_form="Вирок"), dict(n, court_name="Б")):
            self.assertEqual(kand((n, skor), (insha, povn))["kandydaty"], [], insha)

    def test_pidsumok_publikatsii(self):
        """Неповний файл — не «повна публікація»; переліки, підсумок і попередження — за тими самими документами."""
        m = modul()
        r = self.tx(m)
        p = m.publikatsii(str(self.t / "tx"), r)
        self.assertEqual({i: (v["publikatsiia"], v["prydatnist_motyvy"], v["tekhnichnyi_stan"][:8]) for i, v in p.items()}, {"1": ("povna", "tak", "справний"), "2": ("skorochena", "ni", "справний"), "3": ("ne_vstanovleno", "ni", "HTML зам")})
        self.assertEqual(m.pidsumok_publikatsii(p), dict(odynytsia="документ (doc_id) з дійсним текстом", perevireno=3, povna=1, skorochena=1, ne_vstanovleno=1, prydatni_dlia_motyviv=1, skorocheni_id=["2"], ne_vstanovleno_id=["3"], kandydaty_povnoho_tekstu={"2": ""}, balans_zbihaietsia=True))
        m.zapysaty_publikatsii(str(self.t), p)
        z = tsv(self.t / "_publikatsii.tsv")
        self.assertEqual(list(z[0]), ["doc_id", "tekhnichnyi_stan", "publikatsiia", "prydatnist_motyvy", "oznaka", "motyvy_znakiv", "kandydat_povnoho_tekstu", "skhozhist_rezoliutyvnoi", "usi_kandydaty"])
        self.assertEqual([(x["doc_id"], x["publikatsiia"], x["prydatnist_motyvy"], x["motyvy_znakiv"]) for x in z], [("1", "повна", "так", str(len(V.MOTYVY.strip()))), ("2", "скорочена (вступна й резолютивна частини)", "ні", ""), ("3", "не встановлено", "ні", str(len(V.MOTYVY[:500].strip())))])
        m = modul()
        m.uvaga_publikatsii({"1": dict(publikatsiia="ne_vstanovleno", tekhnichnyi_stan="справний", kandydat=""), "2": dict(publikatsiia="ne_vstanovleno", tekhnichnyi_stan="порожній", kandydat=""), "3": dict(publikatsiia="povna", tekhnichnyi_stan="справний", kandydat="")}, "t")
        self.assertEqual([u.split(" — ")[0] for u in m.UVAGA], ["1 текстів"])

    def test_pidsumok_poshuku(self):
        """Підсумок пошуку: скільки перевірено, які без тексту, які сумнівні; «без збігу» — окремо від неперевірених."""
        m = modul()
        self.tx(m)
        (self.t / "v.tsv.dzherela.txt").write_text("2024\tДСА\n", encoding="utf-8")
        out = str(self.t / "h.tsv")

        def grep(vyraz, invert=False):
            n = modul()
            n.cmd_grep(NS(pattern=vyraz, inp=str(self.t / "v.tsv"), dir=str(self.t / "tx"), out=out, case_sensitive=False, invert=invert, context=5, max_per_doc=9))
            p = json.loads(Path(out + ".docs.tsv.pidsumok.json").read_text(encoding="utf-8"))
            self.assertEqual((p["poperedzhennia"], p["publikatsii"]["perevireno"], p["komanda"], p["pattern"], p["invert"]), (n.UVAGA, 3, "grep", vyraz, invert))
            self.m = n
            return {k: p[k] for k in ("vhid", "perevireno_z_tekstom", "bez_tekstu_id", "mozhlyvo_nepovni_id", "zi_zbihom", "bez_zbihu_ne_vstanovleno_id", "vyklucheno_z_invert", "balans_zbihaietsia")}
        spil = dict(vhid=4, perevireno_z_tekstom=3, bez_tekstu_id=["4"], mozhlyvo_nepovni_id=["3"], balans_zbihaietsia=True)
        self.assertEqual(grep("немає такого"), dict(spil, zi_zbihom=0, bez_zbihu_ne_vstanovleno_id=["2", "3"], vyklucheno_z_invert=0))
        self.assertTrue(any("1 текстів можуть бути неповними" in u for u in self.m.UVAGA))
        self.assertEqual((Path(out + ".docs.tsv").read_text(encoding="utf-8").split(), Path(out).read_text(encoding="utf-8").split()), ([*tsv(self.t / "v.tsv")[0], "hits", "snippet"], ["doc_id", "cause_num", "adjudication_date", "judgment_form", "match", "fragment", "web_url"]))
        self.assertEqual(Path(out + ".docs.tsv.dzherela.txt").read_text(encoding="utf-8"), "2024\tДСА\n")
        self.assertEqual(grep("докази"), dict(spil, zi_zbihom=2, bez_zbihu_ne_vstanovleno_id=["2"], vyklucheno_z_invert=0))
        self.assertEqual([(x["doc_id"], x["hits"], x["snippet"].count(" … ")) for x in tsv(out + ".docs.tsv")], [("1", "20", 2), ("3", str(V.MOTYVY[:500].count("докази")), 2)])
        self.assertEqual(grep("докази", True), dict(spil, zi_zbihom=0, bez_zbihu_ne_vstanovleno_id=["2"], vyklucheno_z_invert=1))
        self.assertEqual(tsv(out + ".docs.neperevireni.tsv"), [dict(doc_id="2", cause_num="2/1/24", adjudication_date="2024-05-01", judgment_form="Ухвала", publikatsiia="скорочена (вступна й резолютивна частини)", tekhnichnyi_stan="справний", oznaka="(вступна та резолютивна частини)",
                                                                    kandydat_povnoho_tekstu="", web_url="https://reyestr.court.gov.ua/Review/2")])
        self.assertEqual(grep("немає такого", True)["zi_zbihom"], 1)
        self.assertEqual(grep("скаргу", True), dict(spil, zi_zbihom=0, bez_zbihu_ne_vstanovleno_id=[], vyklucheno_z_invert=0))
        self.assertFalse(Path(out + ".docs.neperevireni.tsv").exists())
        os.remove(self.t / "v.tsv.dzherela.txt")                                                                    # джерела попереднього пошуку не лишаються
        grep("докази")
        self.assertFalse(Path(out + ".docs.tsv.dzherela.txt").exists())


class Zvit(Teka):
    def test_excel(self):
        """Кожне значення — під своїм заголовком; посилання, текст, тип публікації й аркуш «Справи» — за тим самим документом."""
        import datetime as dt
        from openpyxl import load_workbook
        m = modul()
        r, t = dani_tekstiv()
        dod = dict(court_name="Суд 1", court_code="1", judge="Вигадько С. В.", justice_kind_name="Кримінальне", category_name="Інше", hits="2", snippet="фр")
        r = [dict(x, **dod) for x in r]
        r[1].update(cause_num="1/1/24", adjudication_date="2024-04-01", receipt_date="", court_name="", judge="Іванов І. І.", web_url="https://reyestr.court.gov.ua/?reg_numb=2")
        r[2].update(web_url="", adjudication_date="2024-04-20", hits="1")
        r[3].update(web_url="", doc_url="", status="0", date_publ="", cause_num="1/1/24-к")
        m.zberehty_teksty(str(self.t / "tx"), list(zip(r, t)))
        (self.t / "tx" / "3.html.flag").touch()
        m.xlsx_report(r, str(self.t / "r.xlsx"), ["2024\tДСА\n"], str(self.t / "tx"))
        wb = load_workbook(self.t / "r.xlsx")
        d = lambda s: dt.datetime.fromisoformat(s)
        ws = wb["Реєстр"]
        sh = [c.value for c in ws[1]]
        z = [dict(zip(sh, (c.value for c in x))) for x in ws.iter_rows(min_row=2)]
        self.assertEqual(z[0], {"№": 1, "Дата ухвалення": d("2024-05-01"), "Дата надходження": d("2024-05-02"), "Днів від ухвалення до надходження": 1, "Дата оприлюднення": d("2024-05-03"), "Суд": "Суд 1", "Суддя-доповідач": "Вигадько С. В.", "Форма": "Ухвала",
                                "Вид судочинства": "Кримінальне", "Категорія": "Інше", "Номер справи": "1/1/24", "Посилання": "відкрити", "Статус": "1", "doc_id": "1", "Текст": "є", "Публікація": "повна", "Придатний для аналізу мотивів": "так", "Імовірний повний текст (звірити)": None, "Збігів": "2", "Фрагмент": "фр"})
        self.assertEqual([(x["№"], x["Посилання"], x["Днів від ухвалення до надходження"], (x["Текст"] or "")[:20], x["Публікація"], x["Придатний для аналізу мотивів"]) for x in z[1:]],
                         [(2, "пошук на сайті", None, "є", "скорочена (вступна й резолютивна частини)", "ні"), (3, "текст (od.reyestr)", 12, "HTML замість RTF, ли", "не встановлено", "ні"), (4, None, 1, "немає (не завантажен", None, "ні (тексту немає)")])
        k = sh.index("Посилання") + 1
        self.assertEqual([ws.cell(i, k).hyperlink.target if ws.cell(i, k).hyperlink else None for i in range(2, 6)], [r[0]["web_url"], r[1]["web_url"], r[2]["doc_url"], None])
        self.assertEqual({ws.cell(2, sh.index(x) + 1).number_format for x in ("Дата ухвалення", "Дата надходження", "Дата оприлюднення")}, {"DD.MM.YYYY"})
        sp = [[c.value for c in x] for x in wb["Справи"].iter_rows()]
        self.assertEqual(sp[0], ["Номер справи", "Документів", "Перша дата ухвалення", "Остання дата ухвалення", "Суди (за першою появою)", "Судді-доповідачі", "Найбільше днів від ухвалення до надходження", "Написання номера в реєстрі"])
        self.assertEqual(sp[1:], [["1/1/24", 3, d("2024-04-01"), d("2024-05-01"), "1 → Суд 1", "Іванов І. І.; Вигадько С. В.", 1, "1/1/24; 1/1/24-к"], ["3/1/24", 1, d("2024-04-20"), d("2024-04-20"), "Суд 1", "Вигадько С. В.", 12, "3/1/24"]])
        self.assertEqual({wb["Справи"].cell(2, c).number_format for c in (3, 4)}, {"DD.MM.YYYY"})
        self.assertEqual([c.value for c in wb["Джерела"][1]], ["2024", "ДСА"])
        zap = dict(publikatsiia="skorochena", prydatnist_motyvy="ni", kandydat="77")
        with mock.patch.object(m, "publikatsii", lambda *a: {"1": zap}):
            m.xlsx_report(r, str(self.t / "r.xlsx"), None, str(self.t / "tx"))
        ws = load_workbook(self.t / "r.xlsx")["Реєстр"]
        self.assertEqual([ws.cell(i, sh.index("Імовірний повний текст (звірити)") + 1).value for i in (2, 3)], ["77", None])
        for x in r:
            del x["hits"]
        r[0].update(web_url="")
        m.xlsx_report(r, str(self.t / "r.xlsx"))                                                                     # без текстів і пошуку
        ws = load_workbook(self.t / "r.xlsx")["Реєстр"]
        self.assertEqual(([c.value for c in ws[1]][-1], ws.cell(2, 12).value, ws.cell(2, 12).hyperlink.target), ("doc_id", "текст (od.reyestr)", r[0]["doc_url"]))

    def lo(self, zbii=()):
        """Замість LibreOffice: PDF на одну сторінку за кожен файл, крім zbii."""
        from pypdf import PdfWriter
        self.zaluchene = []

        def run(argv, **k):
            tk = argv[argv.index("--outdir") + 1]
            for f in argv[argv.index("--outdir") + 2:]:
                i = Path(f).stem
                self.zaluchene.append(i)
                w = PdfWriter()
                if i not in zbii:
                    w.add_blank_page(100, 100)
                w.write(str(Path(tk, i + ".pdf")))
        return run

    def zvit(self, m, run, soffice="/x/soffice", pdf=True, **k):
        with mock.patch.object(m.subprocess, "run", run), mock.patch.object(m.shutil, "which", lambda n: soffice if n == os.path.basename(soffice or "") else None):
            m.cmd_report(NS(**{**dict(inp=str(self.t / "v.tsv"), dir=str(self.t / "tx"), xlsx=str(self.t / "r.xlsx"), pdf=str(self.t / "r.pdf") if pdf else None, force=False), **k}))
        return json.loads((self.t / "v.tsv.pidsumok.json").read_text(encoding="utf-8"))

    def test_pdf(self):
        """Зведений PDF: які документи увійшли, які — ні й чому; повторно — лише для того самого тексту."""
        from pypdf import PdfReader
        Teksty.tx(self, modul())
        m = modul()
        p = self.zvit(m, self.lo(zbii=("2",)))
        self.assertEqual(p["pdf"], dict(odynytsia="документ (doc_id)", vhid=4, u_pdf=2, storinok=2, bez_tekstu_id=["4"], ne_peretvoreno=1, peretvoreno_zaraz=2, povtorno_za_heshem=0))
        self.assertTrue(any("PDF містить 2 з 4 документів: без тексту — 1, не перетворено — 1" in u for u in m.UVAGA))
        self.assertEqual([x.title for x in PdfReader(self.t / "r.pdf").outline], ["2024-05-01 · Ухвала · 1/1/24 · 1", "2024-05-01 · Ухвала · 3/1/24 · 3"])
        self.assertEqual(p["manifest_zapusku"]["stvoreno"], {str(self.t / x): E.sha256_failu(self.t / x) for x in ("r.xlsx", "r.pdf")})
        self.assertEqual(p["manifest_zapusku"]["vhid"], {str(self.t / "v.tsv"): E.sha256_failu(self.t / "v.tsv")})
        p = self.zvit(modul(), self.lo(), soffice="/x/libreoffice")
        self.assertEqual((self.zaluchene, p["pdf"]["u_pdf"], p["pdf"]["povtorno_za_heshem"], p["pdf"]["ne_peretvoreno"]), (["2"], 3, 2, 0))
        self.assertEqual(self.zvit(modul(), self.lo(), pdf=False)["pdf"], {"stan": "не запитано"})

    def test_pdf_ne_stvoreno(self):
        """PDF не створено — старий файл прибрано, причину названо."""
        Teksty.tx(self, modul())
        for k, prychyna in ((dict(soffice=None), "перетворення відсутнє або невдале"), (dict(), "перевищено ліміт")):
            m = modul()
            (self.t / "r.pdf").write_bytes(b"staryi")
            if not k:
                r = tsv(self.t / "v.tsv")
                m.write_tsv(str(self.t / "v.tsv"), list(r[0]), [[str(i), *list(r[0].values())[1:]] for i in range(1, 2002)])
            with mock.patch.object(m, "xlsx_report", lambda rows, path, *a: Path(path).write_bytes(b"x")):
                p = self.zvit(m, self.lo(), **k)
            n = 4 if k else 2001
            self.assertEqual({x: p["pdf"][x] for x in ("stan", "prychyna", "vhid", "u_pdf", "storinok")}, dict(stan="не створено", prychyna=prychyna, vhid=n, u_pdf=0, storinok=0))
            self.assertEqual((len(p["pdf"]["propushcheni_id"]), (self.t / "r.pdf").exists(), list(p["manifest_zapusku"]["stvoreno"])), (n, False, [str(self.t / "r.xlsx")]))
            self.assertIn("PDF не створено — " + prychyna, m.UVAGA)

    def test_all(self):
        """all: файли попереднього запуску прибрано до початку; порожня вибірка не лишає старих; тексти — у власній теці."""
        for n_dok, no_pdf in ((0, False), (2, False), (2, True)):
            m, vykl = modul(), []
            naz = str(self.t / "x")
            for s in (".xlsx", ".pdf", ".tsv", ".tsv.pidsumok.json", ".tsv.dzherela.txt"):
                Path(naz + s).write_text("старе")
            m.cmd_meta = lambda a: E.write_tsv(a.out, ["doc_id"], [[i] for i in range(n_dok)])
            m.cmd_texts = lambda a: vykl.append((a.inp, a.dir, a.keep_rtf))
            m.cmd_report = lambda a: vykl.append((a.xlsx, a.pdf))
            m.cmd_all(NS(name=naz, no_pdf=no_pdf))
            self.assertEqual(sorted(x.name for x in self.t.glob("x*")), ["x.tsv"])
            self.assertEqual(vykl, [(naz + ".tsv", naz + "_texts", not no_pdf), (naz + ".xlsx", None if no_pdf else naz + ".pdf")] if n_dok else [])


class Zatrymka(T.Base):
    pusk = V.Vybirka.pusk

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        dni = [("Вигадько С. В.", "1", "3", "05", d) for d in (1, 2, 11)] + [("Вигадько С. В.", "2", "5", "06", 4)] + [("Іванов І. І.", "1", "3", "05", d) for d in (5, 7)] + [("Коваль К. К.", "1", "3", "05", 3), ("Коваль К. К.", "1", "3", "05", 3), ("Мороз М. М.", "1", "3", "05", 90)]
        dani = [V.dok(120001000 + i, judge=s, justice_kind=v, judgment_code=f, cause_num=f"1/{i}/24", adjudication_date=f"2024-{mis}-01 00:00:00+03", receipt_date=(E.__dict__["_dt"] if "_dt" in E.__dict__ else __import__("datetime")).date(2024, int(mis), 1).__add__(__import__("datetime").timedelta(days=d)).isoformat() + " 00:00:00+03", date_publ="2024-09-01 00:00:00+03")
                for i, (s, v, f, mis, d) in enumerate(dni)]
        dani.append(V.dok(120001099, judge="Вигадько С. В.", cause_num="1/99/24", adjudication_date="2024-05-10 00:00:00+03", receipt_date="2024-05-01 00:00:00+03"))
        dani.append(V.dok(120001098, judge="Вигадько С. В.", cause_num="1/98/24", status="0"))
        cls.local = tempfile.mkdtemp(dir=cls.tmp)
        with mock.patch.dict(T.DICTS, V.DOVIDNYKY):
            T.make_zip(os.path.join(cls.local, "edrsr_data_2024.zip"), 2024, rows=dani)
        cls.cache += "_z"

    def z(self, suddia="Вигадько С. В.", min_dok=1, *dod):
        from openpyxl import load_workbook
        _, m, kod = self.pusk("zatrymka", "--years", "2024", "--court", "2606", "--judge", suddia, "--min-dok", str(min_dok), "--porih", "4", *dod)
        self.assertIsNone(kod)
        p = json.loads(Path(self.work, "v.tsv.pidsumok.json").read_text(encoding="utf-8"))
        return p, {s.title: [[c.value for c in x] for x in s.iter_rows()] for s in load_workbook(Path(self.work, "v.xlsx")).worksheets}, m

    def test_excel(self):
        """Excel — ті самі показники, що в підсумку: кожен під своїм заголовком, для судді, інших і суду окремо."""
        import datetime as dt
        p, x, m = self.z()
        st = {"suddia": E._stat([1, 2, 4, 11], 4), "inshi": E._stat([3, 3, 5, 7, 90], 4), "sud": E._stat([1, 2, 3, 3, 4, 5, 7, 11, 90], 4)}
        self.assertEqual({k: p[k] for k in st}, st)
        kl = ("dokumentiv", "mediana", "p90", "max", "chastka_ponad_porih")
        self.assertEqual(x["Підсумок"][2:7], [[n, *(st[s][k] for s in ("suddia", "inshi", "sud"))] for n, k in zip(("Документів", "Медіана, днів", "90-й перцентиль, днів", "Максимум, днів", "Частка понад 4 дн., %"), kl)])
        z = {r[0]: r[1] for r in x["Підсумок"] if r[0]}
        self.assertEqual((z["Місце за медіаною серед суддів суду"], z["Період ухвалення"], z["Межа даних (найпізніше надходження)"], z["Суддя (записи ПІБ)"]), (
            "3 з 4 (однакова медіана ще в 1 суддів — однакове місце)", "2024-05-01 – 2024-06-01", "2024-07-30", "Вигадько С. В."))
        self.assertEqual([r[:2] + r[3:] for r in x["Судді суду"][1:]], [[1, "Мороз М. М.", *(E._stat([90], 4)[k] for k in kl)], [2, "Іванов І. І.", *(E._stat([5, 7], 4)[k] for k in kl)], [3, "Вигадько С. В.", *(st["suddia"][k] for k in kl)], [3, "Коваль К. К.", *(E._stat([3, 3], 4)[k] for k in kl)]])
        s = E._stat([1, 2, 11], 4)
        i = E._stat([3, 3, 5, 7, 90], 4)
        nep = "неповний: пізні надходження ще можуть бути невідомі"
        self.assertEqual(x["Помісячно"][1:], [["2024-05", 3, s["mediana"], s["p90"], 5, i["mediana"], i["p90"], "так"], ["2024-06", 1, 4, 4, 0, None, None, "так" if 30 >= st["sud"]["p90"] else nep]])
        self.assertEqual(x["За видом і формою"][1:], [["Кримінальне", "Ухвала", 1, 4, 4, 0, None, None], ["Цивільне", "Рішення", 3, s["mediana"], s["p90"], 5, i["mediana"], i["p90"]]])
        self.assertEqual(x["Топ документів"][1], [11, "1/2/24", dt.datetime(2024, 5, 1), dt.datetime(2024, 5, 12), dt.datetime(2024, 9, 1), "Рішення", "Цивільне", "Вигадько С. В.", "https://reyestr.court.gov.ua/Review/120001002"])
        self.assertEqual((x["Джерела"][1][0], [r[1] for r in x["Джерела"] if r[0] == "Попередження"] == [u for u in m.UVAGA]), ("2024", True))
        self.assertEqual((p["misce"], p["misce_rivnykh"], p["suddiv"], p["bez_mistsia"], p["vyklucheno_bez_daty"], p["vylucheno_status0"], p["identyfikatsiia"], list(p["dzherela"])), (3, 2, 4, "", 1, 1, "однозначна", ["2024"]))
        self.assertTrue(any("1 документів без дати або з датою надходження раніше ухвалення" in u for u in m.UVAGA))
        t = tsv(Path(self.work, "v.tsv"))
        self.assertEqual([(r["dniv_vid_ukhvalennia_do_nadkhodzhennia"], r["doc_id"]) for r in t], [("11", "120001002"), ("4", "120001003"), ("2", "120001001"), ("1", "120001000")])
        self.assertEqual({k: t[0][k] for k in t[0] if k != "dniv_vid_ukhvalennia_do_nadkhodzhennia"}, dict(doc_id="120001002", cause_num="1/2/24", adjudication_date="2024-05-01", receipt_date="2024-05-12", date_publ="2024-09-01", judge="Вигадько С. В.", court_name="Печерський районний суд міста Києва",
                                                                                              judgment_form="Рішення", justice_kind_name="Цивільне", web_url="https://reyestr.court.gov.ua/Review/120001002"))

    def test_bez_mistsia(self):
        """Замало документів чи неоднозначне ПІБ — місця немає, і причину названо однаково в журналі, Excel і підсумку."""
        p, x, m = self.z("Іванов І. І.", 3)
        z = {r[0]: r[1] for r in x["Підсумок"] if r[0]}
        self.assertEqual((p["misce"], p["bez_mistsia"], z["Місце за медіаною серед суддів суду"], x["Судді суду"][-1][:2]), (None, "менше 3 документів", "не обчислено: менше 3 документів", ["без місця (< 3 док.)", "Іванов І. І."]))
        self.assertTrue(any("не обчислено: менше 3 документів" in s for s in m.ZHURNAL))
        self.assertTrue(any("показники охоплюють усі види судочинства" in u for u in m.UVAGA))
        for dod in (("--kind", "1"), ("--form", "3")):
            p, x, m = self.z("Іванов І. І.", 1, *dod)
            self.assertFalse(any("показники охоплюють усі види судочинства" in u for u in m.UVAGA), dod)
        self.assertEqual((p["misce"], p["misce_rivnykh"], {r[0]: r[1] for r in x["Підсумок"] if r[0]}["Місце за медіаною серед суддів суду"]), (2, 1, "2 з 4"))


class Erdr(unittest.TestCase):
    def test_storonnii_kontekst(self):
        """17 цифр після слів «рахунок», «IBAN», «паспорт» тощо — не номер провадження. На 4.8.7 падає («договір №»)."""
        for t in ("рахунок", "IBAN", "р/р", "МФО", "код ЄДРПОУ", "РНОКПП", "ІПН", "паспорт", "телефон", "тел.", "картка", "накладна", "договір", "поліс", "квитанція", "ID", "№ документа"):
            a = E.erdr_analiz(f"УХВАЛА\nСуд. {t} {N1}", None)
            self.assertEqual((a["nomery"], [n for n, _ in a["vidkynuti"]]), ({}, [N1]), t)

    def test_pozytsiia_bez_zaholovkiv(self):
        """Де в акті названо номер, якщо заголовків частин немає."""
        poz = lambda t: E.erdr_analiz(t, None)["nomery"][N1]["pozytsiia"]
        pr, dovho = f"Провадження № {N1}. ", "Слово без заголовка. " * 200
        self.assertEqual(poz("УХВАЛА\n" + "Слово. " * 50 + pr + V.REZ), "shapka")            # скорочена публікація: усе до резолютивної
        self.assertEqual(poz("УХВАЛА\n" + dovho + pr + V.REZ), "shapka")
        self.assertEqual(poz("УХВАЛА\n" + dovho + "Оскільки так. " + pr + V.REZ), "motyvuvalna")
        self.assertEqual(poz("УХВАЛА\n" + pr + dovho + "Оскільки так. " + V.REZ), "shapka")

    def erdr(self, t, teksty, **k):
        """cmd_erdr за текстами вибірки → (рядки, рядки .opysky.tsv, попередження, підсумок)."""
        r = [dict(doc_id=str(i), cause_num=f"1/{i}/24", adjudication_date="2024-05-01", court_name="Суд", judge="А", judgment_form="Ухвала", justice_kind="2", web_url=f"https://reyestr.court.gov.ua/Review/{i}", doc_url="") for i in range(1, len(teksty) + 2)]
        m = modul()
        m.write_tsv(t + "/v.tsv", list(r[0]), [list(x.values()) for x in r])
        m.zberehty_teksty(t + "/tx", [(a, "УХВАЛА\n" + b + "\nВСТАНОВИВ:\n" + V.MOTYVY + V.REZ) for a, b in zip(r, teksty)])
        m.cmd_erdr(NS(**{**dict(inp=t + "/v.tsv", dir=t + "/tx", out=t + "/e.tsv", nomer=None, case=None, maks_sprav=None), **k}))
        f = t + "/e.opysky.tsv"
        return tsv(t + "/e.tsv"), tsv(f) if os.path.exists(f) else None, m.UVAGA, json.loads(Path(t, "e.tsv.pidsumok.json").read_text(encoding="utf-8"))

    def test_vidkynuti_u_vybirtsi(self):
        """Число з роком після ухвалення акта — не номер; усе відкинуте й сумнівне — у переліку з причиною та в попередженні."""
        pizn, shozhyi = "12025100000000001", "12024100000000002"
        w = {i: f"https://reyestr.court.gov.ua/Review/{i}" for i in (1, 2)}
        with tempfile.TemporaryDirectory() as t:
            v, o, u, p = self.erdr(t, [f"ЄРДР № {pizn}", f"ЄРДР № {N1}, ЄРДР № {shozhyi}"])
            self.assertEqual([(x["erdr"], x["doc_id"]) for x in v], [(N1, "2"), (shozhyi, "2")])
            self.assertEqual(o, [dict(doc_id="1", cause_num="1/1/24", nomer_u_teksti=pizn, tsyfr="17", imovirnyi="", imovirnyi_z="", prychyna="рік 2025 — після року ухвалення акта (2024)", web_url=w[1]),
                                 dict(doc_id="2", cause_num="1/2/24", nomer_u_teksti=shozhyi, tsyfr="17", imovirnyi=N1, imovirnyi_z="dokument", prychyna="різниться однією цифрою з номером того самого документа — можлива описка заміною; обидва номери лишаються, звірити", web_url=w[2])])
            for x in ("1 17-значних чисел вигляду номера ЄРДР відкинуто", "1 пар номерів в одному документі різняться однією цифрою", "для 1 документів немає тексту", "згадка іншого провадження (контекст ЄРДР) — 1"):
                self.assertTrue(any(x in y for y in u), (x, u))
            self.assertFalse(any("імовірні описки" in x or "скорочені публікації" in x for x in u))
            self.assertEqual((p["vidkynuti"][0][:2], p["zamina_tsyfry"], p["spilni_za_nomeramy_provadzhennia"]), (["1", pizn], [["2", N1, shozhyi]], {}))
        with tempfile.TemporaryDirectory() as t:
            _, o, u, _ = self.erdr(t, [f"ЄРДР № {pizn}"])                                                          # лише відкинуте число — перелік теж є
            self.assertEqual(len(o), 1)
        with tempfile.TemporaryDirectory() as t:
            _, o, u, _ = self.erdr(t, [f"ЄРДР № {N1}, провадження № {N2[:-1]}"])
            self.assertEqual((o[0]["nomer_u_teksti"], o[0]["tsyfr"], o[0]["prychyna"]), (N2[:-1], "16", "інша кількість цифр"))
            self.assertTrue(any("1 номерів після «провадження №» не мають формату ЄРДР" in x for x in u))
        with tempfile.TemporaryDirectory() as t:
            _, o, u, _ = self.erdr(t, [f"ЄРДР № {N1}"])
            self.assertEqual((o, [x for x in u if "відкинуто" in x or "різняться" in x or "описки" in x or "без підтвердження" in x]), (None, []))

    def test_masovi_nomery(self):
        """Номер понад 10 справ — «масовий» і після решти; прибраний --maks-sprav — названо в попередженні."""
        with tempfile.TemporaryDirectory() as t:
            v, _, _, p = self.erdr(t, [f"ЄРДР № {N1}"] * 10)
            self.assertEqual(({x["masovyi"] for x in v}, {x["sprav"] for x in v}, p["masovykh"]), ({"0"}, {"10"}, 0))
        with tempfile.TemporaryDirectory() as t:
            teksty = [f"ЄРДР № {N1}"] * 11 + [f"ЄРДР № {N2}"]
            v, _, _, p = self.erdr(t, teksty)
            self.assertEqual(([x["erdr"] for x in v], v[1]["masovyi"], p["masovykh"], list(p["spilni"])), ([N2] + [N1] * 11, "1", 1, [N1]))
            v, _, u, p = self.erdr(t, teksty, maks_sprav=10)
            self.assertEqual(([x["erdr"] for x in v], p["prybrano_maks_sprav"]), ([N2], {N1: 11}))
            self.assertTrue(any("з виводу прибрано 1 номерів, що об'єднують більше справ (найбільший — 11 справ)" in x for x in u), u)

    def test_mezhi_pokazhchyka(self):
        """Що покажчик ЄРДР охоплює, а що ні: кожна кількість — під своєю назвою, невідоме — «невідомо», а не нуль."""
        import datetime as dt
        import duckdb
        with tempfile.TemporaryDirectory() as t:
            con = duckdb.connect()
            for f, kol in (("pary", "'1' AS erdr, '1' AS k, 'shapka' AS pozytsiia, 1::BIGINT AS doc_id, '1/1/24' AS cause_num, DATE '2024-01-01' AS adjudication_date, 'С' AS court_name, 'А' AS judge, 'У' AS judgment_form"), ("dok", "1::BIGINT AS doc_id"),
                           ("opysky", "'9' AS nomer, 1::BIGINT AS doc_id, '1/1/24' AS cause_num, DATE '2024-01-01' AS adjudication_date, 'С' AS court_name, 'А' AS judge, 'У' AS judgment_form")):
                con.execute(f"COPY (SELECT {kol}) TO '{t}/{f}_2024.parquet' (FORMAT parquet)")

            def pusk(kilkist, **k):
                m = modul()
                meta = {**dict(tag="e-1", zibrano="2026-12-20T10:00", perevireno=None, sudy={"2606": "Печерський"}, roky=[2023, 2024], vyd="кримінальні", kilkist=kilkist, ne_v_metadanykh=9), **k}
                m.erdr_ix_teka, m.kyiv_now = lambda: (meta, t), lambda: dt.datetime(2026, 12, 22, 12)
                m.cmd_erdr_ix(NS(nomer=N1, case=None, out=t + "/e.tsv", maks_sprav=None))
                return m.MEZHI["pokazhchyk_erdr"], m.UVAGA
            povni = {y: dict(nemaie_failu=1, bez_adresy=2, neprydatnyi_tekst=3, bez_nomera=4, vylucheno=5, ne_zavantazheno=6) for y in ("2023", "2024")}
            z, u = pusk(povni, vidbytky_vid="2026-12-01", zvirka_vmistu={"chastka": 13, "ostannia": "2026-12-20"})
            self.assertEqual({k: v for k, v in z.items() if k != "zminy_pislia_zboru"}, dict(reliz="e-1", zibrano="2026-12-20T10:00", perevireno=None, ne_zavantazheno=12, nemaie_failu_404=2, vylucheno=10, bez_adresy_tekstu=4, neprydatnyi_tekst=6, z_tekstom_bez_nomera=8,
                                                                                         sudy=["2606"], roky=[2023, 2024], chastkovi_pokaznyky={}, kilkist_za_rokamy=povni, ne_v_metadanykh=9))
            for x in ("відстежуються з 2026-12-01", "13 тижнів; остання — 2026-12-20)"):
                self.assertIn(x, z["zminy_pislia_zboru"])
            self.assertFalse(any("без відбитків" in x or "понад 3 доби" in x for x in u))
            z, u = pusk({"2023": povni["2023"], "2024": {"ne_zavantazheno": 1}})                                    # один рік — старої схеми
            nev = "невідомо (бракує даних за окремі або всі роки)"
            self.assertEqual((z["ne_zavantazheno"], z["nemaie_failu_404"], z["vylucheno"], z["bez_adresy_tekstu"], z["neprydatnyi_tekst"], z["z_tekstom_bez_nomera"]), (None, None, None, "невідомо (у старій схемі входять у «vylucheno»)", nev, nev))
            self.assertEqual(z["chastkovi_pokaznyky"], {k: {"vidomo": povni["2023"][k], "nevidomi_roky": ["2024"]} for k in ("nemaie_failu", "bez_adresy", "neprydatnyi_tekst", "bez_nomera")})
            self.assertEqual(z["zminy_pislia_zboru"], "зміни метаданих і текстів після збору документа не відстежено (реліз без відбитків)")
            self.assertTrue(any("без відбитків метаданих" in x for x in u))
            z, u = pusk({"2024": dict(vylucheno=5, ne_zavantazheno=6)}, vidbytky_vid="2026-12-01")
            self.assertEqual((z["ne_zavantazheno"], z["nemaie_failu_404"], z["vylucheno"], z["z_tekstom_bez_nomera"], "ще не проводилась" in z["zminy_pislia_zboru"]), (6, None, 5, nev, True))
            self.assertTrue(any("скільки з них — 404" in x for x in u))


if __name__ == "__main__":
    unittest.main()

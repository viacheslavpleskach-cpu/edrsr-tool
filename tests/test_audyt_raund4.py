"""Регресійні тести за незалежним аудитом ЄДРСР (раунд 1, 20.12.2026), четверта черга: № 4, 17, 19, 20.

Автор: В'ячеслав Плескач. Запуск: python3 -m unittest discover -s tests -v (потрібні duckdb, openpyxl, striprtf).
Без мережі: тексти — синтетичні, за будовою реальних актів контрольної справи (знеособлені маркери, без імен).

№ 4 (рецензія раунду 2, розд. 2 і «Контрольні дані для № 4»): технічно справний файл може бути скороченою публікацією
(лише вступна й резолютивна частини). Окремо — технічний стан, тип публікації, придатність для аналізу мотивів;
непевне — «не встановлено». Для скорочених 121455182, 122294293, 132005228, 134048448 кандидати повного тексту —
121471422, 122294294, 132005263, 134048450; усі дев'ять ID зберігаються; контрольний 122425418 (та сама дата 10.09.2024)
до пари не приєднується. Повний акт, у якому згадано скорочене оголошення іншого рішення, — не скорочений; роз'яснення
«якщо проголошено лише скорочене …» — не ознака. grep --invert не видає скорочену публікацію за «фрагмента немає».
№ 17: рік у номері 2012–2039 (вираз пропускав 2010–2011); стороннє 17-значне число з допустимим роком («рахунок»);
рік після ухвалення акта; дві згадки в одному акті — номер провадження акта окремо від згадки іншого провадження;
описка заміною цифри — позначається, текст не виправляється; покажчик, зібраний за старим виразом, — пари з 2010 р.
відкидаються під час пошуку.
№ 19–20 (zatrymka): групи з 19 і 20 документів за порогу 20 — місце лише другій (і шуканому судді — так само);
однакова медіана за різного p90 — однакове місце; джерела вибірки суду — у підсумку; показник названо «дні від
ухвалення до надходження» (і в загальному Excel); вилучені й неповні останні місяці — у попередженнях.
На edrsr.py 4.5.1 тести не проходять, на 4.6.0 — проходять.
Запис 222 реєстру пропозицій (клас Pokazhchyk222): збирач покажчика ЄРДР 1.6.0 пише тип зв'язку (zviazok) і тип
публікації; читач edrsr.py 4.6.1 показує їх, пари старих збірок — «невідомо» з попередженням; роки з колонкою й без
неї читаються разом. На erdr_indeks.py 1.5.0 / edrsr.py 4.6.0 не проходять.
"""
import csv, json, os, shutil, sys, tempfile, types, unittest
os.environ.setdefault('EDRSR_TESTY_FILE', '1')   # edrsr.py 4.6.2 (аудит № 30): file:// — лише в офлайн-тестах
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import test_edrsr as T                      # noqa: E402
import test_erdr_indeks as TE               # noqa: E402

E = T.E
KOL = ['doc_id', 'cause_num', 'adjudication_date', 'receipt_date', 'judge', 'court_code', 'court_name', 'judgment_code',
       'judgment_form', 'doc_url', 'web_url', 'status', 'date_publ']
SPRAVA = '757/99999/24-к'
N = '12024000000099994'

SHAPKA = ('печерський районний суд міста києва\nСправа № 757/99999/24-к\nпр. 1-кп-2223/24\nУХВАЛА\nІМЕНЕМ УКРАЇНИ\n'
          '{data} Печерський районний суд міста Києва у складі:\nголовуючого судді - ОСОБА_1 ,\nза участю прокурора - '
          'ОСОБА_2 , обвинуваченого - ОСОБА_3 , захисника - ОСОБА_4 ,\nрозглянувши у відкритому судовому засіданні '
          '{predmet} у кримінальному провадженні № ' + N + ' від 22.05.2024 за обвинуваченням ОСОБА_3 у вчиненні '
          'кримінального правопорушення, передбаченого ч. 1 ст. 14, ч. 3 ст. 27, п. п. 6, 11, 12 ч. 2 ст. 115 КК '
          'України,\n')
MOTYVY = ('ВСТАНОВИВ:\n' + 'Сторона обвинувачення просила задовольнити клопотання, посилаючись на обставини справи. '
          'Сторона захисту заперечувала. Суд, вислухавши учасників, дослідивши матеріали, з огляду на практику '
          'Європейського суду з прав людини та відповідно до вимог КПК України, дійшов висновку про таке. ' * 6 + '\n'
          'Керуючись ст. ст. 176-178, 183, 331 КПК України, суд,\n')
SKOR = ('на підставі ч. 2 ст. 376 КПК України суд проголошує вступну та резолютивну частини ухвали.\n'
        'Керуючись ст. ст. 176-178, 183, 331 КПК України, суд,\n')
REZ = {'vidvid': 'УХВАЛИВ:\nЗаяву - залишити без задоволення.\nУхвала оскарженню не підлягає.\nСуддя ОСОБА_1\n',
       'varta': 'УХВАЛИВ:\nКлопотання прокурора - задовольнити.\nПродовжити строк дії запобіжного заходу у виді тримання '
                'під вартою відносно обвинуваченого ОСОБА_3 строком на 60 днів.\nУхвала може бути оскаржена до '
                'Київського апеляційного суду протягом 7 (семи) днів з дня її проголошення.\nСуддя ОСОБА_1\n',
       'zakryttia': 'ухвалив:\nКримінальне провадження в частині обвинувачення ОСОБА_5 закрити у зв`язку зі смертю '
                    'обвинуваченого.\nСкасувати арешт майна.\nУхвала може бути оскаржена в апеляційному порядку '
                    'протягом семи днів.\nСуддя ОСОБА_1\n'}
# (doc_id, дата, повна?, резолютивна, предмет) — контрольна справа рецензії
KONTROL = [('121455182', '2024-09-04', False, 'vidvid', 'заяву про відвід судді'),
           ('121471422', '2024-09-04', True, 'vidvid', 'заяву про відвід судді'),
           ('122294293', '2024-09-10', False, 'varta', 'клопотання про продовження строку тримання під вартою'),
           ('122294294', '2024-09-10', True, 'varta', 'клопотання про продовження строку тримання під вартою'),
           ('122425418', '2024-09-10', True, 'zakryttia', 'клопотання про закриття провадження щодо ОСОБА_5'),
           ('132005228', '2025-11-05', False, 'vidvid', 'заяву про відвід прокурора'),
           ('132005263', '2025-11-05', True, 'vidvid', 'заяву про відвід прокурора'),
           ('134048448', '2025-12-09', False, 'varta', 'клопотання про продовження строку тримання під вартою'),
           ('134048450', '2025-12-09', True, 'varta', 'клопотання про продовження строку тримання під вартою')]
OCHIKUVANI_PARY = {'121455182': '121471422', '122294293': '122294294', '132005228': '132005263',
                   '134048448': '134048450'}


def tekst(data, povna, rez, predmet, motyvy=MOTYVY):
    return SHAPKA.format(data=data, predmet=predmet) + (motyvy if povna else SKOR) + REZ[rez]


def ryadok(i, data, sprava=SPRAVA, sud='2606', kod='5', forma='Ухвала'):
    return {'doc_id': i, 'cause_num': sprava, 'adjudication_date': data, 'receipt_date': data, 'judge': 'Суддя А. А.',
            'court_code': sud, 'court_name': 'Печерський районний суд міста Києва', 'judgment_code': kod,
            'judgment_form': forma, 'doc_url': f'file:///{i}.rtf', 'web_url': f'https://reyestr.court.gov.ua/Review/{i}',
            'status': '1', 'date_publ': data}


class Robocha(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='audyt4_')
        self.tx = os.path.join(self.d, 'tx')
        self.cwd = os.getcwd()
        os.chdir(self.d)
        E.UVAGA.clear()
        E.MEZHI.clear()

    def tearDown(self):
        os.chdir(self.cwd)
        shutil.rmtree(self.d, ignore_errors=True)

    def vybirka(self, path, rows):
        with open(path, 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, KOL, delimiter='\t', lineterminator='\n')
            w.writeheader()
            for r in rows:
                w.writerow(r)

    def kontrol(self, dodatkovi=()):
        rows, pary = [], []
        for i, data, povna, rez, predmet in KONTROL:
            r = ryadok(i, data)
            rows.append(r)
            pary.append((r, tekst(data, povna, rez, predmet)))
        for r, t in dodatkovi:
            rows.append(r)
            pary.append((r, t))
        E.zberehty_teksty(self.tx, pary)
        return rows

    def tsv(self, path):
        with open(path, encoding='utf-8') as f:
            return list(csv.DictReader(f, delimiter='\t'))


class Publikatsii4(Robocha):
    def test_kontrolni_pary_i_kontrolnyi_akt(self):
        rows = self.kontrol()
        pub = E.publikatsii(self.tx, rows)
        self.assertEqual(sorted(pub), sorted(i for i, *_ in KONTROL))                 # усі дев'ять ID збережено
        skor = {i for i, v in pub.items() if v['publikatsiia'] == 'skorochena'}
        self.assertEqual(skor, set(OCHIKUVANI_PARY))
        for i in skor:
            self.assertEqual(pub[i]['prydatnist_motyvy'], 'ni')
            self.assertEqual(pub[i]['tekhnichnyi_stan'], 'справний')               # технічно справний файл
            self.assertEqual(pub[i]['kandydat'], OCHIKUVANI_PARY[i])
        for i in set(pub) - skor:
            self.assertEqual((pub[i]['publikatsiia'], pub[i]['prydatnist_motyvy']), ('povna', 'tak'))
        # контрольний акт тієї самої дати не стає кандидатом за датою
        self.assertNotEqual(pub['122294293']['kandydat'], '122425418')
        self.assertTrue(any(k.startswith('122425418 ') for k in pub['122294293']['kandydaty']))

    def test_povnyi_akt_zi_zghadkoiu_skorochenoho_inshoho(self):
        motyvy = ('ВСТАНОВИВ:\nУхвалою суду від 04.09.2024 (вступна та резолютивна частини) заяву про відвід залишено без '
                  'задоволення; на підставі ч. 2 ст. 376 КПК України суд тоді проголошує вступну та резолютивну частини '
                  'ухвали, а повний текст тієї ухвали буде проголошено пізніше, про що зазначено в журналі. '
                  + 'Суд, дослідивши матеріали та з огляду на доводи сторін, відповідно до КПК України дійшов висновку. ' * 8
                  + '\nКеруючись ст. 331 КПК України, суд,\n')
        r = ryadok('140000001', '2024-10-01')
        E.zberehty_teksty(self.tx, [(r, tekst('2024-10-01', True, 'varta', 'клопотання', motyvy=motyvy))])
        v = E.publikatsii(self.tx, [r])['140000001']
        self.assertEqual(v['publikatsiia'], 'povna')
        self.assertGreater(v['zghadky'], 0)

    def test_roziasnennia_umovy_ne_oznaka(self):
        rez = REZ['varta'] + ('Якщо в судовому засіданні було проголошено лише скорочене (вступну та резолютивну частини) '
                              'судове рішення, строк обчислюється з дня отримання копії повного тексту.\n')
        t = SHAPKA.format(data='2024-10-02', predmet='клопотання') + MOTYVY + rez
        self.assertEqual(E.vyd_publikatsii(t)['publikatsiia'], 'povna')

    def test_neznaiomyi_format_ne_vstanovleno(self):
        t = 'Суддя, розглянувши заяву, дійшов висновку. Керуючись ст. 1, суддя\nУХВАЛИВ:\nЗаяву повернути.\n'
        self.assertEqual(E.vyd_publikatsii(t)['publikatsiia'], 'ne_vstanovleno')

    def test_texts_pidsumok_i_tsv(self):
        rows = self.kontrol()
        self.vybirka('v.tsv', rows)
        a = types.SimpleNamespace(inp='v.tsv', dir=self.tx, keep_rtf=False, threads=2)
        with mock.patch.object(E, 'log'):
            E.cmd_texts(a)                                       # усі тексти вже є (маніфест) — без мережі
        p = json.load(open('v.tsv.pidsumok.json', encoding='utf-8'))['teksty']['publikatsii']
        self.assertEqual((p['perevireno'], p['skorochena'], p['povna'], p['ne_vstanovleno']), (9, 4, 5, 0))
        self.assertTrue(p['balans_zbihaietsia'])
        t = {r['doc_id']: r for r in self.tsv(os.path.join(self.tx, '_publikatsii.tsv'))}
        self.assertEqual(t['121455182']['kandydat_povnoho_tekstu'], '121471422')
        self.assertTrue(any('скорочених публікацій' in u for u in E.UVAGA))

    def test_grep_invert_bez_skorochenykh(self):
        rows = self.kontrol()
        self.vybirka('v.tsv', rows)
        a = types.SimpleNamespace(inp='v.tsv', dir=self.tx, out='h.tsv', pattern='Європейського суду', invert=True,
                                  case_sensitive=False, context=40, max_per_doc=3)
        with mock.patch.object(E, 'log'):
            E.cmd_grep(a)
        bez = {r['doc_id'] for r in self.tsv('h.tsv.docs.tsv')}
        self.assertFalse(bez & set(OCHIKUVANI_PARY))                     # «фрагмента немає» — не за скороченими
        self.assertEqual({r['doc_id'] for r in self.tsv('h.tsv.docs.neperevireni.tsv')}, set(OCHIKUVANI_PARY))
        p = json.load(open('h.tsv.docs.tsv.pidsumok.json', encoding='utf-8'))
        self.assertEqual(p['vyklucheno_z_invert'], 4)

    def test_excel_kolonky(self):
        rows = self.kontrol()
        out = os.path.join(self.d, 'r.xlsx')
        with mock.patch.object(E, 'log'):
            E.xlsx_report(rows, out, None, self.tx)
        import openpyxl
        ws = openpyxl.load_workbook(out)['Реєстр']
        head = [c.value for c in ws[1]]
        for k in ('Публікація', 'Придатний для аналізу мотивів', 'Імовірний повний текст (звірити)',
                  'Днів від ухвалення до надходження'):
            self.assertIn(k, head)
        self.assertNotIn('Затримка надсилання, днів', head)                 # № 20
        ry = {ws.cell(i, head.index('doc_id') + 1).value: ws.cell(i, head.index('Публікація') + 1).value
              for i in range(2, ws.max_row + 1)}
        self.assertTrue(ry['132005228'].startswith('скорочена'))


class Erdr17(Robocha):
    def test_rik_2010_ne_nomer(self):
        self.assertEqual(E.erdr_nomery('рахунок 12010000000000001'), [])
        an = E.erdr_analiz('у кримінальному провадженні № 12010000000000001')
        self.assertIn('до запровадження', an['vidkynuti'][0][1])

    def test_storonnie_chyslo_z_dopustymym_rokom(self):
        an = E.erdr_analiz('кошти перераховано на рахунок № 12024000000000001 у банку', '2025-01-10')
        self.assertEqual(an['nomery'], {})
        self.assertIn('сторонній контекст', an['vidkynuti'][0][1])
        # без жодного контексту — кандидат, а не зв'язок
        an = E.erdr_analiz('Дані: 12024000000000002.', '2025-01-10')
        self.assertEqual(an['nomery']['12024000000000002']['zviazok'], 'kandydat')

    def test_maibutnii_rik(self):
        an = E.erdr_analiz('у кримінальному провадженні № 12026000000000001', '2024-05-01')
        self.assertEqual(an['nomery'], {})
        self.assertIn('після року ухвалення акта', an['vidkynuti'][0][1])
        self.assertEqual(E.erdr_nomery('у кримінальному провадженні № 12039000000000001'), [])   # пізніше поточного

    def test_dvi_zghadky_v_odnomu_akti(self):
        inshyi = '12021000000001477'
        motyvy = ('ВСТАНОВИВ:\nСуддя брала участь як слідчий суддя у кримінальному провадженні № ' + inshyi + ', з якого '
                  'виділено кримінальне провадження № ' + N + '. ' + 'Суд, відповідно до КПК, дійшов висновку. ' * 20
                  + '\nКеруючись ст. 81 КПК України, суд,\n')
        t = tekst('2024-09-04', True, 'vidvid', 'заяву про відвід судді', motyvy=motyvy)
        an = E.erdr_analiz(t, '2024-09-04')
        self.assertEqual(an['nomery'][N]['zviazok'], 'provadzhennia_akta')
        self.assertEqual(an['nomery'][N]['zghadok'], 2)
        self.assertEqual(an['nomery'][inshyi]['zviazok'], 'zghadka')
        # erdr --in: колонка zviazok; спільний номер справ лише через згадку — не «за номерами провадження»
        r1, r2 = ryadok('1', '2024-09-04'), ryadok('2', '2023-03-01', sprava='757/99998/23-к')
        t2 = SHAPKA.replace(N, inshyi).format(data='2023-03-01', predmet='клопотання') + MOTYVY + REZ['varta']
        E.zberehty_teksty(self.tx, [(r1, t), (r2, t2)])
        self.vybirka('v.tsv', [r1, r2])
        a = types.SimpleNamespace(inp='v.tsv', dir=self.tx, out='e.tsv', nomer=None, maks_sprav=None)
        with mock.patch.object(E, 'log'):
            E.cmd_erdr(a)
        zv = {(r['erdr'], r['doc_id']): r['zviazok'] for r in self.tsv('e.tsv')}
        self.assertTrue(zv[(inshyi, '1')].startswith('згадка'))
        self.assertTrue(zv[(inshyi, '2')].startswith('номер провадження акта'))
        p = json.load(open('e.tsv.pidsumok.json', encoding='utf-8'))
        self.assertIn(inshyi, p['spilni'])                                  # спільний номер — є
        self.assertEqual(p['spilni_za_nomeramy_provadzhennia'], {})         # але лише через згадку

    def test_opyska_zaminoiu_ne_vypravliaietsia(self):
        t = ('у кримінальному провадженні № 12024000000099994. Матеріали кримінального провадження № '
             '12024000000099944 направити.')
        an = E.erdr_analiz(t, '2024-09-04')
        self.assertEqual(set(an['nomery']), {'12024000000099994', '12024000000099944'})   # обидва лишаються
        self.assertEqual(an['zamina'], [('12024000000099994', '12024000000099944')])

    def test_pokazhchyk_staroho_vyrazu_2010(self):
        ix = TE.IndeksTests('test_imovirni')
        ix.setUp()
        try:
            rows = [TE.doc(1, '991/1/24', '2024-03-01')]
            # покажчик, зібраний старим виразом (роки 2010–2039): пара з роком 2010
            ix.zapys(rows, {'1': (1, {'12010000000000001': 'shapka', '12024000000099994': 'shapka'}, [])})
            vyd = os.path.join(ix.d, 'vyd')
            TE.X.cmd_publikuj(types.SimpleNamespace(dir=ix.ix, repo='test/test', zalyshyty=2, lokalno=vyd, lantsiuh=''))
            env = {**os.environ, 'EDRSR_ERDR': vyd, 'HOME': ix.d, 'USERPROFILE': ix.d, 'EDRSR_CACHE': os.path.join(ix.d, 'kesh')}
            import subprocess
            r = subprocess.run([sys.executable, '-I', TE.SCRIPT, 'erdr', '--nomer', '12010000000000001', '--out', 'q.tsv'],
                               cwd=ix.d, env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(ix.d, 'q.tsv'), encoding='utf-8') as f:
                self.assertEqual(list(csv.DictReader(f, delimiter='\t')), [])
            self.assertIn('відкинуто', r.stderr)
        finally:
            ix.tearDown()

    def test_indeks_rozbir_pizniy_rik(self):
        nomery, opysky = TE.X.rozbir('у кримінальному провадженні № 12025000000000001', '2024-03-01')
        self.assertEqual(nomery, {})
        self.assertIn('12025000000000001', opysky)


class Zatrymka19_20(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        E.UVAGA.clear()
        E.MEZHI.clear()

    def tearDown(self):
        self.tmp.cleanup()

    def zapusk(self, hrupy, min_dok=20):
        """hrupy: [(суддя, [дні документів])]."""
        def meta(a):
            with open(a.out, 'w', encoding='utf-8', newline='') as fh:
                w = csv.writer(fh, delimiter='\t', lineterminator='\n')
                kol = ['doc_id', 'judge', 'adjudication_date', 'receipt_date'] + [
                    c for c in E.OUT_COLS_Z if c not in ('doc_id', 'judge', 'adjudication_date', 'receipt_date')]
                w.writerow(kol)
                n = 0
                for judge, dni in hrupy:
                    for d in dni:
                        n += 1
                        w.writerow([str(n), judge, '2025-01-01', f'2025-{1 + d // 28:02d}-{1 + d % 28:02d}']
                                   + [''] * (len(kol) - 4))
            E.write_pidsumok(a.out, 'meta', [(2025, 'індекс edrsr-indeks (тест)')], vylucheno_status0=7)
        a = types.SimpleNamespace(court='2606', court_name=None, judge='Вигадько С.В.', porih=30, top=5, min_dok=min_dok,
                                  kind=None, form=None, out=os.path.join(self.tmp.name, 'z'))
        with mock.patch.object(E, 'cmd_meta', meta), mock.patch.object(E, 'log'):
            tsv = E.cmd_zatrymka(a)
        with open(tsv + '.pidsumok.json', encoding='utf-8') as fh:
            return json.load(fh), tsv

    def test_19_i_20_dokumentiv(self):
        p, _ = self.zapusk([('Вигадько С. В.', [10] * 19), ('Бондар А. А.', [5] * 20), ('Гнатюк Б. Б.', [3] * 25)])
        self.assertIsNone(p['misce'])                                       # 19 < 20 — і для шуканого судді
        self.assertIn('менше 20', p['bez_mistsia'])
        self.assertEqual(p['suddiv'], 2)                                    # місце — лише групам із ≥ 20
        p, _ = self.zapusk([('Вигадько С. В.', [10] * 20), ('Бондар А. А.', [5] * 19), ('Гнатюк Б. Б.', [3] * 25)])
        self.assertEqual((p['misce'], p['suddiv']), (1, 2))

    def test_odnakova_mediana_riznyi_p90(self):
        p, tsv = self.zapusk([('Вигадько С. В.', [10] * 15 + [12] * 5), ('Бондар А. А.', [10] * 15 + [90] * 5),
                              ('Гнатюк Б. Б.', [3] * 25)])
        self.assertEqual(p['suddia']['mediana'], 10.0)
        self.assertEqual((p['misce'], p['misce_rivnykh']), (1, 2))          # однакова медіана — однакове місце
        import openpyxl
        ws = openpyxl.load_workbook(tsv.replace('.tsv', '.xlsx'))['Судді суду']
        mistsia = [r[0] for r in ws.iter_rows(min_row=2, values_only=True)]
        self.assertEqual(mistsia, [1, 1, 3])
        self.assertIn('однакове місце', ws.cell(1, 1).value)

    def test_dzherela_i_nazva(self):
        p, tsv = self.zapusk([('Вигадько С. В.', [10] * 20), ('Гнатюк Б. Б.', [3] * 25)])
        self.assertEqual(p['dzherela'], {'2025': 'індекс edrsr-indeks (тест)'})
        self.assertIn('надходження', p['pokaznyk'])
        self.assertEqual(p['vylucheno_status0'], 7)
        self.assertTrue(any('без загального доступу' in u for u in p['poperedzhennia']))
        self.assertTrue(any('а не встановлена затримка надсилання' in u for u in p['poperedzhennia']))
        import openpyxl
        wb = openpyxl.load_workbook(tsv.replace('.tsv', '.xlsx'))
        self.assertIn('Джерела', wb.sheetnames)
        self.assertIn('За видом і формою', wb.sheetnames)
        self.assertEqual(wb['Топ документів'].cell(1, 1).value, 'Днів від ухвалення до надходження')
        with open(tsv, encoding='utf-8') as f:
            self.assertTrue(f.readline().startswith('dniv_vid_ukhvalennia_do_nadkhodzhennia'))


class Pokazhchyk222(unittest.TestCase):
    """Запис 222: покажчик ЄРДР розрізняє номер провадження акта, згадку й тип публікації (шлях «без перебудови»)."""

    INSHYI = '12021000000001477'

    def tekst_zghadka(self):
        motyvy = ('ВСТАНОВИВ:\nСуддя брала участь у кримінальному провадженні № ' + self.INSHYI + ', з якого виділено '
                  'кримінальне провадження № ' + N + '. ' + 'Суд, відповідно до КПК, дійшов висновку. ' * 20
                  + '\nКеруючись ст. 81 КПК України, суд,\n')
        return tekst('2024-09-04', True, 'vidvid', 'заяву про відвід судді', motyvy=motyvy)

    def test_oznaky(self):
        X = TE.X
        t = self.tekst_zghadka() + 'Кошти повернути на рахунок № 12024000000000555.\n'
        nomery, opysky = X.rozbir(t, '2024-09-04')
        nomery, opysky, dod = X.oznaky(t, '2024-09-04', nomery, opysky)
        self.assertEqual(dod['zviazky'], {N: 'provadzhennia_akta', self.INSHYI: 'zghadka'})
        self.assertNotIn('12024000000000555', nomery)                        # сторонній контекст — не пара
        self.assertIn('12024000000000555', opysky)
        self.assertEqual((dod['publikatsiia'], dod['prydatnist_motyvy']), ('povna', 'tak'))
        skor = tekst('2024-09-04', False, 'vidvid', 'заяву про відвід судді')
        n2, o2, d2 = X.oznaky(skor, '2024-09-04', *X.rozbir(skor, '2024-09-04'))
        self.assertEqual((d2['publikatsiia'], d2['prydatnist_motyvy']), ('skorochena', 'ni'))

    def test_pokazhchyk_novi_i_stari_ryadky(self):
        import duckdb, subprocess
        X = TE.X
        ix = TE.IndeksTests('test_imovirni')
        ix.setUp()
        try:
            t1 = self.tekst_zghadka()
            n1, o1 = X.rozbir(t1, '2024-09-04')
            n1, o1, d1 = X.oznaky(t1, '2024-09-04', n1, o1)
            rows = [TE.doc(1, '757/1/24-к', '2024-09-04'), TE.doc(2, '757/2/25-к', '2025-03-01')]
            # документ 1 — новий збирач (з ознаками), документ 2 — рядок старої збірки (без ознак)
            ch = ix.zapys(rows, {'1': (1, n1, o1, 'sha1', d1), '2': (1, {N: 'shapka'}, [], 'sha2')})
            self.assertEqual(ch['kilkist']['2024']['z_oznakamy'], 1)
            self.assertEqual(ch['kilkist']['2025']['bez_oznak'], 1)
            # рік 2025 — файл старої схеми, без нових колонок (як у релізі до 1.6.0)
            con = duckdb.connect()
            for nazva, kol in (('pary', 'zviazok'), ('dok', 'publikatsiia, prydatnist_motyvy')):
                p = os.path.join(ix.ix, f'{nazva}_2025.parquet')
                con.execute(f"COPY (SELECT * EXCLUDE ({kol}) FROM read_parquet('{p}')) TO '{p}.t' (FORMAT parquet)")
                os.replace(p + '.t', p)
            X.opys(ix.ix, '4910,2606', {}, 'test')
            vyd = os.path.join(ix.d, 'vyd')
            X.cmd_publikuj(types.SimpleNamespace(dir=ix.ix, repo='test/test', zalyshyty=2, lokalno=vyd, lantsiuh=''))
            env = {**os.environ, 'EDRSR_ERDR': vyd, 'HOME': ix.d, 'USERPROFILE': ix.d, 'EDRSR_CACHE': os.path.join(ix.d, 'kesh')}
            r = subprocess.run([sys.executable, '-I', TE.SCRIPT, 'erdr', '--nomer', N + ',' + self.INSHYI, '--out', 'q.tsv'],
                               cwd=ix.d, env=env, capture_output=True, encoding='utf-8', errors='replace', timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(ix.d, 'q.tsv'), encoding='utf-8') as f:
                q = {(x['erdr'], x['doc_id']): x for x in csv.DictReader(f, delimiter='\t')}
            self.assertTrue(q[(N, '1')]['zviazok'].startswith('номер провадження акта'))
            self.assertTrue(q[(self.INSHYI, '1')]['zviazok'].startswith('згадка'))
            self.assertTrue(q[(N, '2')]['zviazok'].startswith('невідомо'))
            self.assertEqual(q[(N, '1')]['publikatsiia'], 'повна')
            self.assertEqual(q[(N, '2')]['publikatsiia'], '')
            self.assertIn('зібрано до збирача 1.6.0', r.stderr)
            with open(os.path.join(ix.d, 'q.tsv.pidsumok.json'), encoding='utf-8') as f:
                self.assertEqual(json.load(f)['zviazok_nevidomyi'], 1)
        finally:
            ix.tearDown()


if __name__ == '__main__':
    unittest.main()

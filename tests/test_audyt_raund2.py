"""Регресійні тести за незалежним аудитом ЄДРСР (раунд 1, 20.12.2026), друга черга: № 7 (ідентифікація судді за ПІБ).

Автор: В'ячеслав Плескач. Запуск: python3 -m unittest discover -s tests -v (потрібні duckdb, openpyxl).
Сценарій аудитора: «Вигадько С.В.» збігався з «Вигадько СА» (ініціали без крапок читалися як слово) і з «Вигадько С.», а в zatrymka
групи суддів утворювалися за першим записом. На edrsr.py 4.3.0 тести не проходять, на 4.4.0 — проходять.
Решта № 1–3, 8, 21 — у sdi-tools, tests/test_audyt_edrsr_raund2.py (скрипти там).
"""
import csv, json, os, sys, tempfile, types, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import test_edrsr as T                      # noqa: E402

E = T.E


class Pib07(unittest.TestCase):
    def test_inicialy_bez_krapok_ne_slovo(self):
        self.assertFalse(E.judge_match('Вигадько С.В.', 'Вигадько СА'))
        self.assertFalse(E.judge_match('Вигадько С. В.', 'Вигадько С.А.'))

    def test_rivni(self):
        self.assertEqual(E.judge_riven('Вигадько С.В.', 'Вигадько С. В.'), 'tochnyi')
        self.assertEqual(E.judge_riven('Вигадько С. В.', 'Вигадько Сергій Володимирович'), 'skorochenyi')
        self.assertEqual(E.judge_riven('Вигадько С.В.', 'Вигадько С.'), 'nepovnyi')        # кандидат, не підтвердження
        self.assertEqual(E.judge_riven('Вигадько', 'Вигадько С. В.'), 'nepovnyi')
        self.assertIsNone(E.judge_riven('Вигадько Сергій Володимирович', 'Вигадько Світлана Валеріївна'))

    def test_hrupy_za_vsima_chlenamy(self):
        # «Вигадько С.» неповно збігається і з «Вигадько С. В.», і з «Вигадько С. А.» — до жодної групи не приєднується
        hr = E.hrupuvaty_pib(['Вигадько С. В.', 'Вигадько С.', 'Вигадько С. А.', 'Вигадько Сергій Володимирович'])
        self.assertEqual([g['zapysy'] for g in hr], [['Вигадько С. В.', 'Вигадько Сергій Володимирович'], ['Вигадько С.'], ['Вигадько С. А.']])
        self.assertTrue(hr[1]['neodnoznachno'])


class Zatrymka07(unittest.TestCase):
    """zatrymka: у показники судді — лише точні й скорочені збіги; за неповного збігу місце не обчислюється."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def zapusk(self, zapysy):
        def meta(a):
            with open(a.out, 'w', encoding='utf-8', newline='') as fh:
                w = csv.writer(fh, delimiter='\t', lineterminator='\n')
                kol = ['doc_id', 'judge', 'adjudication_date', 'receipt_date'] + [c for c in E.OUT_COLS_Z if c not in
                                                                                   ('doc_id', 'judge', 'adjudication_date', 'receipt_date')]
                w.writerow(kol)
                n = 0
                for judge, dni, kilkist in zapysy:
                    for i in range(kilkist):
                        n += 1
                        w.writerow([str(n), judge, '2025-03-01', f'2025-03-{1 + dni:02d}'] + [''] * (len(kol) - 4))
        a = types.SimpleNamespace(court='2606', court_name=None, judge='Вигадько С.В.', porih=5, top=5, min_dok=1,
                                  out=os.path.join(self.tmp.name, 'z'))
        with mock.patch.object(E, 'cmd_meta', meta), mock.patch.object(E, 'log'), mock.patch.object(E, 'uvaga'):
            tsv = E.cmd_zatrymka(a)
        with open(tsv + '.pidsumok.json', encoding='utf-8') as fh:
            return json.load(fh)

    def test_scenarii_audytora(self):
        p = self.zapusk([('Вигадько С. В.', 1, 3), ('Вигадько СА', 20, 3), ('Вигадько С.', 25, 2), ('Гречана А. М.', 5, 3)])
        self.assertEqual(p['zapysy_pib'], ['Вигадько С. В.'])
        self.assertEqual(p['suddia']['dokumentiv'], 3)
        self.assertEqual(p['nepovni_zapysy_pib'], ['Вигадько С.'])
        self.assertIsNone(p['misce'])
        self.assertEqual(p['identyfikatsiia'], 'неоднозначна')

    def test_odnoznachno(self):
        p = self.zapusk([('Вигадько С. В.', 1, 3), ('Вигадько Сергій Володимирович', 2, 2), ('Вигадько СА', 20, 3), ('Гречана А. М.', 5, 3)])
        self.assertEqual(p['zapysy_pib'], ['Вигадько С. В.', 'Вигадько Сергій Володимирович'])
        self.assertEqual(p['identyfikatsiia'], 'однозначна')
        self.assertEqual((p['misce'], p['suddiv']), (3, 3))          # Вигадько СА 20, Гречана 5, Вигадько С.В. 1–2


if __name__ == '__main__':
    unittest.main()

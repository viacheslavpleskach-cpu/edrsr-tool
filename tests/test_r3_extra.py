"""Офлайн-перевірки R3. Запуск через unittest discover -s tests."""
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import test_edrsr as T
import test_erdr_indeks as R

E = T.E


class Review(unittest.TestCase):
    def setUp(self):
        self.addCleanup(setattr, E, 'UVAGA', E.UVAGA[:])
        self.addCleanup(setattr, E, 'MEZHI', E.MEZHI.copy())

    def test_35_no_end(self):
        for tail in ('', '\nУХВАЛИВ:'):
            t = 'УХВАЛА\nВСТАНОВИВ:\n' + 'Заявник посилається на обставини справи. ' * 24 + tail
            self.assertEqual(E.vyd_publikatsii(t)['publikatsiia'], 'ne_vstanovleno')

    def test_35_quote_at_end(self):
        t = 'УХВАЛА\nВСТАНОВИВ:\n' + 'Суд оцінив докази. ' * 45
        t += 'Суд цитує ухвалу іншого суду (вступна та резолютивна частини).\nУХВАЛИВ:\nЗаяву повернути.'
        self.assertEqual(E.vyd_publikatsii(t)['publikatsiia'], 'povna')

    def test_37_year_boundary(self):
        for date in (dt.datetime(2026,12,20), dt.date(2026,12,20)):
            self.assertEqual({getattr(R.X,'tyzhden_zvirky',lambda d: d.isocalendar()[1])(date+dt.timedelta(weeks=i)) % 13 for i in range(13)}, set(range(13)))

    def test_38_foreign_and_ambiguous(self):
        bad = ['https://example.org/Review/123', 'https://example.org/?reg_numb=987',
               'https://reyestr.court.gov.ua/Review/123abc', '?reg_numb=22&reg_numb=11']
        self.assertEqual(E.rozibraty_ids(', '.join(bad)), ([], bad, [], 4))

    def test_38_realni_varianty_adres(self):
        # доопрацювання № 38 (план рецензії R3): варіанти, у яких користувачі копіюють адреси сайту реєстру
        dobri = ['http://reyestr.court.gov.ua/Review/140000002', 'https://reyestr.court.gov.ua/Review/140000002/',
                 'https://www.reyestr.court.gov.ua/Review/140000002', 'https://REYESTR.court.gov.ua/Review/140000002',
                 'https://reyestr.court.gov.ua:443/Review/140000002', 'https://reyestr.court.gov.ua/Review/140000002#p2',
                 'https://www.reyestr.court.gov.ua/?reg_numb=100000001']
        ids, nevyz, _, n = E.rozibraty_ids(', '.join(dobri))
        self.assertEqual((ids, nevyz, n), (['140000002', '100000001'], [], 7))
        pohani = ['https://reyestr.court.gov.ua:8443/Review/1', 'https://user@reyestr.court.gov.ua/Review/1',
                  'https://www.reyestr.court.gov.ua.evil.example/Review/1', 'https://xreyestr.court.gov.ua/Review/1',
                  'https://reyestr.court.gov.ua/review/1']      # рецензія R4: шлях іншим регістром — не розпізнано
        self.assertEqual(E.rozibraty_ids(', '.join(pohani)), ([], pohani, [], 5))

    def test_39_no_pdf(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'a.tsv'
            f.write_text('doc_id\n1\n', encoding='utf-8')
            j = Path(str(f)+'.pidsumok.json')
            j.write_text('{"pdf":{"storinok":99}}', encoding='utf-8')
            with patch('shutil.which',return_value=None):
                E.cmd_report(SimpleNamespace(inp=str(f),dir=d,xlsx=None,pdf=str(f)+'.pdf',force=False))
            result = json.loads(j.read_text(encoding='utf-8'))
            self.assertEqual(result['pdf']['storinok'],0)
            self.assertTrue(result['poperedzhennia'])

    def test_41_missing_timestamp(self):
        with tempfile.TemporaryDirectory() as d, patch.object(E,'CACHE',d), patch.object(E,'SOURCE','auto'), \
             patch.object(E,'PORTAL_DOWN',False), patch.object(E,'cached_stamp',return_value=None), \
             patch.object(E,'dsa_resource',return_value=('DSA','D','day',1,E.utc_ts('2026-12-19T00:00:00Z'))), \
             patch.object(E,'portal_pkg',return_value={'metadata_modified':'2026-12-19T12:00:01Z',
                 'resources':[dict(name='a.zip',id='id',url='PORTAL')]}), patch.object(E,'download') as g, \
             patch.object(E,'build_year'),patch.object(E,'zapysaty_perevirku'):
            E._year_dir(2026)
            self.assertEqual(g.call_args.args[0],'PORTAL')


class Index(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        T.IndeksTests.setUpClass.__func__(cls)
        cls.addClassCleanup(T.IndeksTests.tearDownClass.__func__, cls)

    def cli(self,*args):
        return subprocess.run([sys.executable,'-I',T.SCRIPT,*args,'--dzherelo','indeks','--out','r3.tsv'],
                              cwd=self.work,env=self.renv,capture_output=True,text=True,timeout=90)

    def test_36_missing_file(self):
        path = Path(self.tmp)/'pub'/'meta.json'
        raw = path.read_bytes()
        self.addCleanup(path.write_bytes,raw)
        j = json.loads(raw)
        name = 'novi_'+self.sjogodni+'.parquet'
        del j['chastyny']['potochna']['files'][name]
        path.write_text(json.dumps(j),encoding='utf-8')
        r = self.cli('nove','--dniv','1','--court','2606')
        self.assertNotEqual(r.returncode,0)
        self.assertIn(name,r.stderr)

    def test_36_gap(self):
        r = self.cli('nove','--dniv','2','--court','2606')
        self.assertEqual(r.returncode,0,r.stderr)
        j = json.loads((Path(self.work)/'r3.tsv.pidsumok.json').read_text(encoding='utf-8'))
        self.assertIsNone(j['mezhi_perevirky']['dni']['pidtverdzheno'])
        self.assertEqual(j['nastupnyi_vid'],j['oprylyudneno_z'])
        self.assertEqual(j['dokumentiv'],1)

    def test_45_suddia_zapysy_nove(self):
        # № 45: nove з --judge — записи судді зі ступенем збігу в підсумку (як у meta), а не лише в журналі
        r = subprocess.run([sys.executable,'-I',T.SCRIPT,'nove','--dniv','2','--court','2606','--judge','Вигадько С. В.',
                            '--dzherelo','indeks','--out','r45.tsv'],
                           cwd=self.work,env=self.renv,capture_output=True,text=True,timeout=90)
        self.assertEqual(r.returncode,0,r.stderr)
        j = json.loads((Path(self.work)/'r45.tsv.pidsumok.json').read_text(encoding='utf-8'))
        self.assertEqual([z['zapys'] for z in j['suddia_zapysy']],['Вигадько С. В.'])
        self.assertTrue(j['suddia_zapysy'][0]['zbig'])
        r = subprocess.run([sys.executable,'-I',T.SCRIPT,'nove','--dniv','2','--court','2606','--judge','Вигадько',
                            '--dzherelo','indeks','--out','r45b.tsv'],
                           cwd=self.work,env=self.renv,capture_output=True,text=True,timeout=90)
        j = json.loads((Path(self.work)/'r45b.tsv.pidsumok.json').read_text(encoding='utf-8'))
        self.assertTrue(any('неповний збіг' in u for u in j['poperedzhennia']), j['poperedzhennia'])
        self.assertEqual(j['suddia_zapysy'],[{'zapys':'Вигадько С. В.','zbig':'неповний'}])   # рецензія R4: рівень збігу

    def test_40_flags(self):
        r = self.cli('doc','--id','149999999','--svizhe')
        self.assertNotEqual(r.returncode,0)
        self.assertIn('--svizhe',r.stderr)


class Mixed(unittest.TestCase):
    def test_42_mixed(self):
        import test_audyt_raund3 as old
        x = old.Erdr18()
        x.setUp()
        self.addCleanup(x.tearDown)
        x.meta(kilkist={'2023':dict(ne_zavantazheno=9,vylucheno=4),
                        '2024':dict(ne_zavantazheno=2,vylucheno=1,nemaie_failu=5,bez_adresy=8,
                                    neprydatnyi_tekst=4,bez_nomera=22)})
        u,m = x.zapyt()
        self.assertIsNone(m['nemaie_failu_404'])
        self.assertIsNone(m['vylucheno'])
        self.assertEqual(m['chastkovi_pokaznyky']['bez_nomera'],dict(vidomo=22,nevidomi_roky=['2023']))
        self.assertIn('2023',u)

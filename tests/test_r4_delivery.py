"""Рецензія R4 аудитора (21.12.2026), № 53–55 — тести з комплекту EDRSR_R4_ready.zip.
Тести аудитора test_judge_summary і test_url_variants не перенесено: № 45 уже перевіряє test_r3_extra.test_45_suddia_zapysy_nove
(доповнено рівнем «неповний»), а № 38 — test_r3_extra.test_38_realni_varianty_adres (у main з 4.7.1 адреси з www. і :443
розпізнаються; у тесті аудитора їх очікували нерозпізнаними — стан пакета R4 до 4.7.1)."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import test_edrsr as T
import test_r3_extra as R


class Report(unittest.TestCase):
    def test_tail(self):
        body = 'УХВАЛА\nВСТАНОВИВ:\n' + 'Заявник посилається на обставини справи. ' * 24 + '\nУХВАЛИВ:\n'
        for txt in ['К', '1', '_']:
            self.assertEqual(T.E.vyd_publikatsii(body + txt)['publikatsiia'], 'ne_vstanovleno')
        self.assertEqual(T.E.vyd_publikatsii(body + 'Заяву повернути.')['publikatsiia'], 'povna')

    def test_only_xlsx(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'r.tsv'
            f.write_text('doc_id\n1\n')
            j = Path(str(f)+'.pidsumok.json')
            j.write_text('{"pdf":{"storinok":99}}')
            with patch.object(T.E,'xlsx_report', side_effect=lambda rows,path,*args:Path(path).write_bytes(b'xlsx')):
                T.E.cmd_report(SimpleNamespace(inp=str(f),dir=d,xlsx=str(f)+'.xlsx',pdf=None,force=False))
            self.assertEqual(json.loads(j.read_text(encoding='utf-8'))['pdf'], {'stan':'не запитано'})


class Calendar(unittest.TestCase):
    def test_double_omission(self):
        a = R.Index()
        R.Index.setUpClass()
        self.addCleanup(R.Index.doClassCleanups)
        path = Path(a.tmp)/'pub'/'meta.json'
        j = json.loads(path.read_text(encoding='utf-8'))
        ch = j['chastyny']['potochna']
        ch['novi_dni'].remove(a.sjogodni)
        del ch['files']['novi_'+a.sjogodni+'.parquet']
        path.write_text(json.dumps(j),encoding='utf-8')
        r = a.cli('nove','--dniv','1','--court','2606')
        self.assertNotEqual(r.returncode,0)
        self.assertIn('dni_dzherela',r.stderr)

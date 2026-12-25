"""Незалежний аудит ЄДРСР, рецензія раунду 3, № 36 (доопрацювання Claude): день без документів у межах
novi_vid…novi_do — нульовий день джерела (не рве покриття), крім будня поточної частини. Автор: В'ячеслав Плескач."""
import datetime as dt
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_edrsr as T  # noqa: E402


class Nulovi36(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        T.IndeksTests.setUpClass.__func__(cls)
        cls.addClassCleanup(T.IndeksTests.tearDownClass.__func__, cls)

    def zapusk(self, dniv):
        path = Path(self.tmp) / 'pub' / 'meta.json'
        raw = path.read_bytes()
        self.addCleanup(path.write_bytes, raw)
        j = json.loads(raw)
        sj = dt.date.fromisoformat(self.sjogodni)
        vid = (sj - dt.timedelta(days=dniv - 1)).isoformat()
        for nazva in ('potochna', 'arkhiv'):
            ch = j['chastyny'].get(nazva)
            if ch:
                ch['novi_vid'], ch['novi_do'] = min(vid, ch.get('novi_vid') or vid), self.sjogodni
        path.write_text(json.dumps(j), encoding='utf-8')
        r = subprocess.run([sys.executable, '-I', T.SCRIPT, 'nove', '--dniv', str(dniv), '--court', '2606',
                            '--dzherelo', 'indeks', '--out', 'n36.tsv'], cwd=self.work, env=self.renv,
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads((Path(self.work) / 'n36.tsv.pidsumok.json').read_text(encoding='utf-8')), sj, vid

    def test_vykhidni_i_budni(self):
        j, sj, vid = self.zapusk(7)
        m = j['mezhi_perevirky']
        nul = m.get('nulovi_dni') or {}
        gaps = m.get('dni_bez_dokazu') or {}
        dni = [(sj - dt.timedelta(days=i)) for i in range(7)]
        budni = {d.isoformat() for d in dni if d.weekday() < 5 and d != sj}
        vykhidni = {d.isoformat() for d in dni if d.weekday() >= 5 and d != sj}
        # архівна частина: жоден день у межах не рве покриття
        self.assertNotIn('arkhiv', gaps)
        # поточна: будні без документів — розрив; вихідні — нульові дні
        self.assertEqual(set(gaps.get('potochna', [])), budni)
        self.assertEqual(set(nul.get('potochna', [])), vykhidni)
        # підтверджено — лише вихідні на початку вікна (запуск у п'ятницю чи суботу), до першого буднього дня без документів
        pered = sorted(d for d in vykhidni if d < min(budni))
        self.assertEqual(m['dni']['pidtverdzheno'], [vid, pered[-1]] if pered else None)


if __name__ == '__main__':
    unittest.main()

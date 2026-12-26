"""Тести збирача без мережі: очищення коду, запобіжники, публікація в локальний репозиторій.

Автор: В'ячеслав Плескач. 24.12.2026. Запуск: python3 -I -m unittest discover -s tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

KORIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KORIN, 'zbyrach'))
import kod             # noqa: E402
import opublikuvaty as O  # noqa: E402
import pravyla as P    # noqa: E402
import zibraty as Z    # noqa: E402

EDRSR = '''#!/usr/bin/env python3
"""ЄДРСР: вибірка.

Автор: В'ячеслав Плескач. Версія 1.0 (аудит № 5).

Команди:
  meta  {приклад}
"""
import os
AUTHOR = "В'ячеслав Плескач"
UA = 'x (+https://github.com/viacheslavpleskach-cpu/edrsr-tool)'   # чесний User-Agent
A = 'https://raw.githubusercontent.com/viacheslavpleskach-cpu/edrsr-indeks/main/meta.json'
S = "не # коментар"


def f(x):
    """Опис із аудиту № 3."""
    return {'a': x}  # аудит № 7


def g(): """лише опис"""


if __name__ == '__main__':
    print(f(1), S, AUTHOR == '')
'''
HUDOC = '''"""hudoc.py — практика ЄСПЛ для проєкту СДІ.

Автор: В'ячеслав Плескач.
0.7.0 (20.12.2026) — етап аудиту.
"""
import os
RELIZ = "https://github.com/viacheslavpleskach-cpu/espl-hudoc/releases/latest/download"
if __name__ == "__main__":
    print(RELIZ)
'''


def pysaty(k, sh, t):
    p = os.path.join(k, sh)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(t)


def dzherela(k, skill='Текст.\n', csv='id,teza\n1,ВРП у рішенні ЄСПЛ\n', edrsr=EDRSR):
    e = 'edrsr/plugins/edrsr-court-decisions/skills/edrsr-court-decisions/'
    for sh, t in ((e + 'SKILL.md', skill), (e + 'reference/dzherela.md', 'Дані.\n'), (e + 'reference/kody.md', 'Коди.\n'), (e + 'scripts/edrsr.py', edrsr),
                  ('sdi/skills/praktyka-espl/SKILL.md', 'ЄСПЛ.\n'), ('sdi/skills/praktyka-espl/scripts/hudoc.py', HUDOC), ('espl/pozytsii/pozytsii.csv', csv)):
        pysaty(k, sh, t)
    return [os.path.join(k, x) for x in ('edrsr', 'sdi', 'espl')]


class Kod(unittest.TestCase):
    def test_komentari_y_opysy(self):
        c = kod.bez_komentariv(EDRSR)
        self.assertTrue(kod.toi_samyi_kod(EDRSR, c))
        self.assertNotIn('№ 7', c)
        self.assertNotIn('№ 3', c)
        self.assertIn('"не # коментар"', c)
        self.assertTrue(c.startswith('#!/usr/bin/env python3\n'))
        self.assertIn('pass', c)

    def test_zmina_lohiky_vydna(self):
        self.assertFalse(kod.toi_samyi_kod('a = 1\n', 'a = 2\n'))

    def test_opys_modulia(self):
        d = kod.skorotyty_opys_edrsr(kod.opys(EDRSR))
        self.assertNotIn('Версія', d)
        self.assertIn('Команди:', d)


class Zapobizhnyky(unittest.TestCase):
    def test_zaboroneno(self):
        for t in ('https://github.com/viacheslavpleskach-cpu/x', 'viacheslavpleskach-cpu/edrsr-indeks-2', 'https://github.com/viacheslavpleskach-cpu/edrsr-tool', 'проєкт «СДІ»', 'аудит № 5', 'скіл vysnovok-poperednia', 'з Google Диска', 'на NAS', 'для ВРП',
                  'protokoly_poshuk.py', 'справа 757/123/24-к', 'ЄРДР 12024000000001234', 'a@b.com', 'prescient-dream', 'ghp_' + 'a' * 36, 'див. частину 2'):
            self.assertTrue(P.porushennia(t), t)

    def test_dozvoleno(self):
        for t in ('757/99999/24-к', '12024000000099999', 'заява № 21722/11', '990SCGC/…', 'частина 2019 року', 'https://raw.githubusercontent.com/viacheslavpleskach-cpu/edrsr-indeks/main/meta.json',
                  'https://github.com/viacheslavpleskach-cpu/sudova-praktyka', 'диски', '000/12345/24-к', '10/2456'):
            self.assertEqual(P.porushennia(t), [], t)

    def test_zbirka(self):
        with tempfile.TemporaryDirectory() as k:
            pop = []
            Z.zibraty(*dzherela(k), os.path.join(k, 'v'), '1.0.0', pop)
            self.assertEqual(Z.pereviryty(os.path.join(k, 'v')), [])       # у картках ЄСПЛ «ВРП» дозволено
            self.assertTrue(pop)                                           # правила, яким нічого замінювати, — попередження
            s = os.path.join(k, 'v/plugins/sudova-praktyka/skills/edrsr-court-decisions/scripts/edrsr.py')
            t = Z.chytaty(s)
            self.assertIn('raw.githubusercontent.com/viacheslavpleskach-cpu/edrsr-indeks/main/meta.json', t)
            self.assertIn('{приклад}', t)
            r = subprocess.run([sys.executable, '-I', s], capture_output=True, text=True, env=dict(os.environ, PLAHIN_VERSIIA_URL='file:///nema', PLAHIN_CACHE=k))
            self.assertEqual((r.returncode, r.stdout.strip()), (0, "{'a': 1} не # коментар True"), r.stderr)

    def test_rozdil_pro_lokalnu_zvirku(self):
        """26.12.2026 (зовнішній аудит, № 6): розділ скіла про posylannia_espl.py, якого в плагіні немає, зупиняв збірку."""
        t = ('---\nname: praktyka-espl\n---\n\n## Цитування\n\nФормула.\n\n## Перевірка посилань у готовому документі\n\nКоли документ готовий — '
             '`posylannia_espl.py` (реєстр пропозицій, № 434):\n\n```bash\npython3 -I "../../posylannia_espl.py" --dokument vysnovok.docx\n```\n\n'
             'Звіряє дату.\n\n## Стан виконання\n\nКартка справи.\n')
        with tempfile.TemporaryDirectory() as k:
            dz = dzherela(k)
            pysaty(k, 'sdi/skills/praktyka-espl/SKILL.md', t)
            pop = []
            Z.zibraty(*dz, os.path.join(k, 'v'), '1.0.0', pop)
            self.assertEqual(Z.pereviryty(os.path.join(k, 'v')), [])
            v = Z.chytaty(k, 'v/plugins/sudova-praktyka/skills/praktyka-espl/SKILL.md')
            self.assertNotIn('posylannia_espl', v)
            self.assertNotIn('Перевірка посилань', v)
            self.assertIn('## Цитування\n\nФормула.\n\n## Стан виконання\n\nКартка справи.\n', v)
            self.assertFalse([p for p in pop if 'локальна звірка' in p], pop)

    def test_zhadka_zupyniaie(self):
        for z in (dict(skill='Методика проєкту «СДІ».\n'), dict(skill='Справа 757/123/24-к.\n'), dict(csv='id\nviacheslavpleskach\n'),
                  dict(edrsr=EDRSR.replace('"не # коментар"', '"з protokoly_poshuk.py"'))):
            with tempfile.TemporaryDirectory() as k:
                Z.zibraty(*dzherela(k, **z), os.path.join(k, 'v'), '1.0.0', [])
                self.assertTrue(Z.pereviryty(os.path.join(k, 'v')), z)

    def test_nova_versiia(self):
        with tempfile.TemporaryDirectory() as k:
            Z.zibraty(*dzherela(k), os.path.join(k, 'v'), '1.0.9', [])
            s = os.path.join(k, 'v/plugins/sudova-praktyka/skills/praktyka-espl/scripts/hudoc.py')
            for v, ochik in (('1.0.10', True), ('1.0.9', False), ('1.0.8', False)):
                pysaty(k, v + '.json', json.dumps({'version': v}))
                r = subprocess.run([sys.executable, '-I', s], capture_output=True, text=True,
                                   env=dict(os.environ, PLAHIN_VERSIIA_URL=f'file://{k}/{v}.json', PLAHIN_CACHE=os.path.join(k, 'c' + v)))
                self.assertEqual(('Є нова версія плагіна: ' + v in r.stderr, r.returncode), (ochik, 0), (v, r.stderr))


class Publikatsiia(unittest.TestCase):
    def pusk(self, k, dz, *dod):
        r = subprocess.run([sys.executable, '-I', os.path.join(KORIN, 'zbyrach/opublikuvaty.py'), '--edrsr', dz[0], '--sdi', dz[1], '--espl', dz[2],
                            '--klon', os.path.join(k, 'klon'), *dod], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def git(self, *a):
        return subprocess.run(['git', *a], capture_output=True, text=True, check=True).stdout.strip()

    def test_versii(self):
        with tempfile.TemporaryDirectory() as k:
            r, kl = os.path.join(k, 'r.git'), os.path.join(k, 'klon')
            self.git('init', '-q', '--bare', '-b', 'main', r)
            self.git('clone', '-q', r, kl)
            pysaty(kl, 'README.md', 'початковий')
            pysaty(kl, 'zaive.txt', 'x')
            pysaty(kl, '.github/workflows/zbirka.yml', 'on: push')
            self.git('-C', kl, 'add', '-A')
            self.git('-C', kl, '-c', 'user.name=x', '-c', 'user.email=x@x', 'commit', '-qm', 'початок')
            self.git('-C', kl, 'push', '-q', 'origin', 'HEAD:main')
            dz = dzherela(k)
            self.assertIn('— → 1.0.0', self.pusk(k, dz)[1])
            f = self.git('-C', r, 'ls-tree', '-r', '--name-only', 'main').split('\n')
            self.assertIn('.github/workflows/zbirka.yml', f)               # процес збірка не чіпає
            self.assertNotIn('zaive.txt', f)
            self.assertIn('Змін немає, чинна версія 1.0.0', self.pusk(k, dz)[1])
            dzherela(k, skill='Новий текст.\n')
            self.assertIn('1.0.0 → 1.0.1; змінено файлів: 1', self.pusk(k, dz)[1])
            self.assertIn('лише номер версії', self.pusk(k, dz, '--lyshe-versiia')[1])
            dzherela(k, skill='Проєкт «СДІ».\n')
            kod_, v = self.pusk(k, dz)
            self.assertEqual((kod_, 'ЗУПИНЕНО' in v), (3, True))
            self.assertEqual(self.git('-C', r, 'log', '-3', '--format=%an|%cn|%s').split('\n'), [f"В'ячеслав Плескач|В'ячеслав Плескач|Версія 1.0.{i}" for i in (2, 1, 0)])

    def test_nastupna(self):
        self.assertEqual(O.nastupna('1.2.9'), '1.2.10')


if __name__ == '__main__':
    unittest.main()

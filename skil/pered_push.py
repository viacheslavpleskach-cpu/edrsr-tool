#!/usr/bin/env python3
"""Перевірка перед push у main, коли той самий репозиторій паралельно змінюють інші чати.

Автор: В'ячеслав Плескач. 19.12.2026. Однаковий файл у sdi-tools і edrsr-tool:
налаштування репозиторію (де плагін, як записано рядок версії) береться із сусіднього `versiia.py`.

Запуск (з будь-якої теки):
  python3 -I skil/pered_push.py pochatok     # одразу після clone, до змін: запам'ятати, від якого main почато роботу
  python3 -I skil/pered_push.py              # перед push (після commit); те саме, що `perevirka`
  python3 -I skil/pered_push.py --testy      # те саме + офлайн-тести tests/ (unittest; без загальних налаштувань git, 1.8)
  python3 -I skil/pered_push.py procesy      # лише перевірка процесів .github/workflows (крок 6), без git

Що робить `perevirka` (сам нічого не відправляє — push лишається окремою дією з підтвердженням власника):
  1. Робоча тека чиста (усе закомічено), гілка відстежує origin/main.
  2. fetch origin main. Якщо main зрушив — rebase своїх комітів на нього (без force).
     Конфлікти лише в рядках версії (plugin.json, рядок версії в SKILL.md) і в CHANGELOG.md розв'язуються самі:
     версія — з main, записи журналу — обидва (свій — згори). Будь-який інший конфлікт — rebase скасовується, код 2.
  3. Файли, змінені і своїми комітами, і в main після початку роботи (база — `pochatok`, без неї — merge-base):
     якщо після rebase у своїй версії файла немає змін із main (файл скопійовано поверх свіжого main) — код 2,
     з переліком чужих комітів. Так ловиться тихе перезаписування, якого git конфліктом не покаже.
  4. Версія: якщо плагін змінено, а main тим часом підняв версію — версія піднімається заново від main
     тим самим кроком (patch / minor / major), номер у своїх рядках CHANGELOG.md виправляється, останній коміт
     доповнюється (--amend, лише свій ненадісланий коміт). Потім `versiia.py --perevirka origin/main` і перевірка,
     що номер нової версії є в журналі рівно в одному записі.
  5. Автор кожного ненадісланого коміту — В'ячеслав Плескач.
  7. Версії окремих скриптів (1.7): у своїх змінених *.py з константою VERSION / VERSIIA / VERSIA / __version__ номер у
     заголовку («Версія X.Y.Z (дата)») і константа мають збігатися. Перевіряється лише те, що змінили свої коміти; скрипти
     без константи або без номерів у заголовку пропускаються. Розбіжність — код 1 з переліком.
  6. Процеси GitHub Actions (1.3): кожен .github/workflows/*.yml розбирається як YAML, команди кроків `run` з оболонкою
     bash/sh — `bash -n`, з оболонкою python — compile(); вирази ${{ … }} перед перевіркою замінюються заглушкою
     (GitHub підставляє їх до запуску оболонки). Нічого не виконується. Помилка — код 1 з переліком кроків.
  8. Пробна збірка публічного плагіна sudova-praktyka (1.10): якщо свої коміти змінюють по суті (не лише номер версії) те, з чого його
     складено, — запускається збирач edrsr-tool `vitryna/zbyrach/zibraty.py`. Сусідні репозиторії — з main на GitHub або з теки
     PERED_PUSH_SUSIDY (там клони edrsr-tool, sdi-tools, espl-hudoc: коли одна робота змінює кілька репозиторіїв). Заборонена згадка чи
     збій збирача — код 1; сусідні репозиторії не завантажилися — лише рядок «не виконано», push не зупиняється.
Коди: 0 — можна push; 1 — виправне (автор, версія, журнал); 2 — зупинитися й показати власнику.

1.1 (19.12.2026): після коду 0 запам'ятовується перевірений HEAD (.git/pered_push_ok). Якщо наступна перевірка в тому
самому клоні бачить цей коміт уже в origin/main (тобто його відправлено) і він лежить в історії HEAD, початком роботи
стає він: власний попередній push більше не вважається «змінами інших» (раніше — хибний код 2, коли другий коміт того
самого чату змінював ті самі рядки, напр. номер версії). Коміти інших, що з'явилися в main після нього, перевіряються,
як і раніше.

1.11 (01.01.2027; реєстр пропозицій, № 578): `--testy` називає пакети з tests/vymohy.txt, яких немає в середовищі, і команду
встановлення: після невдачі — як можливу причину, після успіху — що частину тестів могло бути пропущено. Сам нічого не встановлює; коди ті самі.
01.01.2027 у новому чаті без duckdb дев'ять тестів дали код 1, хоча зміни були справні.

1.10 (26.12.2026; реєстр пропозицій, № 475): крок 8. Новий розділ скіла «praktyka-espl» у sdi-tools зупинив би щоденну збірку публічного
плагіна (зовнішній аудит 26.12.2026, № 6), а до push цього не було видно.
1.9 (25.12.2026; реєстр пропозицій, № 427): крок версії (patch / minor / major) рахується від main, на якому свої коміти лежать
перед перенесенням, а не від main на початку роботи. Раніше, коли main зрушив двічі (перевірка, потім повторна перед push),
виправлення ставало новою можливістю: 1.108.1 від 1.108.0 → 1.109.1 → 1.111.0 замість 1.110.1.
1.8 (22.12.2026): `--testy` запускає тести без загальних і системних налаштувань git, як на сервері GitHub (імені автора там
немає). Раніше тест, що покладався на `git config --global`, тут проходив, а після push падав (плагін 1.98.0, запуск 51145063038).
1.7 (22.12.2026; реєстр пропозицій, № 262): крок 7 — константа версії скрипта проти заголовка. У protokoly_poshuk.py 2.3.1
константа лишалася «2.3.0», тож межі перевірки й записи кешу називали не ту версію.
1.6 (21.12.2026): коли версію піднято заново від main (крок 4), старий номер замінюється новим і в повідомленні
свого коміту, як у CHANGELOG.md (раніше журнал комітів розходився з плагіном: «Плагін 1.76.1» у коміті 1.77.1).
1.5 (20.12.2026): після коду 0 — час перевірки (Київ) і коміт origin/main, на якому її зроблено, і перелік файлів,
які після початку роботи змінювали і свої коміти, і інші чати (злилися чисто, але варто назвати в питанні про push).
Між перевіркою і push інший чат може змінити main (20.12.2026: 8fc4e0f з'явився через 13 хв після перевірки) —
тому перевірка запускається безпосередньо перед питанням, а в питанні названо коміт main, на якому її зроблено.

1.4 (20.12.2026): у кроці 3 номер версії скрипта прибирається й у константі VERSIA (hudoc.py; раніше — лише VERSION,
VERSIIA, __version__, і копія hudoc.py з новою версією давала хибний код 2: аудит практики, етап 5).

1.3 (20.12.2026): крок 6 — синтаксис команд у файлах процесів GitHub Actions (bash -n, compile для python, заглушки
замість ${{ … }}), як у .github/perevirka_procesiv.py репозиторію edrsr-indeks (процес «Перевірка процесів», d359aaa):
помилка в рядку `run` інакше виявляється лише під час запуску процесу після push. Окремо — `procesy`.

1.2 (20.12.2026): у кроці 3 номери версій окремих скриптів (*.py) не порівнюються з main — рядок `VERSION = '…'`
(також VERSIIA, __version__) і «Версія X.Y.Z (дата)» у тексті скрипта (раніше — хибний код 2, коли два чати по черзі
піднімали версію того самого скрипта поза плагіном: erdr_indeks.py 1.1.0 і 1.2.0, 20.12.2026). Якщо тристороннє
злиття не чисте (обидва вставили рядки в те саме місце), файл вважається збереженим, коли в ньому є кожен непорожній
рядок, доданий у main після початку роботи, і не повернувся жоден, що його main прибрав (лічба повторів). Тому,
розв'язуючи конфлікт, рядки з main лишайте без змін, а свій опис версії додавайте окремими рядками. Конфлікти rebase у скриптах, як і раніше,
не розв'язуються самі (власна версія скрипта має бути новішою за версію main — її ставлять вручну).
"""
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # не лишати __pycache__ у клоні
SKIL = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("versiia_repo", SKIL / "versiia.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
KORIN = V.KORIN
PLUGIN_REL = str(V.PLUGIN.relative_to(KORIN))
AVTOR = ("В'ячеслав Плескач", "viacheslavpleskach-cpu@users.noreply.github.com")
BAZA_FAIL = ".git/pered_push_baza"
OK_FAIL = ".git/pered_push_ok"   # 1.1: HEAD, що пройшов перевірку з кодом 0
ZAHLUSHKA = "@@VERSIIA@@"
RE_PLUGIN = re.compile(r'("version"\s*:\s*")[^"]*(")')
# 1.2: версія окремого скрипта — константа і «Версія X.Y.Z (дата)» у тексті
RE_SKRYPT_KONST = re.compile(r"(?m)^([ \t]*(?:VERSION|VERSIIA|VERSIA|__version__)[ \t]*=[ \t]*)(['\"])[^'\"\n]*\2")
RE_SKRYPT_TEKST = re.compile(r"Версія \d+(?:\.\d+){1,2}(?: \(\d{2}\.\d{2}\.\d{4}\))?")


RE_KONSTANTA = re.compile(r"(?m)^(VERSION|VERSIIA|VERSIA|__version__)[ \t]*=[ \t]*['\"](\d+(?:\.\d+)+)['\"]")   # 1.7
RE_ZAHOLOVOK_V = re.compile(r"Версія\s+(\d+(?:\.\d+)+)\s*\((?=\d{2}\.\d{2}\.\d{4})")


def versiia_skryptu_pomylka(stare, nove):
    """1.7 (№ 262): пояснення, якщо свої зміни розвели константу версії і заголовок скрипта, інакше ''. stare — текст у main
    (None — файл новий). Нові записи «Версія X.Y.Z (дата)» мають бути не новішими за константу; нова константа має бути
    названа в заголовку, якщо заголовок узагалі веде номери цього скрипта."""
    import ast

    def zaholovok(t):
        try:
            return ast.get_docstring(ast.parse(t), clean=False) or ""
        except SyntaxError:
            return ""

    def chysla(v):
        x = [int(n) for n in v.split(".")]
        while len(x) > 1 and x[-1] == 0:
            x.pop()
        return x
    m = RE_KONSTANTA.search(nove)
    if not m:
        return ""
    nazva, k = m.groups()
    zah, zah0 = zaholovok(nove), zaholovok(stare or "")
    novi = [v for v in RE_ZAHOLOVOK_V.findall(zah) if v not in RE_ZAHOLOVOK_V.findall(zah0)]
    if novi and chysla(max(novi, key=chysla)) > chysla(k):
        return f"у заголовку — версія {max(novi, key=chysla)}, а {nazva} = {k}"
    m0 = RE_KONSTANTA.search(stare or "")
    if m0 and m0[2] != k and m0[2] in zah0 and not re.search(r"(?<![\d.])" + re.escape(k) + r"(?![\d]|\.\d)", zah):
        return f"{nazva} = {k}, а в заголовку цієї версії немає"
    return ""


VYRAZ = re.compile(r"\$\{\{.*?\}\}", re.S)   # 1.3: вираз GitHub Actions — підставляється до запуску оболонки


class Zupynka(Exception):
    def __init__(self, kod, tekst):
        super().__init__(tekst)
        self.kod = kod


def git(*args, check=True, vkhid=None):
    r = subprocess.run(["git", "-C", str(KORIN), *args], capture_output=True, text=True, input=vkhid)
    if check and r.returncode != 0:
        raise Zupynka(2, f"git {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def pokaz(rev, shliakh):
    r = subprocess.run(["git", "-C", str(KORIN), "show", f"{rev}:{shliakh}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def versiia_u(rev):
    t = pokaz(rev, PLUGIN_REL)
    return json.loads(t)["version"] if t else None


def plahin_zmineno(faily):
    if hasattr(V, "TEKA"):
        return [f for f in faily if f.startswith(V.TEKA + "/")]
    return [f for f in faily if f and not f.startswith(getattr(V, "POZA_PLAHINOM", (".github/",)))]


def vyd_versii(f):
    """Як прибрати номер версії з файла, щоб порівнювати й зливати решту тексту."""
    if f == PLUGIN_REL:
        return lambda t: RE_PLUGIN.sub(lambda m: m.group(1) + ZAHLUSHKA + m.group(2), t)
    if f.endswith("SKILL.md"):
        return lambda t: V.RIADOK.sub(ZAHLUSHKA, t)
    return None


def vyd_versii_skryptu(f):
    """1.2: як прибрати номери версії окремого скрипта (лише для порівняння в кроці 3, не для розв'язання конфліктів)."""
    if f.endswith(".py"):
        return lambda t: RE_SKRYPT_TEKST.sub("Версія " + ZAHLUSHKA,
                                             RE_SKRYPT_KONST.sub(lambda m: m.group(1) + m.group(2) + ZAHLUSHKA + m.group(2), t))
    return None


def zminy_main_zberezheno(head, baza, main):
    """1.2: чи є в head кожен непорожній рядок, доданий у main відносно baza, і чи не повернувся прибраний main."""
    import collections
    import difflib
    b, m, h = baza.splitlines(), main.splitlines(), head.splitlines()
    dod, prybr = collections.Counter(), collections.Counter()
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, b, m, autojunk=False).get_opcodes():
        if tag in ("replace", "delete"):
            prybr.update(b[i1:i2])
        if tag in ("replace", "insert"):
            dod.update(m[j1:j2])
    cm, ch = collections.Counter(m), collections.Counter(h)
    if any(l.strip() and ch[l] < cm[l] for l in dod):
        return False
    if any(l.strip() and ch[l] > cm[l] for l in prybr):
        return False
    return True


def zminy(vid, do):
    return [f for f in git("diff", "--name-only", vid, do).splitlines() if f]


def zmineno_po_suti(f, vid, do):
    a, b = pokaz(vid, f), pokaz(do, f)
    if a == b:
        return False
    norm = vyd_versii(f) or vyd_versii_skryptu(f)
    if norm and a is not None and b is not None:
        return norm(a) != norm(b)
    return True


def zlyty(mii, baza, inshyi, union=False):
    """git merge-file у пам'яті: (текст, чи без конфліктів)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d)
        for n, t in (("mii", mii), ("baza", baza), ("inshyi", inshyi)):
            (p / n).write_text(t or "", encoding="utf-8")
        args = ["git", "merge-file", "-p"] + (["--union"] if union else []) + [str(p / "mii"), str(p / "baza"), str(p / "inshyi")]
        r = subprocess.run(args, capture_output=True, text=True)
        return r.stdout, r.returncode == 0


def roziaty_konflikt(f):
    """Розв'язати конфлікт rebase у файлі f, якщо він лише у версії чи журналі. Стадії: 1 — база, 2 — main, 3 — свій коміт."""
    baza, main, mii = (pokaz(f":{n}", f) for n in (1, 2, 3))
    if main is None or mii is None:
        return False
    if pathlib.PurePosixPath(f).name == "CHANGELOG.md":
        tekst, _ = zlyty(mii, baza, main, union=True)  # свій запис — перед записами з main
    else:
        norm = vyd_versii(f)
        if not norm:
            return False
        tekst, chysto = zlyty(norm(mii), norm(baza or ""), norm(main))
        if not chysto:
            return False
        if f == PLUGIN_REL:
            v = json.loads(main)["version"]
            tekst = tekst.replace(ZAHLUSHKA, v, 1)
        else:
            m = V.RIADOK.search(main)
            if not m:
                return False
            tekst = tekst.replace(ZAHLUSHKA, m.group(0), 1)
    (KORIN / f).write_text(tekst, encoding="utf-8")
    git("add", "--", f)
    return True


def rebase():
    r = subprocess.run(["git", "-C", str(KORIN), "rebase", "origin/main"], capture_output=True, text=True)
    while r.returncode != 0:
        konflikty = [f for f in git("diff", "--name-only", "--diff-filter=U").splitlines() if f]
        if not konflikty:
            git("rebase", "--abort", check=False)
            raise Zupynka(2, "rebase зупинився без конфліктних файлів:\n" + (r.stderr or r.stdout).strip())
        ne = [f for f in konflikty if not roziaty_konflikt(f)]
        if ne:
            git("rebase", "--abort", check=False)
            raise Zupynka(2, "Конфлікт зі змінами в main (не лише версія чи журнал) — rebase скасовано, нічого не змінено:\n"
                          + "\n".join(f"  {f}" for f in ne) + "\nПоказати власнику, хто й що змінив: git log origin/main -- <файл>")
        r = subprocess.run(["git", "-C", str(KORIN), "-c", "core.editor=true", "rebase", "--continue"],
                           capture_output=True, text=True)


def krok_versii(stara, nova):
    a, b = [tuple(int(x) for x in v.split(".")) for v in (stara, nova)]
    if a[0] != b[0]:
        return "major"
    if a[1] != b[1]:
        return "minor"
    return "patch"


def svoi_riadky_zhurnalu():
    riadky = {}
    for f in zminy("origin/main", "HEAD"):
        if pathlib.PurePosixPath(f).name == "CHANGELOG.md":
            d = git("diff", "-U0", "origin/main", "HEAD", "--", f)
            riadky[f] = [l[1:] for l in d.splitlines() if l.startswith("+") and not l.startswith("+++")]
    return riadky


def zapys_versii(v):
    return re.compile(r"^- (Плагін " + re.escape(v) + r"\.|\*\*" + re.escape(v) + r"\*\*)", re.M)


def predok(a, b):
    return subprocess.run(["git", "-C", str(KORIN), "merge-base", "--is-ancestor", a, b]).returncode == 0


def chas_kyiv():
    """Поточний час за Києвом (1.5), без залежностей; без бази часових поясів — UTC."""
    import datetime
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Europe/Kyiv")).strftime("%d.%m.%Y %H:%M (Київ)")
    except Exception:
        return datetime.datetime.now(datetime.timezone.utc).strftime("%d.%m.%Y %H:%M UTC")


def pochatok():
    git("fetch", "-q", "origin", "main")
    sha = git("rev-parse", "origin/main").strip()
    (KORIN / BAZA_FAIL).write_text(sha + "\n", encoding="utf-8")
    print(f"✓ Початок роботи запам'ятовано: main = {sha[:7]}, плагін {versiia_u('origin/main')}")


def testy_bez_nalashtuvan():
    """1.8: офлайн-тести tests/ із порожніми загальними й системними налаштуваннями git. useConfigOnly — git не вигадує автора
    з імені користувача системи: коміт без user.name і user.email падає, як на сервері GitHub."""
    with tempfile.TemporaryDirectory() as t:
        cfg = pathlib.Path(t) / "gitconfig"
        cfg.write_text("[user]\n\tuseConfigOnly = true\n", encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if not re.fullmatch(r"GIT_(AUTHOR|COMMITTER)_(NAME|EMAIL)|GIT_CONFIG_.*|EMAIL", k)}
        env.update(GIT_CONFIG_GLOBAL=str(cfg), GIT_CONFIG_NOSYSTEM="1")
        return subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"], cwd=KORIN,
                              capture_output=True, text=True, env=env)


def brakuie_paketiv():
    """1.11 (№ 578): пакети з tests/vymohy.txt, яких немає в Python, що запускає тести; файла немає — []."""
    f = KORIN / "tests" / "vymohy.txt"
    if not f.exists():
        return []
    pakety = [m[0] for r in f.read_text(encoding="utf-8").splitlines() if (m := re.match(r"[A-Za-z0-9][\w.-]*", r.strip()))]
    kod = ("import sys\nfrom importlib.metadata import version, PackageNotFoundError\nfor p in sys.argv[1:]:\n"
           "    try:\n        version(p)\n    except PackageNotFoundError:\n        print(p)\n")
    # окремим процесом без -I, як і самі тести: пакети з теки користувача (pip install --user) інакше не видно
    return subprocess.run([sys.executable, "-c", kod, *pakety], cwd=KORIN, capture_output=True, text=True).stdout.split()


VSTANOVYTY = ("python3 -m pip install -r tests/vymohy.txt (якщо pip відмовляє через системний Python — "
              "з ключем --break-system-packages)")


def perevirka(testy=False):
    if git("status", "--porcelain"):
        raise Zupynka(1, "У робочій теці є незакомічені зміни — спершу commit.")
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        git("fetch", "-q", "--deepen=300", "origin", "main")
    git("fetch", "-q", "origin", "main")
    pochatkova_v = versiia_u("HEAD")
    zberezhena = KORIN / BAZA_FAIL
    baza = zberezhena.read_text().strip() if zberezhena.exists() else git("merge-base", "HEAD", "origin/main").strip()
    if git("cat-file", "-t", baza, check=False).strip() != "commit":
        raise Zupynka(2, f"Базового коміту {baza[:7]} немає в клоні — запустіть із повнішим клоном (git fetch --unshallow).")
    ok = KORIN / OK_FAIL                                  # 1.1: власний попередній push — новий початок роботи
    if ok.exists():
        s = ok.read_text().strip()
        if (s != baza and git("cat-file", "-t", s, check=False).strip() == "commit" and predok(baza, s)
                and predok(s, "origin/main") and predok(s, "HEAD")):
            print(f"• власний попередній push {s[:7]} (перевірка — код 0) враховано як початок роботи")
            baza = s
            zberezhena.write_text(s + "\n", encoding="utf-8")
    if not git("rev-list", "origin/main..HEAD").split():
        raise Zupynka(1, "Немає ненадісланих комітів — push не потрібен.")
    osnova_v = versiia_u(git("merge-base", "HEAD", "origin/main").strip())   # 1.9: до rebase — від цієї версії піднято свою
    main_v = versiia_u("origin/main")
    chuzhi = git("log", "--format=%h %an: %s", f"{baza}..origin/main").splitlines()
    if subprocess.run(["git", "-C", str(KORIN), "merge-base", "--is-ancestor", "origin/main", "HEAD"]).returncode != 0:
        print(f"main зрушив (+{len(git('rev-list', 'HEAD..origin/main').split())} коміт(ів)) — rebase своїх комітів…")
        rebase()
    # 3. тихе перезаписування
    svoi = set(zminy("origin/main", "HEAD"))
    ikhni = [f for f in zminy(baza, "origin/main") if f in svoi and zmineno_po_suti(f, baza, "origin/main")]
    vtracheno = []
    for f in ikhni:
        if pathlib.PurePosixPath(f).name == "CHANGELOG.md":
            # записи main мають лишитися в журналі
            main_t, head_t = pokaz("origin/main", f) or "", pokaz("HEAD", f) or ""
            if any(l not in head_t for l in main_t.splitlines() if l.startswith("- ")):
                vtracheno.append(f)
            continue
        norm = vyd_versii(f) or vyd_versii_skryptu(f) or (lambda t: t)
        head_t, baza_t, main_t = pokaz("HEAD", f), pokaz(baza, f), pokaz("origin/main", f)
        if head_t is None or main_t is None:
            vtracheno.append(f)
            continue
        zlyte, chysto = zlyty(norm(head_t), norm(baza_t or ""), norm(main_t))
        if (not chysto or zlyte != norm(head_t)) and not zminy_main_zberezheno(norm(head_t), norm(baza_t or ""), norm(main_t)):
            vtracheno.append(f)
    if vtracheno:
        raise Zupynka(2, "У своїй версії цих файлів немає змін, зроблених у main іншими після початку роботи "
                      "(файл, схоже, скопійовано поверх свіжого main) — push зупинено:\n"
                      + "\n".join(f"  {f}" for f in vtracheno)
                      + "\nКоміти main після початку роботи:\n" + "\n".join(f"  {c}" for c in chuzhi))
    # 4. версія
    povidomlennia = []
    if plahin_zmineno(zminy("origin/main", "HEAD")):
        potochna = versiia_u("HEAD")
        if potochna == main_v:
            krok = krok_versii(osnova_v, pochatkova_v) if osnova_v and pochatkova_v and pochatkova_v != osnova_v else "patch"
            stara_moia = pochatkova_v
            subprocess.run([sys.executable, "-I", str(SKIL / "versiia.py"), krok], check=True, capture_output=True)
            nova = versiia_u_robocha()
            for f, riadky in svoi_riadky_zhurnalu().items():
                if stara_moia and stara_moia != nova:
                    t = (KORIN / f).read_text(encoding="utf-8")
                    for l in riadky:
                        if stara_moia in l:
                            t = t.replace(l, l.replace(stara_moia, nova), 1)
                    (KORIN / f).write_text(t, encoding="utf-8")
            git("add", "-A")
            msg = git("log", "-1", "--format=%B")
            nove_msg = re.sub(r"(?<![\d.])" + re.escape(stara_moia) + r"(?![\d])", nova, msg) if stara_moia and stara_moia != nova else msg
            if nove_msg != msg:   # 1.6: номер версії й у повідомленні коміту, як у CHANGELOG.md
                git("commit", "-q", "--amend", "-m", nove_msg.rstrip("\n"))
            else:
                git("commit", "-q", "--amend", "--no-edit")
            povidomlennia.append(f"версію піднято заново від main: {main_v} → {nova} ({krok}; у своєму коміті була {stara_moia})"
                                 + ("; номер виправлено й у повідомленні коміту" if nove_msg != msg else ""))
        r = subprocess.run([sys.executable, "-I", str(SKIL / "versiia.py"), "--perevirka", git("rev-parse", "origin/main").strip()],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise Zupynka(1, r.stdout.strip() or r.stderr.strip())
        v = versiia_u("HEAD")
        zhurnaly = [f for f in git("ls-files").splitlines() if pathlib.PurePosixPath(f).name == "CHANGELOG.md"]
        zapysy = sum(len(zapys_versii(v).findall((KORIN / f).read_text(encoding="utf-8"))) for f in zhurnaly)
        if zapysy != 1:
            raise Zupynka(1, f"Версія {v}: записів у журналі змін — {zapysy}, має бути рівно 1 "
                          f"(«- Плагін {v}. …» чи «- **{v}** …»).")
    # 6. процеси GitHub Actions (1.3) — до перевірки авторів, щоб виправлення лягло в той самий ненадісланий коміт
    p6 = krok_procesiv(zminy("origin/main", "HEAD"))
    if p6:
        povidomlennia.append(p6)
    # 7. константа версії скрипта проти заголовка (1.7, № 262)
    versii = [f"  {f}: {x}" for f in zminy("origin/main", "HEAD") if f.endswith(".py")
              for x in [versiia_skryptu_pomylka(pokaz("origin/main", f), pokaz("HEAD", f) or "")] if x]
    if versii:
        raise Zupynka(1, "Версія скрипта в заголовку і в константі різна (копію з іншого репозиторію виправити в джерелі):\n"
                      + "\n".join(versii))
    # 5. автори
    chuzhi_avtory = [l for l in git("log", "--format=%h|%an|%ae|%s", "origin/main..HEAD").splitlines()
                     if tuple(l.split("|")[1:3]) != AVTOR]
    if chuzhi_avtory:
        raise Zupynka(1, "Коміти з іншим автором (виправити: git commit --amend --no-edit --reset-author після git config у клоні):\n"
                      + "\n".join(f"  {l}" for l in chuzhi_avtory))
    p8 = krok_vitryny(zminy("origin/main", "HEAD"))   # 8. публічний плагін (1.10)
    if p8:
        povidomlennia.append(p8)
    if testy and (KORIN / "tests").is_dir():
        r = testy_bez_nalashtuvan()
        nemaie = brakuie_paketiv()                        # 1.11
        if r.returncode != 0:
            raise Zupynka(1, "Офлайн-тести не пройшли:\n" + r.stderr[-3000:].rstrip()
                          + (f"\nНемає пакетів із tests/vymohy.txt: {', '.join(nemaie)} — невдача може бути через це, а не через свої зміни. "
                             f"Встановити окремою командою й повторити: {VSTANOVYTY}" if nemaie else ""))
        povidomlennia.append("офлайн-тести — OK (без загальних налаштувань git, як на сервері GitHub)"
                             + (f"; частину могло бути пропущено — немає пакетів: {', '.join(nemaie)}; встановити: {VSTANOVYTY}" if nemaie else ""))
    (KORIN / OK_FAIL).write_text(git("rev-parse", "HEAD").strip() + "\n", encoding="utf-8")
    komity = git("log", "--format=  %h %s", "origin/main..HEAD").rstrip()
    print("\n".join(f"• {p}" for p in povidomlennia))
    if chuzhi:
        print(f"• main після початку роботи змінено іншими ({len(chuzhi)}): " + "; ".join(chuzhi[:5]))
    spilni = [f for f in ikhni if pathlib.PurePosixPath(f).name != "CHANGELOG.md"]   # журнал зливається сам (крок 2)
    if spilni:
        print("• файли, змінені і своїми комітами, і в main іншими після початку роботи (злито, зміни main збережено): "
              + ", ".join(spilni))
    print(f"✓ Можна push ({len(komity.splitlines())} коміт(ів) поверх origin/main; плагін {versiia_u('HEAD')}):\n{komity}")
    print(f"• перевірено {chas_kyiv()} на origin/main {git('rev-parse', '--short=7', 'origin/main').strip()} — "
          "питати про push одразу; якщо main зміниться до push, перевірка повториться")


def obolonka_kroku(krok, robota, proces):
    sh = krok.get("shell")
    for dzherelo in (robota, proces):
        sh = sh or (((dzherelo or {}).get("defaults") or {}).get("run") or {}).get("shell")
    return str(sh).split()[0] if sh else "bash"


def perevir_bash(kod):
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False, encoding="utf-8") as f:
        f.write(kod)
        shliakh = f.name
    try:
        r = subprocess.run(["bash", "-n", shliakh], capture_output=True, text=True)
        return r.returncode == 0, r.stderr.replace(shliakh, "крок").strip()
    finally:
        os.unlink(shliakh)


def perevir_python(kod):
    try:
        compile(kod, "крок", "exec")
        return True, ""
    except SyntaxError as e:
        return False, f"{e.msg}, рядок {e.lineno}"


def perevirka_procesiv(korin=None):
    """1.3 (запис 190 реєстру пропозицій; зразок — .github/perevirka_procesiv.py в edrsr-indeks): (кроків, помилки).
    Без PyYAML — None замість переліку помилок (перевірку не виконано)."""
    korin = pathlib.Path(korin or KORIN)
    faily = sorted(list((korin / ".github" / "workflows").glob("*.yml")) + list((korin / ".github" / "workflows").glob("*.yaml")))
    if not faily:
        return 0, []
    try:
        import yaml
    except ImportError:
        return 0, None
    pomylky, krokiv = [], 0
    for fl in faily:
        nazva_f = fl.relative_to(korin).as_posix()
        try:
            proces = yaml.safe_load(fl.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            pomylky.append(f"{nazva_f}: не розбирається як YAML: {str(e).splitlines()[0]}")
            continue
        for nazva_r, robota in ((proces or {}).get("jobs") or {}).items():
            for i, krok in enumerate((robota or {}).get("steps") or [], 1):
                if not isinstance(krok, dict) or "run" not in krok:
                    continue
                krokiv += 1
                nazva = krok.get("name") or f"крок {i}"
                kod = VYRAZ.sub("ZAGLUSHKA", str(krok["run"]))
                sh = obolonka_kroku(krok, robota, proces)
                if sh in ("bash", "sh"):
                    ok, tekst = perevir_bash(kod)
                elif sh.startswith("python"):
                    ok, tekst = perevir_python(kod)
                else:
                    continue                              # pwsh, cmd тощо — не перевіряються
                if not ok:
                    pomylky.append(f"{nazva_f} / {nazva_r} / {nazva}: {tekst}")
    return krokiv, pomylky


def krok_procesiv(svoi_faily):
    """Крок 6: помилка синтаксису в процесах — код 1; без PyYAML — код 1, лише якщо свої коміти змінюють процеси."""
    krokiv, pomylky = perevirka_procesiv()
    if pomylky is None:
        zmineni = [f for f in svoi_faily if f.startswith(".github/workflows/")]
        if zmineni:
            raise Zupynka(1, "Немає пакета PyYAML — процеси .github/workflows не перевірено, а свої коміти їх змінюють: "
                          + ", ".join(zmineni) + ". Встановити окремою командою: python3 -m pip install pyyaml")
        return "процеси GitHub Actions не перевірено: немає PyYAML (свої коміти процесів не змінюють)"
    if pomylky:
        raise Zupynka(1, "Помилки синтаксису в командах процесів GitHub Actions (bash -n / compile; ${{ … }} — заглушка):\n"
                      + "\n".join(f"  {p}" for p in pomylky))
    return f"процеси GitHub Actions: кроків з командами {krokiv}, помилок синтаксису немає" if krokiv else None


# 1.10: з яких файлів складено публічний плагін sudova-praktyka — за репозиторіями
VITRYNA = {"edrsr-tool": ("vitryna/zbyrach/", "vitryna/shablony/", "plugins/edrsr-court-decisions/skills/edrsr-court-decisions/SKILL.md",
                          "plugins/edrsr-court-decisions/skills/edrsr-court-decisions/reference/dzherela.md",
                          "plugins/edrsr-court-decisions/skills/edrsr-court-decisions/reference/kody.md",
                          "plugins/edrsr-court-decisions/skills/edrsr-court-decisions/scripts/edrsr.py"),
           "sdi-tools": ("skills/praktyka-espl/SKILL.md", "skills/praktyka-espl/scripts/hudoc.py")}
AKAUNT_URL = "https://github.com/viacheslavpleskach-cpu/"


def krok_vitryny(svoi_faily):
    """Крок 8: пробна збірка публічного плагіна → рядок звіту або None (файлів плагіна не змінено)."""
    tut = "edrsr-tool" if hasattr(V, "TEKA") else "sdi-tools"
    zmineni = [f for f in svoi_faily if f.startswith(VITRYNA[tut]) and zmineno_po_suti(f, "origin/main", "HEAD")]
    if not zmineni:
        return None
    susidy = os.environ.get("PERED_PUSH_SUSIDY")
    with tempfile.TemporaryDirectory() as t:
        teky = {}
        for r in ("edrsr-tool", "sdi-tools", "espl-hudoc"):
            teky[r] = str(KORIN) if r == tut else os.path.join(susidy or t, r)
            if r == tut or susidy:
                continue
            try:
                k = subprocess.run(["git", "clone", "-q", "--depth", "1", AKAUNT_URL + r, teky[r]], capture_output=True, text=True, timeout=300)
            except subprocess.TimeoutExpired:
                k = None
            if k is None or k.returncode:
                return f"пробну збірку публічного плагіна НЕ виконано: {r} не завантажився — сказати про це власнику (змінено: {', '.join(zmineni)})"
        zbyrach = os.path.join(teky["edrsr-tool"], "vitryna", "zbyrach", "zibraty.py")
        nemaie = [x for x in (zbyrach, teky["sdi-tools"], teky["espl-hudoc"]) if not os.path.exists(x)]
        if nemaie:
            return f"пробну збірку публічного плагіна НЕ виконано: немає {', '.join(nemaie)} — сказати про це власнику"
        k = subprocess.run([sys.executable, "-I", zbyrach, "--edrsr", teky["edrsr-tool"], "--sdi", teky["sdi-tools"], "--espl", teky["espl-hudoc"],
                            "--vykhid", os.path.join(t, "vykhid")], capture_output=True, text=True)
        if k.returncode:
            raise Zupynka(1, f"Публічний плагін sudova-praktyka з цими змінами не збереться (код {k.returncode}). Виправити текст або додати правило в "
                          "edrsr-tool vitryna/zbyrach/pravyla.py; якщо правило вже є в іншому локальному клоні — задати PERED_PUSH_SUSIDY:\n"
                          + (k.stdout + k.stderr).strip()[-2500:])
    return f"пробна збірка публічного плагіна sudova-praktyka — OK ({', '.join(zmineni)})"


def versiia_u_robocha():
    return json.loads(V.PLUGIN.read_text(encoding="utf-8"))["version"]


def main(argv):
    try:
        if argv and argv[0] == "pochatok":
            pochatok()
        elif argv and argv[0] == "procesy":
            print("✓ " + (krok_procesiv([".github/workflows/"]) or "процесів GitHub Actions немає"))
        elif not argv or argv[0] in ("perevirka", "--testy"):
            perevirka(testy="--testy" in argv)
        else:
            sys.exit(__doc__)
    except Zupynka as e:
        print(("✗ " if e.kod == 1 else "⛔ ") + str(e))
        sys.exit(e.kod)


if __name__ == "__main__":
    main(sys.argv[1:])

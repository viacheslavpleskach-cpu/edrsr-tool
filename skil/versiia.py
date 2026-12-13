#!/usr/bin/env python3
"""Версія плагіна edrsr-court-decisions: підняти її одним кроком і перевірити, що її не забули підняти.

Автор: В'ячеслав Плескач. 14.12.2026.

Навіщо. claude.ai бере нову копію плагіна лише тоді, коли в `.claude-plugin/plugin.json` змінилася `version`.
Корінь плагіна — `plugins/edrsr-court-decisions`: лише зміни в ній вимагають нової version
(кореневий edrsr.py, tests/, skil/ і .github/ — ні; копія edrsr.py у плагіні — так).

Запуск:
  python3 skil/versiia.py patch            # 1.17.1 → 1.17.2 (також minor, major або явний номер, напр. 1.18.0)
  python3 skil/versiia.py --perevirka      # рядки версії в усіх SKILL.md збігаються з plugin.json
  python3 skil/versiia.py --perevirka BASE # те саме + якщо від коміту BASE змінився плагін, version мала змінитися

Що змінює підняття: `version` у plugin.json і «Скіл версії X.Y.Z (ДД.ММ.РРРР)» у SKILL.md скіла;
запис у CHANGELOG.md теки скіла — вручну.
"""
import datetime
import json
import pathlib
import re
import subprocess
import sys

KORIN = pathlib.Path(__file__).resolve().parent.parent
TEKA = "plugins/edrsr-court-decisions"
PLUGIN = KORIN / TEKA / ".claude-plugin" / "plugin.json"
PLAHIN = "edrsr-court-decisions"
RIADOK = re.compile(r"Скіл версії (\d+\.\d+(?:\.\d+)?) \((\d\d\.\d\d\.\d{4})\)")


def skily():
    return sorted(KORIN.glob(TEKA + "/skills/*/SKILL.md"))


def potochna():
    return json.loads(PLUGIN.read_text(encoding="utf-8"))["version"]


def nastupna(v, krok):
    if re.fullmatch(r"\d+\.\d+\.\d+", krok):
        return krok
    a, b, c = (int(x) for x in v.split("."))
    if krok == "patch":
        return f"{a}.{b}.{c + 1}"
    if krok == "minor":
        return f"{a}.{b + 1}.0"
    if krok == "major":
        return f"{a + 1}.0.0"
    sys.exit(f"Невідомий крок «{krok}»: patch, minor, major або номер X.Y.Z")


def pidniaty(krok):
    stara = potochna()
    nova = nastupna(stara, krok)
    try:
        from zoneinfo import ZoneInfo
        zona = ZoneInfo("Europe/Kyiv")
    except Exception:  # немає бази часових поясів (Windows без tzdata)
        zona = None
    data = datetime.datetime.now(zona).strftime("%d.%m.%Y")
    tekst = PLUGIN.read_text(encoding="utf-8")
    tekst, n = re.subn(r'("version"\s*:\s*")[^"]*(")', lambda m: m.group(1) + nova + m.group(2), tekst, count=1)
    if n != 1:
        sys.exit(f"У {PLUGIN} немає поля version")
    PLUGIN.write_text(tekst, encoding="utf-8")
    novyi = f"Скіл версії {nova} ({data})"
    for s in skily():
        t = s.read_text(encoding="utf-8")
        if not RIADOK.search(t):
            sys.exit(f"У {s} немає «Скіл версії X.Y.Z (ДД.ММ.РРРР)»")
        t = RIADOK.sub(novyi, t, count=1)
        s.write_text(t, encoding="utf-8")
    print(f"Плагін {PLAHIN}: {stara} → {nova}; рядок версії оновлено в SKILL.md. Не забудьте запис у {TEKA}/skills/{PLAHIN}/CHANGELOG.md.")


def git(*args):
    return subprocess.run(["git", "-C", str(KORIN), *args], check=True, capture_output=True, text=True).stdout


def pereviryty(base=None):
    v = potochna()
    pomylky = []
    for s in skily():
        m = RIADOK.search(s.read_text(encoding="utf-8"))
        if not m:
            pomylky.append(f"{s.relative_to(KORIN)}: немає «Скіл версії X.Y.Z (ДД.ММ.РРРР)»")
        elif m.group(1) != v:
            pomylky.append(f"{s.relative_to(KORIN)}: рядок версії {m.group(1)}, а plugin.json — {v}")
    if base and set(base) != {"0"}:
        zminy = [f for f in git("diff", "--name-only", base, "HEAD").splitlines() if f.startswith(TEKA + "/")]
        try:
            bula = json.loads(git("show", f"{base}:{TEKA}/.claude-plugin/plugin.json"))["version"]
        except subprocess.CalledProcessError:
            bula = None
        if zminy and bula == v:
            pomylky.append(
                f"Плагін змінено ({len(zminy)} файл(ів), напр. {zminy[0]}), а version у plugin.json лишилася {v} — "
                f"claude.ai не побачить оновлення. Запустіть: python3 skil/versiia.py patch"
            )
    if pomylky:
        print("\n".join("✗ " + p for p in pomylky))
        sys.exit(1)
    print(f"✓ Версія плагіна {PLAHIN} {v}: рядки в SKILL.md узгоджені" + (f"; зміни від {base[:7]} перевірено" if base else ""))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "--perevirka":
        pereviryty(a[1] if len(a) > 1 else None)
    else:
        pidniaty(a[0])

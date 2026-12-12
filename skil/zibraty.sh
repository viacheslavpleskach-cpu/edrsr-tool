#!/usr/bin/env bash
# Збирає ZIP скіла «edrsr-court-decisions»: уся тека скіла (SKILL.md, reference/, CHANGELOG.md, scripts/edrsr.py).
# Автор: В'ячеслав Плескач
# Запуск: bash skil/zibraty.sh <тека для результату> [--onovyty-plahin]
# Джерело тексту — plugins/edrsr-court-decisions/skills/edrsr-court-decisions/ (та сама тека — скіл плагіна).
# Результат: <тека>/edrsr-court-decisions.zip, edrsr-court-decisions.kliuch (ключ вмісту), edrsr-court-decisions.versiia.txt (з чого зібрано).
set -euo pipefail
NAZVA="edrsr-court-decisions"
KORIN="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "${1:?Вкажіть теку для результату}"
OUT="$(cd "$1" && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
S="$TMP/$NAZVA"
komit() { git -C "$1" log -1 --format='%h від %ad — %s' --date=format:%d.%m.%Y; }
# Текст скіла — у теці плагіна; scripts/edrsr.py там — копія кореневого edrsr.py і має з ним збігатися.
PL="$KORIN/plugins/$NAZVA/skills/$NAZVA"
if ! cmp -s "$KORIN/edrsr.py" "$PL/scripts/edrsr.py"; then
  if [ "${2:-}" = "--onovyty-plahin" ]; then
    cp "$KORIN/edrsr.py" "$PL/scripts/edrsr.py"
    echo "Копію edrsr.py у плагіні оновлено — закомітити її разом зі зміною (і підняти version у plugin.json)."
  else
    echo "Помилка: plugins/$NAZVA/skills/$NAZVA/scripts/edrsr.py відрізняється від edrsr.py." >&2
    echo "Запустіть: bash skil/zibraty.sh <тека> --onovyty-plahin, підніміть version у plugin.json і закомітьте." >&2
    exit 1
  fi
fi
mkdir -p "$S"
cp -r "$PL/." "$S/"
VERSIIA="edrsr-tool: коміт $(komit "$KORIN")"
( cd "$TMP" && find "$NAZVA" -type f -print0 | xargs -0 sha256sum ) > "$TMP/vmist.txt"

# --- перевірка шляхів, ключ вмісту, ZIP ---
if ( cd "$TMP" && find "$NAZVA" | LC_ALL=C grep -q '[^ -~]' ); then
  echo "Помилка: у скілі є шлях не з ASCII — claude.ai такий ZIP не прийме" >&2; exit 1
fi
KLIUCH="$(LC_ALL=C sort "$TMP/vmist.txt" | sha256sum | cut -c1-12)"
rm -f "$OUT/$NAZVA.zip"
( cd "$TMP" && find "$NAZVA" | LC_ALL=C sort | zip -X -q "$OUT/$NAZVA.zip" -@ )
printf '%s\n' "$KLIUCH" > "$OUT/$NAZVA.kliuch"
printf '%s\n' "$VERSIIA" > "$OUT/$NAZVA.versiia.txt"
echo "Зібрано: $OUT/$NAZVA.zip (ключ вмісту $KLIUCH)"
printf '%s\n' "$VERSIIA"

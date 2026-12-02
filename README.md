# edrsr-tool

`edrsr.py` — вибірка судових рішень з відкритих даних ЄДРСР (річні архіви — зі свіжішого з двох джерел: сайт ДСА
https://court.gov.ua/opendata/ — основне, data.gov.ua — якщо його архів новіший на 12+ год чи ДСА не відповідає; `--dzherelo auto|portal|dsa`): рішення у справі, рішення судді за період,
за doc_id, пошук за текстом, коди судів, реєстр Excel і зведений PDF.

Автор: В'ячеслав Плескач. Містить лише код роботи з відкритими даними.

Отримання, перевірка версії і запуск:

```bash
# 1. Отримати і показати версію (коміт і sha256 — щоб користувач бачив, яку саме версію коду запущено)
git clone --depth 1 https://github.com/viacheslavpleskach-cpu/edrsr-tool ~/edrsr_tool
git -C ~/edrsr_tool log -1 --format='%h %s' && sha256sum ~/edrsr_tool/edrsr.py
# 2. Залежності — явним окремим кроком (скрипт сам пакети не встановлює)
python3 -m pip install -q --break-system-packages duckdb striprtf openpyxl pypdf
# 3. Запуск з іншої теки, з -I (check — лише для діагностики)
cd ~ && python3 -I ~/edrsr_tool/edrsr.py --help
```

Запускати лише ту версію, на яку користувач дав дозвіл: sha256 файлу має збігатися з указаним у дозволі.
Якщо sha256 інший або запуск заблоковано — не запускати і не пробувати інший шлях, а повідомити користувачу
й попросити дозволу на цю версію.

Єдина копія скрипта: її використовують скіл «edrsr-court-decisions» і інструменти проєкту «СДІ»
(`sdi-tools/get.sh` завантажує його як `edrsr_vybirka.py`). Зміни вносити лише тут.

## Скіл для Claude

Скіл «edrsr-court-decisions» містить `edrsr.py` у теці `scripts/`: у чатах скрипт запускають з теки скіла, репозиторій не клонують.

- `skil/SKILL.md` і `skil/CHANGELOG.md` — текст скіла. Змінювати тут, а не карткою в чаті: під час збирання ZIP текст береться звідси.
- `skil/zibraty.sh` — збирає ZIP скіла: `bash skil/zibraty.sh <тека для результату>`.
- GitHub Actions (`.github/workflows/skil.yml`) після push у main збирає ZIP і публікує його в Releases, якщо вміст скіла змінився. Свіжий архів: https://github.com/viacheslavpleskach-cpu/edrsr-tool/releases/latest/download/edrsr-court-decisions.zip
- Встановити: claude.ai → Customize → Skills → Upload a skill, підтвердити заміну. Сам репозиторій скіл у Claude не оновлює — цей крок ручний.

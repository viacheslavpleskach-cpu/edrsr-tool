# edrsr-tool

`edrsr.py` — вибірка судових рішень з відкритих даних ЄДРСР (річні архіви — зі свіжішого з двох джерел: сайт ДСА
https://court.gov.ua/opendata/ — основне, data.gov.ua — якщо його архів новіший на 12+ год чи ДСА не відповідає; `--dzherelo auto|portal|dsa`): рішення у справі, рішення судді за період,
за doc_id, пошук за текстом, коди судів, реєстр Excel і зведений PDF.

Автор: В'ячеслав Плескач. Містить лише код роботи з відкритими даними.

У чатах Claude проєкту «СДІ» репозиторій не клонують: скрипт приходить плагіном (розділ «Скіл для Claude» нижче). Команди нижче — для роботи поза Claude і для внесення змін:

```bash
# 1. Отримати і показати версію (коміт і sha256 — щоб користувач бачив, яку саме версію коду запущено)
git clone --depth 1 https://github.com/viacheslavpleskach-cpu/edrsr-tool ~/edrsr_tool
git -C ~/edrsr_tool log -1 --format='%h %s' && sha256sum ~/edrsr_tool/edrsr.py
# 2. Залежності — явним окремим кроком (скрипт сам пакети не встановлює)
python3 -m pip install -q --break-system-packages duckdb striprtf openpyxl pypdf
# 3. Запуск з іншої теки, з -I (check — лише для діагностики)
cd ~ && python3 -I ~/edrsr_tool/edrsr.py --help
```

Якщо запуск заблоковано середовищем — не пробувати інший шлях, а назвати користувачу дію та причину.

Джерело скрипта — цей репозиторій: зміни вносити лише тут. Копії: у плагіні цього ж репозиторію
(`plugins/edrsr-court-decisions/skills/edrsr-court-decisions/scripts/edrsr.py`) і в sdi-tools
(`edrsr_vybirka.py`; оновлює `bash skil/onovyty-kopii.sh` у sdi-tools).

## Тести

Офлайн-тести (без мережі; архіви-фікстури генеруються в тимчасовій теці, кеш окремий):

```bash
python3 -m pip install -q --break-system-packages duckdb openpyxl striprtf pypdf
python3 -m unittest discover -s tests -v
```

GitHub Actions (`.github/workflows/testy.yml`) запускає їх на кожен push у main — на Linux і Windows — і звіряє копію скрипта в плагіні з кореневим `edrsr.py`.

## Скіл для Claude

Скіл «edrsr-court-decisions» містить `edrsr.py` у теці `scripts/`: у чатах скрипт запускають з теки скіла, репозиторій не клонують.

- `plugins/edrsr-court-decisions/skills/edrsr-court-decisions/` — скіл цілком: `SKILL.md`, `CHANGELOG.md` і `scripts/edrsr.py` (копія кореневого `edrsr.py`). Текст скіла змінювати тут, а не карткою в чаті.
- **Плагін (пілот з 02.12.2026).** Репозиторій є джерелом плагінів для claude.ai: `.claude-plugin/marketplace.json` і `plugins/edrsr-court-decisions/.claude-plugin/plugin.json`. Додати: claude.ai → Customize → Plugins → Add → Add marketplace → `viacheslavpleskach-cpu/edrsr-tool`, увімкнути «Sync automatically». Після кожної зміни скіла піднімати `version` у `plugin.json`.
- `skil/zibraty.sh` — збирає ZIP скіла (запасний шлях): `bash skil/zibraty.sh <тека для результату>`. Якщо кореневий `edrsr.py` змінено, спершу `bash skil/zibraty.sh <тека> --onovyty-plahin` — оновлює копію в плагіні; без цього збирання зупиняється з помилкою.
- GitHub Actions (`.github/workflows/skil.yml`) після push у main збирає ZIP і публікує його в Releases, якщо вміст скіла змінився. Свіжий архів: https://github.com/viacheslavpleskach-cpu/edrsr-tool/releases/latest/download/edrsr-court-decisions.zip
- Встановити ZIP вручну: claude.ai → Customize → Skills → Upload a skill, підтвердити заміну.

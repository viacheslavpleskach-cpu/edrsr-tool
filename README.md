# edrsr-tool

`edrsr.py` — вибірка судових рішень з відкритих даних ЄДРСР (річні архіви — зі свіжішого з двох джерел: сайт ДСА
https://court.gov.ua/opendata/ — основне, data.gov.ua — якщо його архів новіший більш ніж на 12 год чи ДСА не відповідає; `--dzherelo auto|portal|dsa`): рішення у справі, рішення судді за період,
за doc_id, пошук за текстом, коди судів, реєстр Excel і зведений PDF; з 4.1 — затримка надсилання до реєстру по судді на
тлі суду (`zatrymka`), пов'язані провадження за номером ЄРДР у текстах (`erdr`), номери справ з файла (`--case-file`);
з 4.2 — пошук у покажчику номерів ЄРДР (`erdr --nomer / --case` без `--in`).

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

## Покажчик номерів ЄРДР

`erdr_indeks.py` (з 19.12.2026) — пари «номер ЄРДР — судове рішення» з текстів ЄДРСР (номери ЄРДР у текстах не
знеособлені) для кримінальних документів, ухвалених з 2018 р., чотирьох судів: Печерський районний суд м. Києва (2606),
Київський апеляційний суд (4824), ВАКС (4910), ККС ВС (9941). Тексти читаються з od.reyestr.court.gov.ua і відкидаються;
у релізі `e-…` репозиторію edrsr-indeks — по року ухвалення `pary_РРРР.parquet`, `opysky_РРРР.parquet` (числа іншої
довжини після «провадження №»), `dok_РРРР.parquet` (облік документів), `erdr.json`; опис — `erdr_meta.json` у main.
Збирає процес «Збірка покажчика ЄРДР» (`.github/workflows/erdr.yml` у edrsr-indeks): щоденне дорахування (нові й змінені
документи, повтор невдалих завантажень; документи, файлу яких немає на сервері — 404, — лише щонеділі); повна збірка років — вручну, групами років ланцюжком (`roky`:
`2018-2019;2020-2021;…`). Пошук — `edrsr.py erdr --nomer … / --case …` без `--in`. Команди й формат — шапка `erdr_indeks.py`.
З 1.2.0 у `erdr_meta.json` є поле `perevireno` — час останнього успішного збору чи дорахування за Києвом: якщо змін
немає, реліз не публікується, а `vidmitka` оновлює лише це поле (за ним «Сторож Judex» бачить, що дорахування працює);
у журналі збору — підсумок причин помилок завантаження текстів (кількість і з якої до якої секунди).

## Індекс edrsr-indeks

`edrsr_indeks.py` збирає з річних архівів ЄДРСР індекс для швидких вибірок і публікує його в GitHub Releases
публічного репозиторію https://github.com/viacheslavpleskach-cpu/edrsr-indeks (`meta.json` у main описує чинні релізи).
`edrsr.py` 4.0 читає його сам (`--dzherelo auto`): `meta --case`, `meta --court/--court-name`, `doc --id`, `nove`.

**Опис частини** (`chastyna.json`, з `edrsr_indeks.py` 1.0.2, 20.12.2026; незалежний аудит ЄДРСР № 5, 6, 16, 31): `porozhni` —
легітимно порожні групи (`edrsr.py` 4.3.0 відрізняє їх від пошкодженого опису), `doc_bloky`, `novi_vid` / `novi_do` — вікно днів
оприлюднення і остання дата оприлюднення в даних, `zbirach_git`, `skrypty_sha256`, `zalezhnosti` — з якого коду й пакетів
зібрано. `meta.json` у main оновлюється з вмісту й SHA одного читання: збій читання, крім підтвердженої відсутності (404),
перериває оновлення; конфлікт SHA — перечитування й повторне злиття (`onovyty_meta`).

**Частини.** `arkhiv` — 2006 … позаминулий рік (перебудова щотижня); `potochna` — минулий і поточний рік (щоночі).
Якщо поточну частину зібрано понад 2 доби тому, `edrsr.py` бере її роки з річних архівів.

**Файли частини** (колонки — як у річному архіві, рядки, плюс `k` — ключ справи і `archive_year`):

| Файл | Розкладка | Для чого |
|---|---|---|
| `sprava_000…127.parquet` | шард = `int(md5(k)[:8], 16) % 128`, сортування за `k`, датою | `meta --case`, `doc` |
| `sud_00…63.parquet` | `court_code % 64`, сортування за судом, суддею, датою | `meta --court`, `--court-name` |
| `doc_NNNN.parquet` | `doc_id // 500000`; лише `doc_id`, `k`, `archive_year` | `doc --id` |
| `novi_РРРР-ММ-ДД.parquet` | документи, оприлюднені (`date_publ`) того дня, останні 30 днів | `nove` |
| `zvedennia_suddi.parquet` | суд × суддя × місяць надходження × форма: документів, вилучених, затримка надсилання (медіана, 90-й перцентиль, максимум) | аналітика (`zatrymka` рахує точно — з файлів `sud_*` через `meta`) |
| `*.csv`, `chastyna.json` | довідники найновішого року; опис частини (роки, джерела, кількість, межі doc_id, sha256 файлів) | |

Ключ справи `k` — `edrsr.case_key` (без усіх пробільних символів і регістру, без кінцевого літерного суфікса); формула шарда
та сама, що в `stan_poshuk.py` (sdi-tools).

**Де збирається.** Процес GitHub Actions репозиторію edrsr-indeks (`.github/workflows/zbirka.yml`): поточна частина —
щодня (~09:23 за Києвом), архівна — щонеділі, а також вручну (Actions → «Збірка індексу ЄДРСР» → Run workflow, вибрати
частину). Він бере `edrsr_indeks.py` з main цього репозиторію і публікує вбудованим токеном GitHub (лише edrsr-indeks).
Перевірено 12.12.2026: сервери GitHub мають доступ до сайту ДСА і data.gov.ua; поточна частина збирається за ~3 хв.

**Вручну** (ПК чи NAS, запасний шлях; `edrsr.py` лежить поруч; залежності — як для `edrsr.py`):

```bash
python3 edrsr_indeks.py build --chastyna arkhiv --out indeks_arkhiv --memory 4GB --temp <тека з місцем>
python3 edrsr_indeks.py perevir --dir indeks_arkhiv --sha
GH_TOKEN=<токен> python3 edrsr_indeks.py publikuj --dir indeks_arkhiv
```

Токен — fine-grained, лише репозиторій edrsr-indeks, дозвіл Contents: Read and write. Без токена, але з авторизованим
GitHub CLI (`gh`) публікація йде через нього. `publikuj --lokalno <тека>` — «публікація» в теку (перевірка без GitHub);
`edrsr.py` читає таку теку, якщо задати `EDRSR_INDEKS=<тека>`. Розмір: ~68 МБ на мільйон документів
(поточна частина 2025–2026 — 1,2 ГБ, увесь реєстр 2006–2026 — орієнтовно 9,5 ГБ); збирання — ~3 хв на 18 млн документів
(хмарне середовище, 2 ядра) без часу завантаження архівів.

## Тести

Офлайн-тести (без мережі; архіви-фікстури генеруються в тимчасовій теці, кеш окремий):

```bash
python3 -m pip install -q --break-system-packages duckdb openpyxl striprtf pypdf
python3 -m unittest discover -s tests -v
```

GitHub Actions (`.github/workflows/testy.yml`) запускає їх на кожен push у main — на Linux і Windows — і звіряє копію скрипта в плагіні з кореневим `edrsr.py`.

## Скіл для Claude

Скіл «edrsr-court-decisions» містить `edrsr.py` у теці `scripts/`: у чатах скрипт запускають з теки скіла, репозиторій не клонують.

- `plugins/edrsr-court-decisions/skills/edrsr-court-decisions/` — скіл цілком: `SKILL.md` (ядро), `reference/` (частина 2 — рух справи й розподіл, джерела даних, коди; читаються за потреби), `CHANGELOG.md` і `scripts/edrsr.py` (копія кореневого `edrsr.py`). Текст скіла змінювати тут, а не карткою в чаті.
- **Плагін (пілот з 02.12.2026).** Репозиторій є джерелом плагінів для claude.ai: `.claude-plugin/marketplace.json` і `plugins/edrsr-court-decisions/.claude-plugin/plugin.json`. Додати: claude.ai → Customize → Plugins → Add → Add marketplace → `viacheslavpleskach-cpu/edrsr-tool`, увімкнути «Sync automatically» (працює, якщо застосунок Claude на GitHub має доступ до репозиторію; інакше — «Check for updates» після push). Після кожної зміни теки плагіна піднімати версію: `python3 skil/versiia.py patch` (або `minor`) — змінює `version` у `plugin.json` і «Скіл версії X.Y.Z (дата)» у SKILL.md; запис у CHANGELOG.md скіла — вручну. Процес Actions «Версія плагіна edrsr-court-decisions» (`.github/workflows/versiia.yml`) після push у main перевіряє, що версію не забули підняти. **Паралельні чати** (з 19.12.2026): одразу після `git clone` — `python3 -I skil/pered_push.py pochatok`, перед кожним push — `python3 -I skil/pered_push.py`: rebase своїх комітів на свіжий main (конфлікти лише у версії й CHANGELOG.md — автоматично), зупинка, якщо чужі зміни в main зникли б, версія заново від main, перевірка журналу й автора; сам нічого не відправляє. Код 0 — можна push, 1 — виправити, 2 — показати власнику. Після коду 0 скрипт запам'ятовує перевірений коміт; коли він уже в main (відправлено), наступна перевірка в тому самому клоні бере його за початок роботи — свій попередній push не вважається «чужими змінами», тож для другого push з того самого чату свіжий клон не потрібен (1.1). Номери версій окремих скриптів (`VERSION = '…'`, «Версія X.Y.Z (дата)», напр. `erdr_indeks.py`) з main не порівнюються, а за нечистого злиття досить, щоб усі рядки, додані в main, лишилися у файлі й не повернулися прибрані (1.2): розв'язуючи конфлікт, рядки з main не переписувати, свій опис версії — окремими рядками. З 1.3 (20.12.2026) — і перевірка синтаксису команд у `.github/workflows` (bash -n, compile для python, заглушки замість `${{ … }}`; окремо — `python3 -I skil/pered_push.py procesy`), як `.github/perevirka_procesiv.py` в edrsr-indeks. Той самий файл і тести — у sdi-tools (`tests/test_pered_push.py`).
- `skil/zibraty.sh` — збирає ZIP скіла (запасний шлях): `bash skil/zibraty.sh <тека для результату>`. Якщо кореневий `edrsr.py` змінено, спершу `bash skil/zibraty.sh <тека> --onovyty-plahin` — оновлює копію в плагіні; без цього збирання зупиняється з помилкою.
- GitHub Actions (`.github/workflows/skil.yml`) після push у main збирає ZIP і публікує його в Releases, якщо вміст скіла змінився. Свіжий архів: https://github.com/viacheslavpleskach-cpu/edrsr-tool/releases/latest/download/edrsr-court-decisions.zip
- Встановити ZIP вручну: claude.ai → Customize → Skills → Upload a skill, підтвердити заміну.

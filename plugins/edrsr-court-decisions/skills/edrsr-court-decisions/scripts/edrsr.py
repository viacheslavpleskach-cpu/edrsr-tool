#!/usr/bin/env python3
"""ЄДРСР: вибірка судових рішень з відкритих даних (сайт ДСА court.gov.ua; резерв — data.gov.ua), тексти, пошук за текстом, реєстр Excel і зведений PDF.

Автор: В'ячеслав Плескач. Версія 4.8.3 (22.12.2026): файли індексу й покажчика ЄРДР у кеші
звіряються за SHA-256, а не лише за розміром; змінений файл завантажується знову. Версія 4.8.2 (22.12.2026; самоперевірка на види вад аудиту практики): порожні, обрізані чи не
того типу службові файли — рік у кеші (розміри файлів — .rozmiry.json), .perevireno.json, префікси судів, підсумок, маніфест
текстів, опис індексу й покажчика ЄРДР — готуються знову або дають зупинку з причиною, а не traceback (раніше команда з таким
роком падала, доки кеш не вилучали вручну); вибірки не змінилися. Версія 4.8.1 (22.12.2026): поточний рік — за Києвом, а не за годинником сервера (UTC); вибірки не змінилися.
Версія 4.8.0 (21.12.2026; незалежний аудит ЄДРСР, рецензія R4, № 53–55, патч аудитора: nove з індексу
звіряє novi_dni з незалежним переліком днів джерела dni_dzherela (збирач edrsr_indeks.py 1.4.0) — розбіжність зупиняє, опис
без переліку — попередження «нульові дні є припущенням» (№ 54); завершення акта підтверджують щонайменше два слова після
заголовка резолютивної частини, а не будь-який символ (№ 53); report лише з --xlsx скидає відомості про PDF попереднього
запуску — «не запитано» (№ 55)). Версія 4.7.1 (21.12.2026; «Можливості покращення» черги Г рецензії R3, № 38: doc --id розпізнає
адреси сайту з www. і зі стандартним портом схеми; облікові дані в адресі й інший порт — як і раніше, «не розпізнано»).
Версія 4.7.0 (21.12.2026; незалежний аудит ЄДРСР, рецензія раунду 3, № 35–42, 45: розбір
адрес лише відомого вузла, межі покриття nove — суперечність novi_dni і files зупиняє, будень поточної частини без документів
рве покриття, вихідні й рідкі дні архівної частини — нульові дні джерела; скорочена публікація без завершення — «не
встановлено»; змішані схеми опису ЄРДР; PDF і допоміжні TSV не лишаються від попереднього запуску). Версія 4.6.2 (20.12.2026; незалежний аудит ЄДРСР, п'ята черга, № 30): вміст вхідного TSV — лише
дані: рядок із нецифровим doc_id (ім'я файла тексту) відкидається, doc_url поза od.reyestr.court.gov.ua (інший вузол,
file://, облікові дані чи нестандартний порт в адресі) не завантажується, web_url поза reyestr.court.gov.ua не стає
посиланням — з попередженням і переліком у межах перевірки (vidkhyleno_vkhid); значення з даних, що починаються з «=»,
записуються в Excel як текст, а не формула. № 18 (залишок): erdr без --in — документи покажчика з непридатним після
перетворення текстом (збирач erdr_indeks.py 1.7.0: tekst = -4) — окремим попередженням; у межах перевірки —
neprydatnyi_tekst і z_tekstom_bez_nomera (для старих описів — «невідомо»). Версія 4.6.1 (20.12.2026; реєстр пропозицій № 222): erdr без --in читає з покажчика тип
зв'язку (колонка zviazok: номер провадження акта / згадка / без контексту) і тип публікації документа (збирач
erdr_indeks.py 1.6.0+; роки читаються з union_by_name — старі файли без колонок); пари, зібрані раніше, — «невідомо»
з попередженням (заповнюються щотижневою звіркою вмісту, план — 13 груп, завершення звіряти окремо).
Версія 4.6.0 (20.12.2026; незалежний аудит ЄДРСР, четверта черга, № 4, 17, 19, 20):
№ 4 — три окремі ознаки тексту: технічний стан файла, тип публікації (повна / скорочена — лише вступна й резолютивна
частини / не встановлено) і придатність для аналізу мотивів (так / ні / не встановлено); <тека>/_publikatsii.tsv,
блок publikatsii у підсумку texts і grep, колонки в Excel і erdr; для скороченої — кандидат повного тексту (той самий
суд, справа, дата, форма й найбільша схожість резолютивної частини; лише для звірки, записи не об'єднуються); grep
--invert не включає скорочені й невстановлені тексти в «фрагмента немає» (<out>.docs.neperevireni.tsv). № 17 — рік у
номері ЄРДР 2012–2039 і не пізніше року ухвалення акта (вираз пропускав 2010–2011); сторонній контекст («рахунок»,
«договір») — відкинуте число з причиною; erdr --in: колонка zviazok — номер провадження акта / згадка іншого
провадження / число без контексту, spilni_za_nomeramy_provadzhennia; описка заміною цифри позначається, текст не
виправляється; покажчик ЄРДР — пари з недопустимим роком відкидаються під час пошуку. № 19 — zatrymka: місце лише
групам із ≥ --min-dok документів (і шуканому судді), за медіаною, однакова медіана — однакове місце (p90 лише
впорядковує рядки); джерела вибірки суду — у підсумку й аркуші «Джерела». № 20 — показник названо «дні від ухвалення
до надходження» (zatrymka і загальний Excel); вилучені документи, місяці з неповними даними (пізні надходження),
аркуш «За видом і формою» — у попередженнях і Excel.
Версія 4.5.1 (20.12.2026; аудит ЄДРСР № 18): erdr без --in — документи покажчика без адреси
тексту, не вилучені з доступу (erdr_indeks.py 1.4.0: tekst = -3, bez_adresy), — окремим попередженням; у межах перевірки
— vylucheno і bez_adresy_tekstu (для старих описів — «невідомо»). Версія 4.5.0 (20.12.2026; незалежний аудит ЄДРСР, раунд 1, третя черга, № 12, 10, 9):
№ 12 — маніфест текстів <тека>/_manifest.json: TXT, RTF і проміжний PDF використовуються повторно лише за того самого
відбитка документа (doc_url, status, дати надходження й оприлюднення) і SHA-256 файлів; TXT без запису в маніфесті
(зокрема створені до 4.5.0) texts завантажує заново, а grep, erdr --in і report їх не читають (попередження); нову
версію документа, якої не вдалося завантажити, — з теки прибрано (стара редакція не видається за нову); застарілий RTF
не стає джерелом PDF; запис — через тимчасовий файл і заміну (TXT, RTF, PDF, XLSX); all прибирає результати
попереднього запуску з тією самою назвою до початку (нульова вибірка не лишає старих XLSX і PDF); erdr не лишає
.opysky.tsv і .imovirni.tsv попереднього запуску, grep — копії джерел; report — manifest_zapusku в підсумку (вхід і
створені файли з SHA-256). № 10 — ключ справи версії 2 (KLIUCH_VERSIIA): усі види тире → «-», м'який перенос
прибирається; Python і SQL однакові; частини індексу з ключем 1 читаються за шардами обох ключів (попередження);
обрізання варіантів літер-двійників — попередження; «справи» в Excel і erdr об'єднуються за ключем лише без
суперечливих суфіксів і видів судочинства (obiednaty_spravy), колонка «Написання номера в реєстрі»; покажчик ЄРДР — ключ
з cause_num. № 9 — erdr без --in: межі «зміни після збору» (vidbytky_vid, звірка вмісту), попередження для релізу без
відбитків. Версія 4.4.0 (20.12.2026; незалежний аудит ЄДРСР, раунд 1, друга черга, № 7): ПІБ судді
зіставляються з рівнем — точний, скорочений (повне ПІБ проти ініціалів), неповний (лише прізвище чи частина ініціалів:
«Вовк С.» на запит «Вовк С. В.»); суперечливі ініціали не збігаються, зокрема «Вовк СА» (ініціали великими без крапок
раніше читалися як слово й давали збіг з «Вовк С. В.»). meta і nove: неповні збіги — кандидати з попередженням і
полем zbig у suddia_zapysy підсумку; nove — контроль тезок, як у meta. zatrymka: у показники судді — лише точні й
скорочені збіги; групи суддів — запис у групі, лише якщо збігається з кожним її членом (раніше — з першим); за
неповного збігу чи неоднозначної групи місце в рейтингу не обчислюється (поля identyfikatsiia, nepovni_zapysy_pib).
Версія 4.3.0 (20.12.2026; незалежний аудит ЄДРСР, раунд 1, перша черга): у <out>.pidsumok.json —
блок mezhi_perevirky (що запитано, що перевірено, чого не підтверджено і чому; № 5, 6, 13, 25); nove — київські дати,
--dniv N = N дат сьогодні включно, --vid РРРР-ММ-ДД, дні після останньої дати оприлюднення в даних — «не підтверджено»
(поле nastupnyi_vid для моніторингу), раніші за вікно індексу — з річних архівів (№ 6); відсутній в описі частини файл
індексу, не позначений порожньою групою, — збій, а не порожній результат (№ 5); попередження збирача частини індексу
переносяться в попередження запуску (№ 13); doc --id розпізнає ?reg_numb=<id> і не бере довільних чисел з невідомих адрес,
нерозпізнані елементи називає, номер у прогалині між роками шукає в сусідніх роках (№ 11); час версії з зоною ISO
враховується, кеш архіву порталу — за версією самого ресурсу (№ 14); --dzherelo indeks — без неявного переходу на річні
архіви, --local — без мережі (№ 15); покажчик ЄРДР старої схеми — «скільки 404, невідомо», perevireno окремо від zibrano,
пояснення нульового результату (№ 18); збої texts, документи без тексту в grep і втрати PDF — у попередження й підсумок,
непридатний підсумок не пропускається мовчки (№ 25). Версія 4.2.1 (19.12.2026): erdr без --in — попередження про документи покажчика без тексту
(файлу немає на сервері реєстру — 404, і не завантажені). Версія 4.2.0 (19.12.2026): erdr без --in — пошук у покажчику ЄРДР (erdr_indeks.py; релізи e-…
у edrsr-indeks, опис — erdr_meta.json; EDRSR_ERDR — інша адреса чи локальна тека): --nomer (номери ЄРДР) і --case
(номери ЄРДР у документах справи → усі пов'язані документи); колонка pozytsiia (частина тексту першого входження);
описки на одну цифру, що можуть бути шуканим номером, — окремо в <out>.imovirni.tsv; покажчик охоплює лише суди,
роки й вид, названі в erdr_meta.json (виводиться попередженням). Версія 4.1.5 (19.12.2026): erdr — справи рахуються за ключем справи («752/16875/24» і
«752/16875/24-к» — одна справа); номери, що об'єднують понад 10 справ вибірки (масові провадження), позначаються
колонкою masovyi і йдуть у виводі після решти, --maks-sprav N прибирає з виводу номери з понад N справ; описки на одну
цифру (16 чи 18 цифр) отримують імовірний 17-значний номер з того самого документа чи справи (колонки imovirnyi,
imovirnyi_z в <out>.opysky.tsv; до зв'язків не включаються) — за пілотом покажчика ЄРДР 19.12.2026. Версія 4.1.4 (14.12.2026): номер набору нового року на сайті ДСА — з каталогу ДСА, а якщо
каталог не відповів чи набору там немає — з назви набору на data.gov.ua («…-za-2027-rik_<N>»; каталог без заголовка
Referer відповідає «error code: lmlkhg»); архів порталу — найновіший zip-ресурс року за last_modified, а не перший у
переліку; VERSION = 4.1.4 (у 4.1.3 лишалося 4.1.2). Версія 4.1.3 (13.12.2026): номер справи в --case (meta, all, nove) шукається з усіма
варіантами літер-двійників кирилиці й латиниці («990SCGC/20/24» знаходить записане в реєстрі «990SСGС/20/24» — у
номерах Великої Палати ВС з літерами SCGC «С» — кирилична: 674 документи 2024–2026 рр., латинський запит їх не знаходив);
до 64 варіантів на номер, понад — вихідний, усі латинські й усі кириличні; документи, знайдені за іншим написанням,
називаються. Версія 4.1.2 (13.12.2026): для документів з doc_id до 23,9 млн посилання — пошук сайту за
реєстраційним номером https://reyestr.court.gov.ua/?reg_numb=<doc_id> (номер у заголовку сторінки сайту = doc_id, зміщено
лише адресу сторінки). Версія 4.1.1 (13.12.2026): попередження про тезок і тоді, коли записи ПІБ, що збіглися,
мають різні ініціали (раніше — лише різні повні ПІБ); для документів з doc_id до 23,9 млн (≈ до кінця травня 2012 р.)
посилання на reyestr.court.gov.ua не формується — сайт за цим номером показує інше рішення (в Excel — посилання на текст),
а doc --id попереджає про таке посилання; HTML-тексти давніх рішень — без стилів і скриптів, повні не позначаються
неповними; doc --id розпізнає короткі номери й нові адреси сайту з хвостом «-<код>». Версія 4.1 (12.12.2026): команда zatrymka — затримка надсилання до реєстру по судді на тлі
суду (медіана, p90, максимум, частка понад поріг, рейтинг суддів, помісячно, топ документів); команда erdr — номери
ЄРДР у текстах вибірки і справи зі спільним номером (описки — окремим файлом); meta/all --case-file — номери справ з
файла (TSV/CSV з колонкою case_number чи cause_num, напр. вивід protokoly_poshuk.py, або список).
Версія 4.0 (12.12.2026): індекс метаданих edrsr-indeks (GitHub Releases; збирає edrsr_indeks.py) —
meta --case / --court / --court-name, doc --id і нова команда nove (документи, оприлюднені за останні N днів) беруть
лише потрібні файли індексу замість річних архівів; роки, яких немає в індексі, і --svizhe для поточних років — з
річних архівів, як раніше; --dzherelo indeks — лише індекс; попередження, якщо поточна частина старша за 2 доби.
Версія 3.11 (12.12.2026): для --case рік можна не задавати — роки беруться від року в номері
справи до поточного; doc --id іде одразу в рік за межами doc_id (вшиті + обчислені при побудові року); архіви кількох
років завантажуються паралельно (до 3, побудова — по одному); версія архіву в джерелі перевіряється не частіше ніж раз на
6 год у межах середовища (--svizhe — перевірити зараз); ключ справи однаковий у SQL і Python для всіх пробільних символів
Unicode (раніше 211 номерів із нерозривним пробілом не знаходились); вилучені документи (status 0) рахуються й
називаються; Excel — справжні дати, затримка надсилання, дата оприлюднення, аркуш «Справи», позначка неповного тексту;
перевірка складу колонок архіву; підсумок <out>.pidsumok.json; працює й на Windows (замок року без fcntl).
Версія 3.10 (06.12.2026): річний архів перед розпакуванням перевіряється — шляхи,
символічні посилання, кількість файлів, обсяг (до 40 ГБ), коефіцієнт стиснення, вільне місце (зовнішній аудит).
Версія 3.9 (01.12.2026): кеш ~/.cache/edrsr безпечний для одночасних запусків (кілька вибірок,
карток справи чи чатів в одному середовищі): підготовка теки року (завантаження архіву, розпаковування, parquet) іде під
файловим замком x<рік>.lock, після замка кеш перевіряється ще раз, тож архів завантажує лише один процес, а інші беруть
готовий; тимчасові архів і тека мають унікальні назви (.<pid>), стара тека року замінюється атомарно; індекс префіксів
записується через тимчасовий файл. Раніше паралельні запуски спільно писали в x<рік>.new і edrsr_data_<рік>.zip і падали
з FileNotFoundError. Версія 3.8 (01.12.2026): скрипт більше не встановлює пакети сам — за відсутності пакета
зупиняється й називає команду встановлення (залежності ставляться явним окремим кроком, див. README). Версія 3.7 (28.11.2026): чесний User-Agent «edrsr.py/<версія> (+github)» замість імітації
браузера; сертифікати — лише зі стандартних SSL_CERT_FILE / REQUESTS_CA_BUNDLE (службові файли середовища напряму не
читаються); повідомлення про домен, заблокований проксі, — «не обходити, повідомити користувачу». Версія 3.6 (27.11.2026): у режимі --dzherelo auto архів кожного року береться зі свіжішого з двох
джерел — сайту ДСА або data.gov.ua (портал — лише якщо його архів новіший за архів ДСА більш ніж на 12 год, бо зазвичай
він віддзеркалює ДСА з запізненням; одна додаткова перевірка метаданих порталу на рік). Версія 3.5.1 (27.11.2026): команда check перевіряє спершу сайт ДСА (основне джерело архівів), потім
data.gov.ua (резерв) і за недоступності ДСА попереджає, що архіви порталу можуть бути застарілими. Версія 3.5 (27.11.2026): основне джерело архівів — сайт ДСА, data.gov.ua — резерв (портал після
збою 19.11.2026 відповідає, але віддає edrsr_data_2026.zip від 15.11.2026, а ДСА оновлює архів щодня). Версія 3.4 (26.11.2026): значення фільтрів у SQL екрануються — апостроф у --judge-like
(«Дем'ян»), --case, --kind, --form, --cat, --instance, --code, --prefix більше не дає помилки SQL; річні архіви
об'єднуються за назвами колонок (UNION ALL BY NAME), а не за їх порядком — інший порядок чи склад колонок у старих
архівах не зсуне значення між полями.
3.3 (26.11.2026): суд знаходиться і за назвою до перейменування за Законом № 4273-IX
(«Малиновський районний суд міста Одеси» → «Хаджибейський…»: у довідниках усіх річних архівів лишилися тільки нинішні
назви); у назві суду «м.» і «міста» та різні апострофи рівнозначні (--court-name і courts --name).
3.2 (25.11.2026): у номері справи відкидається лише літерний суфікс (-к, -ц, -а…), а не все
після останнього дефіса («10/б-711» більше не збігається з «10/б-743»); дати --from/--to — РРРР-ММ-ДД або ДД.ММ.РРРР,
інший формат — помилка (раніше мовчки 0 документів); grep завжди перезаписує <out>.docs.tsv; попередження, якщо той
самий запис ПІБ судді знайдено в кількох судах; назва суду шукається в довіднику найновішого року.
3.1 (20.11.2026): резервне джерело архівів — сайт ДСА court.gov.ua/opendata.

Команди:
  check   — перевірити, чи доступні з цього середовища портал data.gov.ua, сайт ДСА і сервер текстів od.reyestr.court.gov.ua
  courts  — знайти код суду ЄДРСР за назвою, кодом або префіксом номера справи (напр. 640 → ОАСК)
  meta    — відбір метаданих (суд, суддя в будь-якому записі ПІБ, вид, форма, інстанція, категорія, справа, дати) → TSV
  doc     — рішення за doc_id або посиланням reyestr.court.gov.ua/Review/<id> → TSV
  nove    — документи, оприлюднені за останні N днів (--dniv), з фільтрами справи, суду, судді → TSV (моніторинг)
  zatrymka — дні від ухвалення до надходження до реєстру: суддя на тлі суду → XLSX і TSV
  erdr    — номери ЄРДР у завантажених текстах і справи вибірки зі спільним номером → TSV
  texts   — паралельне завантаження RTF за TSV і перетворення в TXT
  grep    — пошук за регулярним виразом у завантажених текстах → TSV збігів з фрагментами (+ відфільтрований TSV)
  report  — реєстр Excel і зведений PDF (із закладками) за TSV
  all     — meta → texts → report однією командою

Приклади:
  python3 edrsr.py check
  python3 edrsr.py courts --name "Печерський"
  python3 edrsr.py meta --years 2020-2026 --case "757/28368/24-к" --out sprava.tsv
  python3 edrsr.py meta --years 2025-2026 --court-name "Печерський районний" --judge "Вовк Сергій Володимирович" \\
      --kind 2 --form 5 --from 2025-01-01 --to 2026-10-31 --out vovk.tsv
  python3 edrsr.py doc --id https://reyestr.court.gov.ua/Review/133055529 --out doc.tsv
  python3 edrsr.py texts --in vovk.tsv --dir texts --keep-rtf
  python3 edrsr.py grep --in vovk.tsv --dir texts --pattern "скарг\\w* на постанову" --out hits.tsv
  python3 edrsr.py report --in hits.tsv.docs.tsv --dir texts --xlsx reiestr.xlsx --pdf rishennia.pdf
  python3 edrsr.py all --years 2025-2026 --case "761/7012/25" --name sprava_761_7012_25
  python3 edrsr.py zatrymka --years 2025-2026 --court 2606 --judge "Вовк С.В." --from 2025-01-01 --out vovk_zatrymka
  python3 edrsr.py erdr --in vovk.tsv --dir texts --out erdr.tsv
  python3 edrsr.py meta --case-file kolehiia.tsv --court 4874 --years 2025-2026 --out kolehiia_rishennia.tsv

Важливо:
  * Річні архіви групуються за роком НАДХОДЖЕННЯ до реєстру (receipt_date), а не ухвалення: --years має охоплювати
    роки від відкриття провадження до поточного (рішення кінця грудня потрапляють у наступний рік).
  * Код суду ЄДРСР (court_code, 4 знаки, напр. 2606) ≠ префікс номера справи (3 знаки, напр. 757). Команда courts показує обидва.
  * Джерело й дату даних за кожен рік скрипт пише у <out>.dzherela.txt.
  * Джерело архівів: типово (--dzherelo auto) — свіжіший із двох: сайт ДСА (основне, оновлюється щодня) або data.gov.ua
    (ті самі набори того самого розпорядника), якщо архів порталу новіший за архів ДСА більш ніж на 12 год чи ДСА не
    відповідає; після збою 19.11.2026 портал може віддавати застарілі архіви. --dzherelo dsa — лише ДСА; --dzherelo portal — лише портал. Архіви edrsr_data_РРРР.zip
    можна також покласти в теку і передати --local <тека>.
Залежності (ставляться окремим кроком, див. README): duckdb, striprtf, openpyxl, pypdf; для PDF — LibreOffice (soffice).
"""
import argparse, collections, contextlib, csv, json, os, re, shutil, subprocess, sys, threading, time, urllib.request, urllib.parse, ssl, zipfile, glob
from concurrent.futures import ThreadPoolExecutor
try:                      # 3.11: Windows (ПК) — замок через msvcrt
    import fcntl
except ImportError:
    fcntl = None
    import msvcrt

VERSION = '4.8.3'
AUTHOR = "В'ячеслав Плескач"
UA = f'edrsr.py/{VERSION} (+https://github.com/viacheslavpleskach-cpu/edrsr-tool)'  # чесний User-Agent, без імітації браузера
SVIZHIST_H = 12  # на скільки годин архів data.gov.ua має бути новішим за архів ДСА, щоб брати його (режим auto)
# Ідентифікатори наборів «Єдиний державний реєстр судових рішень за РРРР рік» на data.gov.ua (перевірено 05.11.2026).
PORTAL = {2006: 'a0c5d4c8-ae68-48b0-87c2-e4548b7774d4', 2007: 'dedce089-cf4b-4adf-97dc-1c5152080d05', 2008: '5d93b552-2049-43c2-b9a4-32e54653c7e6',
          2009: 'dc344166-85f7-4278-bae3-e33331c58029', 2010: '2fd047e6-35ff-4bf1-88f7-99b5261a9e7f', 2011: '7e9ea7cc-fec1-45d7-8ebe-c0f3d3e406a6',
          2012: 'e3c22d72-6827-4ad6-888d-5da637f91dd1', 2013: '3bc24b95-1f9e-41d6-bffa-c57088474e4a', 2014: 'e5c3c05a-61f5-4422-a41b-82dff1f71856',
          2015: '3951f2eb-a35b-4b35-a305-7afe471a9bca', 2016: '66169489-8877-48ae-a061-9eb91852876b', 2017: 'a7a72086-8b58-478d-b84b-eaa27d06ae9f',
          2018: 'd2c2af31-cc4e-4a85-9f35-be4dba2354c2', 2019: '1c13f2f1-8bc4-41d4-81dc-ea4527fa73de', 2020: '83f1292d-43c9-43b8-8f89-aa2f3d14fd3a',
          2021: 'bcffb3ae-8e4f-4443-8058-d525257ab69e', 2022: '42c195b3-b915-4000-934a-7741825d1812', 2023: 'e0f2c66a-f773-442e-afcd-569be6a36c82',
          2024: '1a6b5c08-0879-4387-8878-ac0027494274', 2025: '2a95ae17-ed46-42ae-ad66-dd9b7a727bb7', 2026: '16ab7f06-7414-405f-8354-0a492475272d'}
API = os.environ.get('EDRSR_PORTAL_API', 'https://data.gov.ua/api/3/action/')
# Сторінки наборів «Єдиний державний реєстр судових рішень за РРРР рік» на сайті ДСА: https://dsa.court.gov.ua/dsa/inshe/oddata/<N>/
# (перевірено 20.11.2026; для 2022–2026 ідентифікатори наборів збігаються з PORTAL). Дублікати 2018–2019 (404, 405, 407, 416)
# не оновлюються з 26.06.2026 — не використовувати. Набору 2025 (879) немає в пошуковому каталозі ДСА, тому номери вшито.
DSA = {2006: 11, 2007: 12, 2008: 13, 2009: 29, 2010: 24, 2011: 25, 2012: 26, 2013: 30, 2014: 31, 2015: 32, 2016: 33,
       2017: 34, 2018: 160, 2019: 350, 2020: 541, 2021: 680, 2022: 763, 2023: 826, 2024: 829, 2025: 879, 2026: 7636}
DSA_HOST = os.environ.get('EDRSR_DSA_HOST', 'https://dsa.court.gov.ua')
SOURCE = 'auto'          # auto | portal | dsa (--dzherelo)
PORTAL_DOWN = None       # причина, якщо портал уже не відповів у цьому запуску (щоб не чекати на кожен рік)
TEXT_HOST = 'https://od.reyestr.court.gov.ua/'
CACHE = os.environ.get('EDRSR_CACHE', os.path.expanduser('~/.cache/edrsr'))
DICTS = ('courts.csv', 'judgment_forms.csv', 'justice_kinds.csv', 'cause_categories.csv', 'regions.csv', 'instances.csv')
# 3.11: колонки documents.csv — обов'язкові й відомі (інша колонка чи відсутність обов'язкової — попередження)
KOLONKY = ('doc_id', 'court_code', 'judgment_code', 'justice_kind', 'category_code', 'cause_num', 'adjudication_date',
           'receipt_date', 'judge', 'doc_url', 'status')
KOLONKY_NEOBOV = ('date_publ',)
# 3.11: межі doc_id за роками надходження (архіви ДСА / data.gov.ua, 12.12.2026). З 2017 року doc_id іде підряд і роки не
# перетинаються; у 2006–2009 і 2015–2016 межі перетинаються — тоді перевіряються всі роки-кандидати.
# Останній відомий рік відкритий угору. Доповнюються межами, обчисленими при побудові року (CACHE/x<рік>/.mezhi.json).
DOC_MEZHI = {2006: (2, 1472696), 2007: (39579, 6423999), 2008: (1116281, 6423986), 2009: (2379582, 9023033),
             2010: (7229666, 13291600), 2011: (13291601, 20455766), 2012: (20455767, 28317123),
             2013: (28317124, 36474264), 2014: (36474265, 42199993), 2015: (42199994, 63503606),
             2016: (50068883, 63872042), 2017: (63872046, 71349133), 2018: (71349134, 78923346),
             2019: (78923347, 86739908), 2020: (86739916, 93965494), 2021: (93965495, 102383483),
             2022: (102383484, 108213179), 2023: (108213180, 116061849), 2024: (116061850, 124175904),
             2025: (124175905, 133050995), 2026: (133050996, 142295374)}
PEREVIRKA_H = 6          # 3.11: як часто (год) перевіряти версію архіву в джерелі, якщо рік уже в кеші
SVIZHE = False           # --svizhe: перевірити джерело зараз
ZAVANTAZH_PARALEL = 3    # 3.11: скільки архівів завантажувати одночасно
BUILD_SEM = threading.Semaphore(1)   # побудова parquet — по одному року (пам'ять)
UVAGA = []               # 3.11: попередження запуску → журнал і <out>.pidsumok.json
_uv_lock = threading.Lock()


def uvaga(msg):
    with _uv_lock:
        if msg not in UVAGA:
            UVAGA.append(msg)
    log('УВАГА: ' + msg)


# 4.3.0 (аудит ЄДРСР, раунд 1, № 5, 6, 13, 25): межі перевірки — машинозчитувано в <out>.pidsumok.json
# («mezhi_perevirky»): що запитано, що фактично перевірено, чого не підтверджено і чому. Порожній список попереджень
# не означає повної перевірки — повноту показує саме цей блок.
MEZHI = {}


def mezha(kliuch, znachennia, dodaty=False):
    with _uv_lock:
        if dodaty:
            v = MEZHI.setdefault(kliuch, [])
            if znachennia not in v:
                v.append(znachennia)
        else:
            MEZHI[kliuch] = znachennia


def strogyi():
    """--dzherelo indeks: лише індекс, без неявного переходу на річні архіви чи мережу (№ 15)."""
    return SOURCE == 'indeks'


def ix_zbii(ch, e, naslidok='ці роки з річних архівів'):
    """Збій частини індексу: у строгому режимі — зупинка з причиною; в auto — попередження і межа перевірки."""
    msg = f"індекс ({ch['chastyna']}) не придатний для запиту: {str(e)[:160]}"
    if strogyi():
        sys.exit('--dzherelo indeks: ' + msg + ' — перевірку зупинено (без --dzherelo indeks скрипт візьме річні архіви)')
    uvaga(f'{msg} — {naslidok}')
    mezha('zmina_dzherela', f"{ch['chastyna']}: {str(e)[:120]} → {naslidok}", dodaty=True)


def sq(v):
    """Рядковий літерал SQL з екрануванням апострофа (3.4)."""
    return "'" + str(v).replace("'", "''") + "'"


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def need(mod, pkg=None):
    try:
        return __import__(mod)
    except ImportError:
        sys.exit(f'Немає пакета «{pkg or mod}». Встановіть залежності окремою командою:\n'
                 f'  python3 -m pip install -q --break-system-packages duckdb striprtf openpyxl pypdf')


def this_year():
    return kyiv_now().year                   # 4.8.1: рік за Києвом, а не за годинником сервера


def parse_years(s):
    y1, _, y2 = s.partition('-')
    try:
        ys = list(range(int(y1), int(y2 or y1) + 1))
    except ValueError:
        ys = []
    if not ys:
        sys.exit(f'--years «{s}»: потрібно рік або проміжок за зростанням, напр. 2025 або 2023-2026.')
    return ys


def iso_date(s, name):
    """РРРР-ММ-ДД або ДД.ММ.РРРР → РРРР-ММ-ДД (дати в архіві порівнюються як рядки)."""
    import datetime as dt
    for f in ('%Y-%m-%d', '%d.%m.%Y'):
        try:
            return dt.datetime.strptime(s.strip(), f).date().isoformat()
        except ValueError:
            pass
    sys.exit(f'{name}: не розпізнано дату «{s}» (потрібно РРРР-ММ-ДД або ДД.ММ.РРРР).')


def ssl_ctx():
    # Лише стандартні змінні середовища; службові файли середовища виконання не читаємо напряму.
    for p in (os.environ.get('SSL_CERT_FILE'), os.environ.get('REQUESTS_CA_BUNDLE')):
        if p and os.path.exists(p):
            return ssl.create_default_context(cafile=p)
    return None


def http_get(url, timeout=60):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=timeout, context=ssl_ctx()).read()


# ---------------------------------------------------------------- check
def probe(url, timeout=25):
    t = time.time()
    try:
        http_get(url, timeout)
        return True, f'{time.time() - t:.1f} с'
    except urllib.error.HTTPError as e:
        if e.code in (403, 405, 407) and 'proxy' in str(e.headers).lower():
            return False, f'HTTP {e.code} від проксі середовища — домен не дозволено; не обходити, повідомити користувачу'
        # 403/429 від самого сайту (напр. захист Cloudflare під час збою data.gov.ua) — теж недоступність
        return (e.code in (400, 404)), f'HTTP {e.code}' + (' — сайт відмовляє в доступі' if e.code in (401, 403, 429) else '')
    except Exception as e:
        return False, str(e)[:120]


def cmd_check(a):
    tests = [('Сайт ДСА court.gov.ua (основне джерело архівів)', f'{DSA_HOST}/open_data_json.php?json={DSA[max(DSA)]}'),
             ('Портал data.gov.ua (резервне джерело архівів)', API + 'package_show?id=' + PORTAL[max(PORTAL)]),
             ('Сервер текстів od.reyestr.court.gov.ua (RTF)', TEXT_HOST)]
    ok_all, res = True, []
    for name, url in tests:
        ok, info = probe(url)
        ok_all &= ok
        res.append(ok)
        log(f'{"OK " if ok else "НЕМАЄ"}  {name}: {info}')
    if not tests or ok_all:
        log('Усе доступно: можна працювати.')
        return
    if res[0] and res[2]:
        log('\nПортал data.gov.ua недоступний, але сайт ДСА (основне джерело) працює — можна працювати.')
        return
    if res[1] and res[2]:
        log('\nСайт ДСА недоступний: архіви братимуться з data.gov.ua автоматично — можна працювати, але архіви порталу\n'
            'можуть бути застарілими (дату кожного року див. у <out>.dzherela.txt).')
        return
    log('\nЩо робити, якщо щось недоступно:\n'
        '  * сайт ДСА і data.gov.ua обидва недоступні → вибірка неможлива без архівів. Варіанти: (1) дозволити домени court.gov.ua,\n'
        '    dsa.court.gov.ua, data.gov.ua і od.reyestr.court.gov.ua у мережевих налаштуваннях виконання коду; (2) завантажити\n'
        '    edrsr_data_РРРР.zip із сайту ДСА чи data.gov.ua вручну, прикріпити в чат і запускати з --local <тека>; (3) для кількох рішень — відкрити\n'
        '    reyestr.court.gov.ua у браузері користувача (Claude in Chrome).\n'
        '  * Заблоковано лише od.reyestr → метадані працюють, а тексти — тільки через браузер або вручну.')
    sys.exit(2)


# ---------------------------------------------------------------- архіви
def portal_pkg(year, quick=False):
    """quick — одна спроба без 15 с очікування (коли портал лише звіряється з ДСА)."""
    def get(u):
        for att in range(1 if quick else 2):
            try:
                return json.loads(http_get(u, 60))['result']
            except Exception:
                if att == 0:
                    time.sleep(15)
        raise IOError('data.gov.ua не відповідає')
    if year in PORTAL:
        return get(API + 'package_show?id=' + PORTAL[year])
    q = urllib.parse.quote(f'Єдиний державний реєстр судових рішень за {year} рік')
    for p in sorted(get(API + f'package_search?q={q}&rows=20')['results'], key=lambda p: p['metadata_modified'], reverse=True):
        if any(r['name'] == f'edrsr_data_{year}.zip' for r in p['resources']):
            return p
    raise LookupError(f'На data.gov.ua не знайдено набору ЄДРСР за {year} рік')


def dsa_page_no(year):
    """Номер сторінки набору на сайті ДСА: вшитий, з каталогу ДСА або з назви набору на data.gov.ua (для нових років).

    4.1.4: каталог https://dsa.court.gov.ua/opendata_data.php відповідає лише із заголовком Referer сторінки каталогу
    (без нього — «error code: lmlkhg»); запасний шлях — набори ДСА, віддзеркалені на портал, мають у назві номер
    сторінки ДСА («…-za-2026-rik_7636»).
    """
    if year in DSA:
        return DSA[year]
    pomylka = None
    try:
        data = urllib.parse.urlencode({'sEcho': 1, 'iColumns': 4, 'iDisplayStart': 0, 'iDisplayLength': 1000, 'iSortCol_0': 3,
                                       'sSortDir_0': 'desc', 'q_ver': 'arbitr', 'date': '~', 'sSearch': '', 'court': ''}).encode()
        req = urllib.request.Request(DSA_HOST + '/opendata_data.php', data=data, headers={
            'User-Agent': UA, 'X-Requested-With': 'XMLHttpRequest',
            'Referer': DSA_HOST + '/dsa/inshe/oddata/', 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'})
        rows = json.loads(urllib.request.urlopen(req, timeout=120, context=ssl_ctx()).read())['aaData']
        hits = [int(m.group(1)) for r in rows if re.match(rf'Єдиний державний реєстр судових рішень за {year} рік\.', r[0])
                for m in [re.search(r'oddata/(\d+)', r[4])] if m]
        if hits:
            return max(hits)
    except Exception as e:
        pomylka = str(e)[:100]
    try:  # запасний шлях: номер сторінки ДСА в назві набору на порталі
        m = re.search(r'_(\d+)$', portal_pkg(year, quick=True).get('name') or '')
        if m:
            return int(m.group(1))
    except Exception:
        pass
    raise LookupError(f'На сайті ДСА не знайдено набору ЄДРСР за {year} рік (каталог: {DSA_HOST}/dsa/inshe/oddata/'
                      + (f'; каталог не відповів: {pomylka}' if pomylka else '') + ')')


def utc_ts(s):
    """Час версії → секунди UTC: HTTP-дата (Last-Modified ДСА) або ISO (data.gov.ua; без зони — UTC); None, якщо не
    розібрано. 4.3.0 (аудит № 14): зсув зони в ISO враховується (раніше «15:00+02:00» читалося як 15:00 UTC)."""
    import email.utils, datetime as _dt
    if not s:
        return None
    try:
        if s[:4].isdigit():
            t = s.strip().replace('Z', '+00:00').replace(' ', 'T', 1)
            d = _dt.datetime.fromisoformat(t)
            if d.tzinfo is None:
                d = d.replace(tzinfo=_dt.timezone.utc)
            return d.timestamp()
        return email.utils.parsedate_to_datetime(s).timestamp()
    except Exception:
        return None


def kyiv(ts):
    return time.strftime('%d.%m.%Y %H:%M', time.localtime(ts)) if ts else '?'


def dsa_resource(year):
    """→ (URL архіву, позначка версії, дата оновлення ДД.ММ.РРРР, номер набору, час версії UTC) з паспорта набору ДСА і заголовків файлу."""
    n = dsa_page_no(year)
    pas = json.loads(http_get(f'{DSA_HOST}/open_data_json.php?json={n}', 60))
    files = {k: v for f in pas.get('Файли', []) for k, v in f.items()}
    url = files.get(f'edrsr_data_{year}.zip') or next((v for k, v in files.items() if k.endswith('.zip')), None)
    if not url:
        raise LookupError(f'У паспорті набору ДСА {n} немає архіву за {year} рік')
    h = urllib.request.urlopen(urllib.request.Request(url, method='HEAD', headers={'User-Agent': UA}),
                               timeout=60, context=ssl_ctx()).headers
    size = int(h.get('Content-Length') or 0)
    if size < 100000:
        raise IOError(f'архів ДСА за {year} рік порожній або битий ({size} байт): {url}')
    import email.utils
    lm = h.get('Last-Modified', '')
    try:
        day = time.strftime('%d.%m.%Y', time.localtime(email.utils.parsedate_to_datetime(lm).timestamp()))
    except Exception:
        day = '?'
    return url, f'dsa:{n}:{lm}:{h.get("ETag", "")}:{size}', day, n, utc_ts(lm)


def download(url, z, year, where):
    log(f'[{year}] завантаження з {where}')
    t = time.time()
    subprocess.run(['curl', '-sS', '-L', '-f', '--retry', '3', '-m', '1800', '-o', z, url], check=True)
    if not zipfile.is_zipfile(z):
        raise IOError(f'завантажений файл не є ZIP ({os.path.getsize(z)} байт)')
    log(f'[{year}] завантажено за {time.time() - t:.0f} с')


@contextlib.contextmanager
def year_lock(year):
    """3.9: файловий замок на теку року в кеші — одночасні запуски чекають, а не готують теку разом.
    Замок знімає система і після аварійного завершення процесу."""
    os.makedirs(CACHE, exist_ok=True)
    with _thread_lock(year), open(os.path.join(CACHE, f'x{year}.lock'), 'a+') as lf:
        if fcntl:
            try:
                fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                log(f'[{year}] чекаю: теку року в кеші готує інший процес…')
                fcntl.flock(lf, fcntl.LOCK_EX)
        else:                                   # Windows: замок на перший байт файла
            lf.seek(0)
            chekaiu = False
            while True:
                try:
                    msvcrt.locking(lf.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if not chekaiu:
                        log(f'[{year}] чекаю: теку року в кеші готує інший процес…')
                        chekaiu = True
                    time.sleep(2)
        try:
            yield
        finally:
            if fcntl:
                fcntl.flock(lf, fcntl.LOCK_UN)
            else:
                lf.seek(0)
                msvcrt.locking(lf.fileno(), msvcrt.LK_UNLCK, 1)


_th_locks, _th_guard = {}, threading.Lock()


@contextlib.contextmanager
def _thread_lock(year):
    """Замок між потоками одного процесу (паралельне завантаження років): flock між потоками не діє."""
    with _th_guard:
        lk = _th_locks.setdefault(year, threading.Lock())
    with lk:
        yield


ROZMIRY = '.rozmiry.json'      # 4.8.2: назви й розміри файлів теки року, записані після побудови


def cached_stamp(d):
    """Версія року в кеші; '' — року немає або його файли порожні чи обрізані (втрата живлення: fsync не викликається) — тоді
    рік готується знову. До 4.8.2 кожна команда з таким роком падала, доки кеш не вилучали вручну."""
    st, pq = os.path.join(d, '.stamp'), os.path.join(d, 'documents.parquet')
    if not (os.path.exists(st) and os.path.exists(pq)):
        return ''
    try:
        with open(os.path.join(d, ROZMIRY), encoding='utf-8') as f:
            rozmiry = json.load(f)
        tsilyi = all(os.path.getsize(os.path.join(d, n)) == r for n, r in rozmiry.items())
    except FileNotFoundError as e:
        if os.path.basename(e.filename or '') != ROZMIRY:
            tsilyi = False                         # немає файла, названого в переліку
        else:                                      # тека, підготовлена до 4.8.2: лише ознаки цілого parquet
            with open(pq, 'rb') as f:
                f.seek(max(0, os.path.getsize(pq) - 4))
                tsilyi = f.read() == b'PAR1'
    except (OSError, ValueError, AttributeError):
        tsilyi = False
    if not tsilyi:
        uvaga(f'кеш року {os.path.basename(d)} пошкоджений (файл порожній чи обрізаний) — рік потрібно підготувати знову')
        return ''
    with open(st, encoding='utf-8') as f:
        return f.read()


def perevirka_arkhivu(zf, tmp, zpath):
    """3.10: перевірка річного архіву до розпакування — шляхи членів, символічні посилання, кількість файлів,
    обсяг, коефіцієнт стиснення і вільне місце (зовнішній аудит, № 22). Архіви офіційні, тож це запобіжник
    від пошкодженого чи підміненого файла, а не від звичайних даних: річний documents.csv займає кілька ГБ."""
    import stat
    chleny = [i for i in zf.infolist() if not i.is_dir()]
    if len(chleny) > 200:
        sys.exit(f'Архів {os.path.basename(zpath)}: {len(chleny)} файлів — це не річний набір ЄДРСР; не розпаковую')
    vsogo = 0
    for i in chleny:
        n = i.filename.replace('\\', '/')
        if n.startswith('/') or re.match(r'^[A-Za-z]:', n) or '..' in n.split('/'):
            sys.exit(f'Архів {os.path.basename(zpath)}: недопустимий шлях {i.filename!r}; не розпаковую')
        if stat.S_ISLNK(i.external_attr >> 16):
            sys.exit(f'Архів {os.path.basename(zpath)}: символічне посилання {i.filename!r}; не розпаковую')
        if i.file_size > 2**20 and i.compress_size and i.file_size / i.compress_size > 100:
            sys.exit(f'Архів {os.path.basename(zpath)}: підозрілий коефіцієнт стиснення у {i.filename!r}; не розпаковую')
        vsogo += i.file_size
    if vsogo > 40 * 2**30:
        sys.exit(f'Архів {os.path.basename(zpath)}: {vsogo / 2**30:.1f} ГБ після розпакування — більше за ліміт 40 ГБ')
    os.makedirs(os.path.dirname(tmp) or '.', exist_ok=True)
    vilno = shutil.disk_usage(os.path.dirname(tmp) or '.').free
    if vsogo > vilno - 2**30:
        sys.exit(f'Замало місця для архіву {os.path.basename(zpath)}: потрібно {vsogo / 2**30:.1f} ГБ, вільно {vilno / 2**30:.1f} ГБ')


def build_year(zpath, d, stamp, year):
    """Розпаковує архів, переводить documents.csv у parquet (швидкі повторні запити, менше місця) і видаляє CSV.
    Викликати лише під year_lock(year)."""
    duckdb = need('duckdb')
    tmp = f'{d}.new.{os.getpid()}'
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(zpath) as zf:
        perevirka_arkhivu(zf, tmp, zpath)
        zf.extractall(tmp)
    t = time.time()
    src = os.path.join(tmp, 'documents.csv')
    with BUILD_SEM:                               # 3.11: паралельно лише завантаження, перетворення — по одному року
        con = duckdb.connect()
        con.execute(f"SET memory_limit='{os.environ.get('EDRSR_MEMORY', '3GB')}'")
        con.execute(f"""COPY (SELECT * FROM read_csv('{src}', delim='\t', header=true, quote='"', all_varchar=true))
                        TO '{tmp}/documents.parquet' (FORMAT parquet, COMPRESSION zstd)""")
        P = f"read_parquet('{tmp}/documents.parquet')"
        cols = [r[0] for r in con.execute(f'DESCRIBE SELECT * FROM {P}').fetchall()]
        mezhi = con.execute(f'SELECT min(TRY_CAST(doc_id AS BIGINT)), max(TRY_CAST(doc_id AS BIGINT)), count(*) FROM {P}').fetchone()
        con.close()
    os.remove(src)
    # 3.11: склад колонок — попередження зберігається в теці року і показується в кожному запуску з цим роком
    brak = [c for c in KOLONKY if c not in cols]
    novi = [c for c in cols if c not in KOLONKY + KOLONKY_NEOBOV]
    uv = []
    if brak:
        uv.append(f'архів {year}: немає колонок {", ".join(brak)} — формат набору змінився, результати цього року ненадійні')
    if novi:
        uv.append(f'архів {year}: нові колонки {", ".join(novi)} (у вибірку не потрапляють) — формат набору змінився')
    if uv:
        open(os.path.join(tmp, '.uvaga'), 'w', encoding='utf-8').write('\n'.join(uv))
    json.dump({'min': mezhi[0], 'max': mezhi[1], 'n': mezhi[2], 'cols': cols}, open(os.path.join(tmp, '.mezhi.json'), 'w'))
    with open(os.path.join(tmp, '.stamp'), 'w', encoding='utf-8') as f:
        f.write(stamp)
    rozmiry = {n: os.path.getsize(os.path.join(tmp, n)) for n in sorted(os.listdir(tmp)) if os.path.isfile(os.path.join(tmp, n))}
    with open(os.path.join(tmp, ROZMIRY), 'w', encoding='utf-8') as f:
        json.dump(rozmiry, f, ensure_ascii=False)
    old = f'{d}.old.{os.getpid()}'
    if os.path.exists(d):
        os.replace(d, old)      # стару теку відсуваємо, нову ставимо одним перейменуванням
    os.replace(tmp, d)
    shutil.rmtree(old, ignore_errors=True)
    log(f'[{year}] підготовлено за {time.time() - t:.0f} с')


def year_cols(d):
    """Колонки documents.parquet року (з .mezhi.json або з самого файла)."""
    try:
        return json.load(open(os.path.join(d, '.mezhi.json')))['cols']
    except Exception:
        duckdb = need('duckdb')
        return [r[0] for r in duckdb.connect().execute(f"DESCRIBE SELECT * FROM read_parquet('{d}/documents.parquet')").fetchall()]


def year_uvaga(d):
    p = os.path.join(d, '.uvaga')
    if os.path.exists(p):
        for line in open(p, encoding='utf-8').read().splitlines():
            uvaga(line)


def _perevirka_path(d):
    return os.path.join(d, '.perevireno.json')


def zapysaty_perevirku(d, label):
    try:
        json.dump({'label': label, 'ts': time.time(), 'dzherelo': SOURCE, 'stamp': cached_stamp(d)},
                  open(_perevirka_path(d), 'w', encoding='utf-8'), ensure_ascii=False)
    except OSError:
        pass


def nedavno_pereviryty(d):
    """3.11: якщо версію року в джерелі перевіряли менш ніж PEREVIRKA_H год тому (і кеш той самий) — опис джерела, інакше None."""
    if SVIZHE:
        return None
    try:
        with open(_perevirka_path(d), encoding='utf-8') as f:
            p = json.load(f)
        if p['dzherelo'] != SOURCE or p['stamp'] != cached_stamp(d) or time.time() - p['ts'] > PEREVIRKA_H * 3600:
            return None
        return f"{p['label']}; версію в джерелі перевірено {kyiv(p['ts'])} (повторна перевірка — --svizhe)"
    except Exception:                              # немає, порожній, обрізаний чи не того типу — версію перевірити в джерелі
        return None


def year_dir(year, local=None):
    """→ (тека року з documents.parquet і довідниками, опис джерела)."""
    d, label = _year_dir(year, local)
    year_uvaga(d)
    return d, label


def _year_dir(year, local=None):
    os.makedirs(CACHE, exist_ok=True)
    d = os.path.join(CACHE, f'x{year}')
    cached = cached_stamp(d)
    if cached and not local:
        lb = nedavno_pereviryty(d)
        if lb:
            return d, lb
    if local:
        zs = glob.glob(os.path.join(local, '**', f'edrsr_data_{year}*.zip'), recursive=True)
        if zs:
            z = max(zs, key=os.path.getmtime)
            stamp = f'local:{os.path.basename(z)}:{os.path.getsize(z)}:{int(os.path.getmtime(z))}'
            label = f'локальний архів {os.path.basename(z)} (файл від {time.strftime("%d.%m.%Y", time.localtime(os.path.getmtime(z)))})'
            if cached != stamp:
                with year_lock(year):
                    if cached_stamp(d) != stamp:    # поки чекали замка, теку міг підготувати інший процес
                        log(f'[{year}] локальний архів {z}')
                        build_year(z, d, stamp, year)
            return d, label
        # 4.3.0 (аудит № 15): з --local мережа не використовується — рік без архіву в теці не перевіряється мовчки
        sys.exit(f'[{year}] у теці --local {local} немає edrsr_data_{year}*.zip. З --local скрипт не звертається до мережі: '
                 f'додайте архів цього року або запустіть без --local (тоді рік береться з сайту ДСА чи data.gov.ua).')
    global PORTAL_DOWN
    errs, cands = [], []
    z = os.path.join(CACHE, f'edrsr_data_{year}.zip.{os.getpid()}')
    # 3.6: у режимі auto — свіжіший із двох джерел. Основне — сайт ДСА; архів data.gov.ua береться, лише якщо він
    # новіший за архів ДСА більш ніж на SVIZHIST_H годин (портал зазвичай віддзеркалює ДСА з запізненням, тож
    # дрібна різниця в часі — та сама версія) або якщо ДСА не відповідає.
    if SOURCE != 'portal':
        try:
            url, stamp, day, n, ts = dsa_resource(year)
            cands.append({'dz': 'dsa', 'url': url, 'stamp': stamp, 'ts': ts,
                          'label': f'сайт ДСА (court.gov.ua/opendata, набір {n}), архів оновлено {day}',
                          'where': f'сайту ДСА (набір {n}, архів від {day})'})
        except Exception as e:
            errs.append(f'сайт ДСА: {str(e)[:100]}')
    if SOURCE != 'dsa' and not PORTAL_DOWN:
        try:
            meta = portal_pkg(year, quick=bool(cands))
            zips = [r for r in meta['resources'] if r['name'].endswith('.zip')]
            # 4.1.4: найновіший за last_modified, а не перший у переліку (порядок ресурсів порталу не гарантований)
            r0 = max([r for r in zips if r['name'] == f'edrsr_data_{year}.zip'] or zips,
                     key=lambda r: utc_ts(r.get('last_modified') or r.get('created')) or 0)
            # 4.3.0 (аудит № 14): версія кешу — версія самого ресурсу (id і last_modified), а не дата набору:
            # оновлений zip за незмінного metadata_modified більше не лишає старий кеш
            if not r0.get('last_modified'):
                uvaga(f'[{year}] дата ресурсу невідома, для порівняння взято дату набору')
            stamp = meta['metadata_modified']
            stamp = f"{r0.get('id', '')}:{r0.get('last_modified') or stamp}"
            cands.append({'dz': 'portal', 'url': r0['url'], 'stamp': stamp,
                          'ts': utc_ts(r0.get('last_modified') or meta['metadata_modified']),
                          'label': f"data.gov.ua, архів оновлено {(r0.get('last_modified') or meta['metadata_modified'])[:10]}",
                          'where': f"data.gov.ua (архів оновлено {(r0.get('last_modified') or meta['metadata_modified'])[:16]})"})
        except LookupError as e:
            errs.append(str(e))
        except Exception as e:
            errs.append(f'data.gov.ua: {str(e)[:100]}')
            if 'не відповідає' in str(e) or isinstance(e, (urllib.error.URLError, OSError)):
                PORTAL_DOWN = str(e)[:100]
    elif PORTAL_DOWN:
        errs.append(f'data.gov.ua: {PORTAL_DOWN}')
    if len(cands) == 2:
        dsa_c, por_c = cands
        if dsa_c['ts'] and por_c['ts'] and por_c['ts'] - dsa_c['ts'] > SVIZHIST_H * 3600:
            log(f'[{year}] архів data.gov.ua новіший за архів сайту ДСА ({kyiv(por_c["ts"])} проти {kyiv(dsa_c["ts"])}) — беру з порталу')
            cands = [por_c, dsa_c]
            mezha('vybir_dzherela', f'[{year}] портал: {kyiv(por_c["ts"])} проти ДСА {kyiv(dsa_c["ts"])} (різниця понад {SVIZHIST_H} год)', dodaty=True)
        elif not (dsa_c['ts'] and por_c['ts']):
            mezha('vybir_dzherela', f'[{year}] час версії не порівнюваний (ДСА: {dsa_c["ts"]}, портал: {por_c["ts"]}) — '
                  f'взято сайт ДСА; чи свіжіший він, не встановлено', dodaty=True)
    elif cands and cands[0]['dz'] == 'portal' and SOURCE == 'auto':
        uvaga(f'[{year}] сайт ДСА недоступний ({errs[-1] if errs else "?"}) — беру архів із data.gov.ua (може бути застарілим)')
    for c in cands:
        try:
            if cached == c['stamp']:
                zapysaty_perevirku(d, c['label'])
                return d, c['label']
            with year_lock(year):
                if cached_stamp(d) != c['stamp']:    # поки чекали замка, архів міг завантажити інший процес
                    try:
                        download(c['url'], z, year, c['where'])
                        build_year(z, d, c['stamp'], year)
                    finally:
                        if os.path.exists(z):
                            os.remove(z)
            zapysaty_perevirku(d, c['label'])
            return d, c['label']
        except Exception as e:
            errs.append(f'{"сайт ДСА" if c["dz"] == "dsa" else "data.gov.ua"} (завантаження): {str(e)[:100]}')
    if errs and all(e.startswith('На ') for e in errs):
        sys.exit('; '.join(errs))
    why = '; '.join(errs) or 'джерело вимкнено параметром --dzherelo'
    if cached:
        uvaga(f'[{year}] джерела недоступні ({why}) — використано локальний кеш ({cached[:40]})')
        return d, f'локальний кеш ({cached[:40]}); data.gov.ua і сайт ДСА недоступні під час запуску'
    sys.exit(f'[{year}] Джерела недоступні ({why}) і кешу немає. Запустіть «check»; варіанти — у його виводі '
                 f'(зокрема --local з архівом edrsr_data_{year}.zip).')


def rd(d, f):
    return f"read_csv('{d}/{f}', delim='\t', header=true, quote='\"', all_varchar=true)"


def load_dicts(con, d):
    for t, f in (('courts', 'courts.csv'), ('forms', 'judgment_forms.csv'), ('kinds', 'justice_kinds.csv'),
                 ('cats', 'cause_categories.csv'), ('regions', 'regions.csv'), ('inst', 'instances.csv')):
        con.execute(f'CREATE OR REPLACE TABLE {t} AS SELECT * FROM {rd(d, f)}')
    con.execute("UPDATE courts SET name = trim(name)")


# ---------------------------------------------------------------- судді
APOS = str.maketrans({'’': "'", 'ʼ': "'", '`': "'", '‘': "'", 'ё': 'е'})


def jparse(s):
    """ПІБ у будь-якому записі → (множина ключів «прізвище+ініціали», множина повних ПІБ).
    4.4.0 (аудит № 7): ініціали великими без крапок після прізвища («Вовк СА») — ініціали, а не слово-прізвище."""
    s = (s or '').translate(APOS)
    syri = [t for t in re.split(r'[\s.,]+', s) if t]
    toks = []
    for i, t in enumerate(syri):
        if i > 0 and 2 <= len(t) <= 3 and t.isalpha() and t.isupper() and len(syri) <= 3:
            toks += list(t.lower())                 # «СА» → «с», «а»
        else:
            toks.append(t.lower())
    words = [t for t in toks if len(t) > 1]
    inits = ''.join(t for t in toks if len(t) == 1)
    keys, full = set(), set()
    if len(words) == 3 and not inits:           # «Прізвище Ім'я По батькові» або «Ім'я По батькові Прізвище»
        a, b, c = words
        keys |= {(a, b[0] + c[0]), (c, a[0] + b[0])}
        full |= {(a, b, c), (c, a, b)}
    elif len(words) == 2 and not inits:         # «Прізвище Ім'я» / «Ім'я Прізвище»
        a, b = words
        keys |= {(a, b[0]), (b, a[0])}
    elif len(words) == 1:                       # «Вовк С. В.», «К.М. Недашківська», «Вовк»
        keys.add((words[0], inits))
    elif words:
        keys.add((words[0], inits))
    return keys, full


RIVNI_PIB = {'tochnyi': 3, 'skorochenyi': 2, 'nepovnyi': 1}
SYLNI_PIB = ('tochnyi', 'skorochenyi')
NAZVY_RIVNIV = {'tochnyi': 'точний', 'skorochenyi': 'скорочений', 'nepovnyi': 'неповний'}


def judge_riven(query, value):
    """4.4.0 (аудит № 7): рівень збігу ПІБ — 'tochnyi' (ті самі ініціали чи те саме повне ПІБ), 'skorochenyi'
    (повне ПІБ проти ініціалів, без суперечності), 'nepovnyi' (лише прізвище чи частина ініціалів: «Вовк С.» —
    «Вовк С. В.») або None (інше прізвище, суперечливі ініціали чи інше повне ПІБ)."""
    qk, qf = jparse(query)
    vk, vf = jparse(value)
    if qf and vf:
        return 'tochnyi' if qf & vf else None
    best = None
    for qs, qi in qk:
        for vs, vi in vk:
            if qs != vs:
                continue
            if qi and vi and qi == vi:
                r = 'skorochenyi' if bool(qf) != bool(vf) or (len(qi) == 1 and (qf or vf)) else 'tochnyi'
                if len(qi) == 1 and not (qf or vf):
                    r = 'nepovnyi'                  # лише ім'я без по батькові з обох боків — «Вовк С.»
            elif qi and vi and (vi.startswith(qi) or qi.startswith(vi)):
                r = 'nepovnyi'
            elif not qi or not vi:
                r = 'nepovnyi'
            else:
                continue                            # суперечливі ініціали
            if best is None or RIVNI_PIB[r] > RIVNI_PIB[best]:
                best = r
    return best


def judge_match(query, value):
    """Збіг ПІБ будь-якого рівня (зокрема неповний); суперечливі ініціали — ні."""
    return judge_riven(query, value) is not None


def riven_zapytu(zapyt, value):
    """Найкращий рівень збігу запису з будь-яким із запитів через «;»."""
    best = None
    for q in (zapyt or '').split(';'):
        r = judge_riven(q, value)
        if r and (best is None or RIVNI_PIB[r] > RIVNI_PIB[best]):
            best = r
    return best


def hrupuvaty_pib(zapysy):
    """Групи записів ПІБ: запис входить у групу, лише якщо збігається з КОЖНИМ її членом точно чи скорочено
    (4.4.0, аудит № 7: раніше в zatrymka — лише з першим записом групи і будь-якого рівня). Записи, що з групою
    збігаються лише неповно («Вовк С.» до «Вовк С. В.»), — окремою групою з позначкою neodnoznachno."""
    hrupy = []
    for v in zapysy:
        g = next((g for g in hrupy if all(judge_riven(x, v) in SYLNI_PIB for x in g['zapysy'])), None)
        if g:
            g['zapysy'].append(v)
        else:
            hrupy.append({'zapysy': [v], 'neodnoznachno': False})
    for g in hrupy:
        g['neodnoznachno'] = any(h is not g and any(judge_riven(x, y) == 'nepovnyi' for x in g['zapysy'] for y in h['zapysy'])
                                 for h in hrupy)
    return hrupy


# ---------------------------------------------------------------- справи
# Ключ справи: без пробілів і регістру, без кінцевого ЛІТЕРНОГО суфікса («757/28368/24-к» → «757/28368/24»).
# Цифровий хвіст — частина номера («10/б-711», «2-98-09»); до 3.2 він відкидався, і до вибірки потрапляли чужі справи.
# 3.11: прибираються ВСІ пробільні символи (зокрема нерозривний пробіл U+00A0, вузькі пробіли, BOM) — однаково в SQL
# і Python. До 3.11 SQL прибирав лише звичайний пробіл, і номери з NBSP (211 на 18,5 млн, 2021–2026) не знаходились.
# Набір символів однаковий: Python — str.isspace() + U+200B, U+2060, U+FEFF; SQL (RE2) — той самий набір класами.
# 4.5.0 — КЛЮЧ ВЕРСІЇ 2 (незалежний аудит ЄДРСР № 10, рішення власника 20.12.2026): усі види тире (‐ ‑ ‒ – — ― −
# ﹘ ﹣ －) → «-» до зняття суфікса, м'який перенос U+00AD прибирається. До 4.5.0 «123/1/24–к» і «123/1/24-к» мали різні
# ключі, і справа з нестандартним тире випадала мовчки. Зняття суфікса — лише для пошуку кандидатів: оригінал номера
# зберігається в cause_num, а групування в «справи» (Excel, erdr) перевіряє суперечливі суфікси й вид судочинства
# (obiednaty_spravy). Ключ v2 — у edrsr_indeks.py (kliuch_versiia в описі частини), erdr_indeks.py і sdi-tools
# (kliuch_spravy.py). Читач у перехідний період для частин індексу з ключем 1 читає шарди обох ключів.
KLIUCH_VERSIIA = 2
PROBILY = ''.join(chr(c) for c in range(0x3001) if chr(c).isspace()) + '\u200b\u2060\ufeff'
_PROBILY_RE = re.compile('[' + re.escape(PROBILY) + ']+')
PROBILY_SQL = r'[\s\x{0B}\x{1C}-\x{1F}\x{85}\pZ\x{200B}\x{2060}\x{FEFF}]+'
TYRE = '\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe58\ufe63\uff0d'
_TYRE_TR = {ord(c): '-' for c in TYRE}
_TYRE_TR[0xAD] = None
TYRE_SQL = r'[\x{2010}-\x{2015}\x{2212}\x{FE58}\x{FE63}\x{FF0D}]'
SUFIKS = r'-[^/0-9-]{1,4}$'


def case_key_sql(col):
    return (f"regexp_replace(lower(regexp_replace(regexp_replace(regexp_replace(coalesce({col},''), '{PROBILY_SQL}', '', 'g'), "
            f"'\\x{{00AD}}', '', 'g'), '{TYRE_SQL}', '-', 'g')), '{SUFIKS}', '')")


def case_key(s):
    return re.sub(SUFIKS, '', _PROBILY_RE.sub('', s or '').translate(_TYRE_TR).lower())


def case_key_v1(s):
    """Ключ версії 1 (3.11–4.4.0) — лише для читання частин індексу, зібраних до 4.5.0."""
    return re.sub(SUFIKS, '', _PROBILY_RE.sub('', s or '').lower())


def sufiks_spravy(s):
    """Літерний суфікс номера («к», «ц», «а», …) після нормалізації тире; '' — немає."""
    m = re.search(r'-([^/0-9-]{1,4})$', _PROBILY_RE.sub('', s or '').translate(_TYRE_TR).lower())
    return m.group(1) if m else ''


# 4.1.3: літери-двійники (після lower()): латинська ↔ кирилична. У реєстрі номери з літерами бувають записані
# змішано (Велика Палата ВС: «990SСGС/…/…» — S і G латинські, обидві «С» кириличні).
DVIINYKY = dict(zip('aceiopxykmhtb', 'асеіорхукмнтв'))
DVIINYKY.update({v: k for k, v in DVIINYKY.items()})


def case_keys(c, mezha=64, kliuch=None):
    """Ключі справи з усіма варіантами літер-двійників (≤ mezha; понад — вихідний, усі латинські, усі кириличні;
    4.5.0: тоді попередження з кількістю неперевірених написань). kliuch — функція ключа (типово версія 2)."""
    k = (kliuch or case_key)(c)
    poz = [i for i, ch in enumerate(k) if ch in DVIINYKY]
    if not poz:
        return [k]
    if 2 ** len(poz) > mezha:
        lat = ''.join(DVIINYKY[ch] if ch in DVIINYKY and ch >= 'а' else ch for ch in k)
        kyr = ''.join(DVIINYKY[ch] if ch in DVIINYKY and ch < 'а' else ch for ch in k)
        res = list(dict.fromkeys([k, lat, kyr]))
        uvaga(f'номер «{c.strip()}» має {len(poz)} літер, що пишуться і латиницею, і кирилицею: перевірено лише '
              f'{len(res)} написання (як у запиті, усі латинські, усі кириличні) з {2 ** len(poz)} можливих — записи '
              f'цієї справи зі змішаним написанням можуть бути не знайдені; за потреби — шаблон LIKE з «_» на місці літер')
        return res
    out = []
    for m in range(2 ** len(poz)):
        z = list(k)
        for j, i in enumerate(poz):
            if m >> j & 1:
                z[i] = DVIINYKY[z[i]]
        out.append(''.join(z))
    return list(dict.fromkeys(out))


def obiednaty_spravy(rows):
    """4.5.0 (аудит № 10): {ідентифікатор справи: [рядки]} — об'єднання за ключем лише без суперечливих реквізитів.
    Якщо в межах ключа різні літерні суфікси («-к» і «-ц») чи різні види судочинства, рядки ділиться за ними (рядки без
    суфікса й виду лишаються окремо) і видається попередження: зняття суфікса — для пошуку кандидатів, а не доказ, що це
    одна справа."""
    za_k = {}
    for r in rows:
        za_k.setdefault(case_key(r.get('cause_num', '')), []).append(r)
    res, superechlyvi = {}, []
    for k, rs in za_k.items():
        def oznaka(r):
            return (sufiks_spravy(r.get('cause_num', '')), str(r.get('justice_kind') or r.get('justice_kind_name') or ''))
        suf = {oznaka(r)[0] for r in rs} - {''}
        vyd = {oznaka(r)[1] for r in rs} - {''}
        if len(suf) <= 1 and len(vyd) <= 1:
            res[k] = rs
            continue
        superechlyvi.append(k)
        for r in rs:
            s_, v_ = oznaka(r)
            res.setdefault(f'{k}#{s_ if len(suf) > 1 else ""}#{v_ if len(vyd) > 1 else ""}', []).append(r)
    if superechlyvi:
        pr = '; '.join(', '.join(sorted({r.get('cause_num', '') for r in za_k[k]})) for k in superechlyvi[:5])
        uvaga(f'{len(superechlyvi)} номерів справ збігаються без суфікса, але мають різні суфікси чи види судочинства — '
              f'як одну справу не об\'єднано (звірити, чи це та сама справа): {pr}')
    return res


def inshe_napysannia(rows, cs):
    """4.1.3: документи, номер яких у реєстрі записано іншими літерами, ніж у запиті (двійники)."""
    zapyt = {case_key(c) for c in cs}
    inshi = sorted({r['cause_num'] for r in rows if case_key(r.get('cause_num', '')) not in zapyt
                    and any(ch in DVIINYKY for ch in case_key(r.get('cause_num', '')))})
    if inshi:
        poz = lambda x: ''.join(f'[{ch}]' if 'а' <= ch.lower() <= 'ґ' or ch.lower() in 'іїєґ' else ch for ch in x)
        uvaga('номер справи в реєстрі записано іншими літерами, ніж у запиті (у [дужках] — кириличні): '
              + ', '.join(poz(x) for x in inshi[:5]) + '. Візуально номер той самий; для пошуку в текстах і Excel '
              'брати написання реєстру.')


def years_from_case(cases):
    """3.11: роки надходження для --case без --years — від найранішого року в номерах справ до поточного.
    Рік — дві цифри після останньої «/» («757/28368/24-к» → 2024). Номер без року → None."""
    ys = []
    for c in cases:
        m = re.search(r'/(\d{2})(?:\s*-\s*[^/0-9]{1,4})?\s*$', c.strip().translate(_TYRE_TR))   # 4.5.0: будь-яке тире
        if not m:
            return None
        y = 2000 + int(m.group(1))
        if y > this_year():
            y -= 100
        ys.append(y)
    if not ys:
        return None
    y0 = max(min(ys), 2006)               # річні архіви ЄДРСР — з 2006 року
    return list(range(y0, this_year() + 1)) if y0 <= this_year() else None


# ---------------------------------------------------------------- courts
def cmd_courts(a):
    duckdb = need('duckdb')
    year = a.year or this_year()
    d, src = year_dir(year, a.local)
    con = duckdb.connect()
    load_dicts(con, d)
    idx = os.path.join(CACHE, f'prefiksy_{year}.tsv')
    chytaty_idx = f"CREATE OR REPLACE TABLE pref AS SELECT court_code, pre, share FROM read_csv('{idx}', delim='\t', header=true, all_varchar=true)"
    try:                                           # порожній чи обрізаний файл префіксів — обчислити знову (4.8.2)
        svizhyi = os.path.getmtime(idx) >= os.path.getmtime(os.path.join(d, '.stamp'))
        if svizhyi:
            con.execute(chytaty_idx)
    except (OSError, duckdb.Error):
        svizhyi = False
    if not svizhyi:
        log('Обчислюю префікси номерів справ за судами (один раз на рік архіву)…')
        idx_tmp = f'{idx}.{os.getpid()}'
        con.execute(f"""COPY (WITH p AS (SELECT court_code, split_part(cause_num,'/',1) pre, count(*) n
                              FROM read_parquet('{d}/documents.parquet') WHERE regexp_matches(cause_num,'^\\d{{3}}/') GROUP BY 1,2),
                         t AS (SELECT court_code, sum(n) tot FROM p GROUP BY 1)
                    SELECT court_code, pre, round(100.0*n/tot,1) share FROM p JOIN t USING(court_code)
                    QUALIFY row_number() OVER (PARTITION BY court_code ORDER BY n DESC)=1) TO '{idx_tmp}' (DELIMITER '\t', HEADER)""")
        os.replace(idx_tmp, idx)
        con.execute(chytaty_idx)
    w, notes = [], []
    if a.name:
        found, notes = find_courts(con, a.name)
        w.append('c.court_code IN (' + (','.join(sq(c) for c, _ in found) or "''") + ')')
    if a.code:
        w.append('c.court_code IN (' + ','.join(sq(x.strip().zfill(4)) for x in a.code.split(',')) + ')')
    if a.prefix:
        w.append(f"p.pre = {sq(a.prefix.split('/')[0])} AND CAST(p.share AS DOUBLE) >= 60")
    rows = con.execute(f"""SELECT c.court_code, c.name, i.name, r.name, coalesce(p.pre,''), coalesce(p.share,'')
                           FROM courts c LEFT JOIN inst i ON i.instance_code=c.instance_code
                           LEFT JOIN regions r ON r.region_code=c.region_code LEFT JOIN pref p ON p.court_code=c.court_code
                           {'WHERE ' + ' AND '.join(w) if w else ''} ORDER BY c.court_code""").fetchall()
    print('court_code\tназва\tінстанція\tрегіон\tпрефікс_справ\tчастка_%')
    for r in rows:
        print('\t'.join(str(x) for x in r))
    for t in notes:
        log('Суд: ' + t)
    log(f'Знайдено {len(rows)} (довідник архіву {year}: {src}). Префікс — найчастіший перший сегмент номера справи;'
        ' для апеляційних і касаційних судів він не визначає суд (номер справи зберігається з першої інстанції).'
        ' Ліквідованих судів у довіднику поточного року може не бути — задайте --year того року, коли суд діяв.')


# Перейменування судів за Законом України від 26.02.2025 № 4273-IX (додаток до Закону «Про судоустрій і статус суддів»
# у редакції від 25.04.2025): «стара назва;нова назва». У довідниках річних архівів — лише нинішні назви, тож за старою
# назвою (як у скаргах і рішеннях до 2025 року) суд без цього переліку не знаходиться.
RENAMES_4273 = [tuple(x.split(";")) for x in """
Кіровський районний суд Автономної Республіки Крим;Іслямтерецький районний суд Автономної Республіки Крим
Красногвардійський районний суд Автономної Республіки Крим;Курманський районний суд Автономної Республіки Крим
Красноперекопський міськрайонний суд Автономної Республіки Крим;Перекопський міськрайонний суд Автономної Республіки Крим
Ленінський районний суд Автономної Республіки Крим;Єдикуйський районний суд Автономної Республіки Крим
Первомайський районний суд Автономної Республіки Крим;Джурчанський районний суд Автономної Республіки Крим
Совєтський районний суд Автономної Республіки Крим;Ічкінський районний суд Автономної Республіки Крим
Гагарінський районний суд міста Севастополя;Західний районний суд міста Севастополя
Ленінський районний суд міста Севастополя;Центральний районний суд міста Севастополя
Нахімовський районний суд міста Севастополя;Корабельний районний суд міста Севастополя
Володимир-Волинський міський суд Волинської області;Володимирський міський суд Волинської області
Новомосковський міськрайонний суд Дніпропетровської області;Самарівський міськрайонний суд Дніпропетровської області
Орджонікідзевський міський суд Дніпропетровської області;Покровський міський суд Дніпропетровської області
Першотравенський міський суд Дніпропетровської області;Шахтарський міський суд Дніпропетровської області
Бабушкінський районний суд міста Дніпропетровська;Шевченківський районний суд міста Дніпра
Амур-Нижньодніпровський районний суд міста Дніпропетровська;Амур-Нижньодніпровський районний суд міста Дніпра
Індустріальний районний суд міста Дніпропетровська;Індустріальний районний суд міста Дніпра
Жовтневий районний суд міста Дніпропетровська;Соборний районний суд міста Дніпра
Кіровський районний суд міста Дніпропетровська;Центральний районний суд міста Дніпра
Красногвардійський районний суд міста Дніпропетровська;Чечелівський районний суд міста Дніпра
Ленінський районний суд міста Дніпропетровська;Новокодацький районний суд міста Дніпра
Самарський районний суд міста Дніпропетровська;Самарський районний суд міста Дніпра
Дніпропетровський районний суд Дніпропетровської області;Дніпровський районний суд Дніпропетровської області
Баглійський районний суд міста Дніпродзержинська;Південний районний суд міста Кам’янського
Дніпровський районний суд міста Дніпродзержинська;Дніпровський районний суд міста Кам’янського
Заводський районний суд міста Дніпродзержинська;Заводський районний суд міста Кам’янського
Дзержинський районний суд міста Кривого Рогу;Металургійний районний суд міста Кривого Рогу
Жовтневий районний суд міста Кривого Рогу;Покровський районний суд міста Кривого Рогу
Артемівський міськрайонний суд Донецької області;Бахмутський міськрайонний суд Донецької області
Димитровський міський суд Донецької області;Мирноградський міський суд Донецької області
Тельманівський районний суд Донецької області;Бойківський районний суд Донецької області
Торезький міський суд Донецької області;Чистяківський міський суд Донецької області
Володарський районний суд Донецької області;Микільський районний суд Донецької області
Дзержинський міський суд Донецької області;Торецький міський суд Донецької області
Кіровський міський суд Донецької області;Хрестівський міський суд Донецької області
Краснолиманський міський суд Донецької області;Лиманський міський суд Донецької області
Красноармійський міськрайонний суд Донецької області;Покровський міськрайонний суд Донецької області
Першотравневий районний суд Донецької області;Мангушський районний суд Донецької області
Будьоннівський районний суд міста Донецька;Богодухівський районний суд міста Донецька
Ворошиловський районний суд міста Донецька;Юзівський районний суд міста Донецька
Калінінський районний суд міста Донецька;Калинівський районний суд міста Донецька
Кіровський районний суд міста Донецька;Рутченківський районний суд міста Донецька
Куйбишевський районний суд міста Донецька;Смолянинівський районний суд міста Донецька
Ленінський районний суд міста Донецька;Олександрівський районний суд міста Донецька
Петровський районний суд міста Донецька;Вознесенський районний суд міста Донецька
Пролетарський районний суд міста Донецька;Чумаківський районний суд міста Донецька
Калінінський районний суд міста Горлівки;Кіндратівський районний суд міста Горлівки
Кіровський районний суд міста Макіївки;Грузький районний суд міста Макіївки
Совєтський районний суд міста Макіївки;Ханжонківський районний суд міста Макіївки
Червоногвардійський районний суд міста Макіївки;Берестовський районний суд міста Макіївки
Жовтневий районний суд міста Маріуполя;Центральний районний суд міста Маріуполя
Іллічівський районний суд міста Маріуполя;Кальміуський районний суд міста Маріуполя
Орджонікідзевський районний суд міста Маріуполя;Лівобережний районний суд міста Маріуполя
Червоноармійський районний суд Житомирської області;Пулинський районний суд Житомирської області
Новоград-Волинський міськрайонний суд Житомирської області;Звягельський міськрайонний суд Житомирської області
Володарсько-Волинський районний суд Житомирської області;Хорошівський районний суд Житомирської області
Куйбишевський районний суд Запорізької області;Кам’янський районний суд Запорізької області
Жовтневий районний суд міста Запоріжжя;Олександрівський районний суд міста Запоріжжя
Ленінський районний суд міста Запоріжжя;Дніпровський районний суд міста Запоріжжя
Орджонікідзевський районний суд міста Запоріжжя;Вознесенівський районний суд міста Запоріжжя
Переяслав-Хмельницький міськрайонний суд Київської області;Переяславський міськрайонний суд Київської області
Ульяновський районний суд Кіровоградської області;Благовіщенський районний суд Кіровоградської області
Кіровський районний суд міста Кіровограда;Фортечний районний суд міста Кропивницького
Ленінський районний суд міста Кіровограда;Подільський районний суд міста Кропивницького
Кіровоградський районний суд Кіровоградської області;Кропивницький районний суд Кіровоградської області
Новопсковський районний суд Луганської області;Айдарський районний суд Луганської області
Краснодонський міськрайонний суд Луганської області;Сорокинський міськрайонний суд Луганської області
Краснолуцький міський суд Луганської області;Хрустальний міський суд Луганської області
Кіровський міський суд Луганської області;Голубівський міський суд Луганської області
Стахановський міський суд Луганської області;Кадіївський міський суд Луганської області
Первомайський міський суд Луганської області;Сокологірський міський суд Луганської області
Свердловський міський суд Луганської області;Довжанський міський суд Луганської області
Сєвєродонецький міський суд Луганської області;Сіверськодонецький міський суд Луганської області
Артемівський районний суд міста Луганська;Вільхівський районний суд міста Луганська
Жовтневий районний суд міста Луганська;Вергунський районний суд міста Луганська
Ленінський районний суд міста Луганська;Заводський районний суд міста Луганська
Червоноградський міський суд Львівської області;Шептицький міський суд Львівської області
Южноукраїнський міський суд Миколаївської області;Південноукраїнський міський суд Миколаївської області
Жовтневий районний суд Миколаївської області;Вітовський районний суд Миколаївської області
Ленінський районний суд міста Миколаєва;Інгульський районний суд міста Миколаєва
Іллічівський міський суд Одеської області;Чорноморський міський суд Одеської області
Южний міський суд Одеської області;Південний міський суд Одеської області
Котовський міськрайонний суд Одеської області;Подільський міськрайонний суд Одеської області
Красноокнянський районний суд Одеської області;Окнянський районний суд Одеської області
Комінтернівський районний суд Одеської області;Доброславський районний суд Одеської області
Фрунзівський районний суд Одеської області;Захарівський районний суд Одеської області
Малиновський районний суд міста Одеси;Хаджибейський районний суд міста Одеси
Суворовський районний суд міста Одеси;Пересипський районний суд міста Одеси
Ленінський районний суд міста Полтави;Подільський районний суд міста Полтави
Октябрський районний суд міста Полтави;Шевченківський районний суд міста Полтави
Комсомольський міський суд Полтавської області;Горішньоплавнівський міський суд Полтавської області
Кузнецовський міський суд Рівненської області;Вараський міський суд Рівненської області
Красноградський районний суд Харківської області;Берестинський районний суд Харківської області
Первомайський міськрайонний суд Харківської області;Златопільський міськрайонний суд Харківської області
Дзержинський районний суд міста Харкова;Шевченківський районний суд міста Харкова
Жовтневий районний суд міста Харкова;Новобаварський районний суд міста Харкова
Комінтернівський районний суд міста Харкова;Слобідський районний суд міста Харкова
Ленінський районний суд міста Харкова;Холодногірський районний суд міста Харкова
Московський районний суд міста Харкова;Салтівський районний суд міста Харкова
Орджонікідзевський районний суд міста Харкова;Індустріальний районний суд міста Харкова
Фрунзенський районний суд міста Харкова;Немишлянський районний суд міста Харкова
Червонозаводський районний суд міста Харкова;Основ’янський районний суд міста Харкова
Цюрупинський районний суд Херсонської області;Олешківський районний суд Херсонської області
Ватутінський міський суд Черкаської області;Багачевський міський суд Черкаської області
Катеринопільський районний суд Черкаської області;Калинопільський районний суд Черкаської області
Першотравневий районний суд міста Чернівців;Чернівецький районний суд міста Чернівців
Щорський районний суд Чернігівської області;Сновський районний суд Чернігівської області
""".strip().split("\n")]


def norm_court(s):
    """Назва суду для порівняння: малими літерами, один вид апострофа, без «м.» / «міста» (у довіднику є обидва записи)."""
    s = s.lower().replace('’', "'").replace('ʼ', "'").replace('`', "'")
    return re.sub(r'\s+', ' ', re.sub(r"(?<![\w'])м\.\s*|\bміста\b|\bмісто\b", ' ', s)).strip()


def find_courts(con, nm):
    """([(код, назва)], [пояснення]): суди, у назві яких є всі слова nm, а також суди, які мали таку назву до
    перейменування або мають її за Законом, хоча в довіднику реєстру ще записані по-старому."""
    words = norm_court(nm).split()
    if not words:
        return [], []
    allc = [(c, n, norm_court(n)) for c, n in con.execute('SELECT court_code, name FROM courts ORDER BY court_code').fetchall()]
    rows = [(c, n) for c, n, k in allc if all(w in k for w in words)]
    notes = []
    for old, new in RENAMES_4273:
        for src, dst, txt in ((old, new, 'перейменовано (Закон від 26.02.2025 № 4273-IX): нині'),
                              (new, old, '— назва за Законом від 26.02.2025 № 4273-IX; у довіднику реєстру суд записано як')):
            if not all(w in norm_court(src) for w in words):
                continue
            key = norm_court(dst)
            for c, n in [(c, n) for c, n, k in allc if k == key]:
                if (c, n) not in rows:
                    rows.append((c, n))
                    notes.append(f'«{src}» {txt} «{n}», код {c}')
    return rows, notes


def resolve_court_names(con, names, soft=False):
    codes = []
    for nm in names.split(';'):
        rows, notes = find_courts(con, nm)
        if not rows and soft:
            return None
        if not rows:
            sys.exit(f'Суд «{nm.strip()}» не знайдено в довіднику. Спробуйте: edrsr.py courts --name "<частина назви>"')
        if len(rows) > 1:
            exact = [r for r in rows if norm_court(r[1]) == norm_court(nm)]
            if len(exact) == 1:
                rows = exact
            else:
                sys.exit(f'Назва «{nm.strip()}» відповідає кільком судам — уточніть або задайте --court:\n'
                         + '\n'.join(f'  {c}\t{n}' for c, n in rows) + ('\n' + '\n'.join('  ' + t for t in notes) if notes else ''))
        for t in notes:
            if f'код {rows[0][0]}' in t:
                log('Суд: ' + t)
        codes.append(rows[0][0])
        log(f'Суд: {rows[0][1]} → {rows[0][0]}')
    return codes


# ---------------------------------------------------------------- meta
# 4.1.1: сайт reyestr.court.gov.ua за адресою Review/<doc_id> для давніх документів показує ІНШЕ рішення (перевірено
# 13.12.2026: doc_id до 23,4 млн — 15 з 15 інших, від 23,9 млн — 9 з 9 тих самих; ≈ документи, що надійшли до кінця
# травня 2012 р.). Дані й тексти (od.reyestr) правильні, а номер у заголовку сторінки сайту = doc_id; зміщено лише адресу
# (напр. № 327681 — Review/343297). 4.1.2: для них посилання — пошук сайту за реєстраційним номером ?reg_numb=<doc_id>
# (перевірено 13.12.2026; посилання з пошуку не підпадають під годинне обмеження прямих посилань).
WEB_VID = 23_900_000
SELECT_OUT = """d.doc_id, d.cause_num, substr(d.adjudication_date,1,10) AS adjudication_date, substr(d.receipt_date,1,10) AS receipt_date,
       d.judge, d.court_code, c.name AS court_name, d.judgment_code, f.name AS judgment_form,
       d.justice_kind, k.name AS justice_kind_name, d.category_code, ct.name AS category_name,
       d.status, d.doc_url, CASE WHEN TRY_CAST(d.doc_id AS BIGINT) >= 23900000 THEN 'https://reyestr.court.gov.ua/Review/' || d.doc_id
                                 ELSE 'https://reyestr.court.gov.ua/?reg_numb=' || d.doc_id END AS web_url, d.archive_year,
       substr(d.date_publ,1,10) AS date_publ"""
OUT_COLS = ('doc_id', 'cause_num', 'adjudication_date', 'receipt_date', 'judge', 'court_code', 'court_name', 'judgment_code',
            'judgment_form', 'justice_kind', 'justice_kind_name', 'category_code', 'category_name', 'status', 'doc_url',
            'web_url', 'archive_year', 'date_publ')
JOINS = """LEFT JOIN courts c ON c.court_code = d.court_code LEFT JOIN forms f ON f.judgment_code = d.judgment_code
           LEFT JOIN kinds k ON k.justice_kind = d.justice_kind LEFT JOIN cats ct ON ct.category_code = d.category_code"""


def write_tsv(path, cols, rows):
    if 'web_url' in cols and 'doc_url' in cols:
        wi = cols.index('web_url')
        poshuk = sum(1 for r in rows if 'reg_numb=' in (r[wi] or ''))
        if poshuk:
            mezha = f'{WEB_VID:,}'.replace(',', ' ')
            uvaga(f'для {poshuk} давніх документів (doc_id до {mezha}, надійшли до ≈ кінця травня 2012 р.) посилання — '
                  'пошук сайту за реєстраційним номером (?reg_numb=): пряма адреса Review/<номер> для них веде на інше '
                  'рішення; у тексті висновку посилання на такі рішення давати саме так або реквізитами')
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(cols)
        w.writerows(rows)


def kyiv_now():
    import datetime as dt
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo('Europe/Kyiv'))
    except Exception:                      # Windows без пакета tzdata — місцевий час комп'ютера
        return dt.datetime.now()


def write_sources(out, used):
    with open(out + '.dzherela.txt', 'w', encoding='utf-8') as f:
        f.write(f'Вибірка {kyiv_now():%d.%m.%Y %H:%M} (Київ), edrsr.py {VERSION}; джерела за роками надходження:\n')
        for y, s in used:
            f.write(f'{y}\t{s}\n')
    for y, s in used:
        log(f'  {y}: {s}')


def write_pidsumok(out, komanda, used, **dani):
    """3.11: короткий машиночитаний підсумок запуску — для звіту без читання всього журналу."""
    p = {'versiia': VERSION, 'komanda': komanda, 'chas': kyiv_now().strftime('%d.%m.%Y %H:%M'),
         'dzherela': {str(y): s for y, s in used}, **dani, 'poperedzhennia': list(UVAGA),
         'mezhi_perevirky': dict(MEZHI, rezhym_dzherela=SOURCE)}
    path = out + '.pidsumok.json'
    json.dump(p, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return path


def onovyty_pidsumok(path, **dani):
    try:
        with open(path, encoding='utf-8') as f:
            p = json.load(f)
        if not isinstance(p, dict):
            raise ValueError('не словник')
    except FileNotFoundError:
        p = {'versiia': VERSION, 'pidsumok_poperednioho_etapu': 'немає — підсумок створено заново'}
    except Exception as e:                      # 4.3.0 (№ 25): непридатний підсумок не пропускається мовчки
        uvaga(f'підсумок {path} непридатний ({str(e)[:80]}) — створено новий; дані попереднього етапу в ньому відсутні')
        p = {'versiia': VERSION, 'pidsumok_poperednioho_etapu': f'непридатний: {str(e)[:80]}'}
    p.update(dani)
    if MEZHI:
        p.setdefault('mezhi_perevirky', {}).update(MEZHI)
    for u in UVAGA:
        if u not in p.setdefault('poperedzhennia', []):
            p['poperedzhennia'].append(u)
    json.dump(p, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def prefetch(years, local):
    """3.11: підготувати теки кількох років паралельно (завантаження — до ZAVANTAZH_PARALEL одночасно)."""
    years = list(dict.fromkeys(years))
    if len(years) < 2:
        return
    with ThreadPoolExecutor(min(ZAVANTAZH_PARALEL, len(years))) as ex:
        list(ex.map(lambda y: year_dir(y, local), years))


def zminni_roku(d):
    """Колонки, яких немає в архіві року, — як NULL (щоб UNION і SELECT_OUT працювали для старих архівів)."""
    cols = year_cols(d)
    return ''.join(f', NULL AS {c}' for c in KOLONKY_NEOBOV if c not in cols)


# ---------------------------------------------------------------- індекс (4.0)
# Індекс метаданих (edrsr_indeks.py): GitHub Releases репозиторію edrsr-indeks; опис — meta.json у main.
# EDRSR_INDEKS — інша адреса meta.json або локальна тека з meta.json і теками релізів (тести, ПК).
INDEKS = os.environ.get('EDRSR_INDEKS', 'https://raw.githubusercontent.com/viacheslavpleskach-cpu/edrsr-indeks/main/meta.json')
INDEKS_STARYI_H = 48     # поточна частина старша — попередження
_IX = None


def indeks():
    """→ {'meta':…, 'base': ('dir', тека) | ('url', репо)} або None (індекс недоступний чи вимкнений)."""
    global _IX
    if _IX is not None:
        return _IX or None
    if SOURCE not in ('auto', 'indeks'):
        _IX = False
        return None
    try:
        src = INDEKS
        if os.path.isdir(src):
            src = os.path.join(src, 'meta.json')
        if os.path.isfile(src):
            meta = json.load(open(src, encoding='utf-8'))
            base = ('dir', os.path.dirname(os.path.abspath(src)))
        else:
            meta = json.loads(http_get(src, 30))
            base = ('url', meta['repo'])
        if meta.get('format') != 1 or not meta.get('chastyny'):
            raise ValueError(f"невідомий формат індексу {meta.get('format')}")
        for name, ch in meta['chastyny'].items():
            if not (isinstance(ch['zibrano_utc'], (int, float)) and isinstance(ch['zibrano'], str)
                    and isinstance(ch['files'], dict) and isinstance(ch['tag'], str) and ch['roky'][0] <= ch['roky'][-1]):
                raise ValueError(f'опис частини {name} — не того типу')
    except Exception as e:
        _IX = False
        msg = f'індекс недоступний ({str(e)[:100]}) — вибірка з річних архівів'
        if SOURCE == 'indeks':
            sys.exit('--dzherelo indeks: ' + msg)
        log('Примітка: ' + msg)
        return None
    _IX = {'meta': meta, 'base': base, 'staryi': set()}
    for name, ch in meta['chastyny'].items():
        vik = time.time() - ch.get('zibrano_utc', 0)
        if name == 'potochna' and vik > INDEKS_STARYI_H * 3600:
            _IX['staryi'].add(name)        # застаріла поточна частина: її роки — з річних архівів (нові рішення не губляться)
            uvaga(f"поточну частину індексу зібрано {ch['zibrano'].replace('T', ' ')} — понад 2 доби тому; роки "
                  f"{ch['roky'][0]}–{ch['roky'][-1]} взято з річних архівів (давні роки — з індексу)")
        elif name == 'arkhiv' and vik > 14 * 86400:
            uvaga(f"архівну частину індексу зібрано {ch['zibrano'].replace('T', ' ')} — понад 2 тижні тому; зміни статусу "
                  f"давніх рішень після цієї дати можуть бути не враховані")
    return _IX


def ix_uspadkuvaty(ch):
    """4.3.0 (аудит № 13): попередження збирача частини (напр. HTTP 502 сайту ДСА під час збірки — дані порталу)
    переносяться в попередження запуску, разом із часом збірки й джерелами років частини."""
    for u in ch.get('poperedzhennia', []):
        uvaga(f"[індекс, частина {ch['chastyna']}, збірка {ch['zibrano'].replace('T', ' ')}] {u}")
    mezha('indeks_chastyny', f"{ch['chastyna']}: реліз {ch.get('tag', '?')}, збірка {ch['zibrano'].replace('T', ' ')}"
          + (f"; попереджень збирача {len(ch.get('poperedzhennia', []))}" if ch.get('poperedzhennia') else ''), dodaty=True)


def ix_chastyna_roku(y):
    ix = indeks()
    if not ix:
        return None
    for name, ch in ix['meta']['chastyny'].items():
        if y in ch['roky']:
            if name in ix['staryi'] or (SVIZHE and name == 'potochna'):
                if strogyi():                  # 4.3.0 (№ 15): у строгому режимі без неявного переходу на архіви
                    sys.exit(f"--dzherelo indeks: частина {name} для {y} р. " + ('застаріла' if name in ix['staryi'] else
                             'несумісна з --svizhe') + ' — перевірку зупинено (без --dzherelo indeks — річні архіви)')
                return None                    # застаріла поточна частина або --svizhe — свіжий річний архів
            ix_uspadkuvaty(ch)
            return ch
    if strogyi():
        sys.exit(f'--dzherelo indeks: {y} р. немає в жодній частині індексу — перевірку зупинено')
    return None


def ix_label(ch, y):
    return (f"індекс edrsr-indeks ({ch['chastyna']}, збірка {ch['zibrano'].replace('T', ' ')}); "
            f"{ch['dzherela'].get(str(y), '?')}")


def kesh_tsilyi(p, rozmir, sha):
    """4.8.3: файл кешу p — саме той, що в описі випуску: розмір і SHA-256. Обчислена сума записується поруч (<файл>.sha: сума й
    час зміни файла) і рахується знову, лише коли файл змінився. До 4.8.3 звірявся лише розмір: файл того самого розміру з іншим
    вмістом (обрив, збій диска) давав traceback або міг лишитися непоміченим."""
    try:
        st = os.stat(p)
    except OSError:
        return False
    if st.st_size != rozmir:
        return False
    zapys = f'{sha} {st.st_mtime_ns}'
    try:
        with open(p + '.sha', encoding='ascii') as f:
            if f.read() == zapys:
                return True
    except (OSError, ValueError):
        pass
    if sha256_failu(p) != sha:
        uvaga(f'файл кешу {os.path.basename(p)} змінено чи пошкоджено (sha256 не збігається з описом) — завантажую знову')
        return False
    tmp = f'{p}.sha.{os.getpid()}.{threading.get_ident()}'
    try:                                    # запис лише пришвидшує наступні запуски: кеш без права запису — не помилка
        with open(tmp, 'w', encoding='ascii') as f:
            f.write(zapys)
        os.replace(tmp, p + '.sha')
    except OSError:
        pass
    return True


def ix_file(ch, name):
    """Локальний шлях файла частини (завантажує в кеш і звіряє sha256); None — файла в частині немає."""
    info = ch['files'].get(name)
    if not info:
        return None
    d = os.path.join(CACHE, 'indeks', ch['tag'])
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, name)
    if kesh_tsilyi(p, info['size'], info['sha256']):
        return p
    tmp = f'{p}.{os.getpid()}.{threading.get_ident()}'
    kind, base = _IX['base']
    if kind == 'dir':
        shutil.copy(os.path.join(base, ch['tag'], name), tmp)
    else:
        url = f"https://github.com/{base}/releases/download/{ch['tag']}/{urllib.parse.quote(name)}"
        subprocess.run(['curl', '-sS', '-L', '-f', '--retry', '3', '-m', '900', '-o', tmp, url], check=True)
    import hashlib
    h = hashlib.sha256()
    with open(tmp, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    if h.hexdigest() != info['sha256']:
        os.remove(tmp)
        raise IOError(f'файл індексу {name}: sha256 не збігається')
    os.replace(tmp, p)
    return p


class IxNepovnyi(Exception):
    """4.3.0 (аудит № 5): потрібного файла немає в описі частини, і він не позначений як легітимно порожня група."""


def ix_files(ch, names):
    hotily = list(dict.fromkeys(names))
    names = [n for n in hotily if n in ch['files']]
    vidsutni = [n for n in hotily if n not in ch['files']]
    if any(n.startswith('novi_') for n in vidsutni):
        raise IxNepovnyi('відсутній оголошений файл дня ' + ', '.join(vidsutni[:5]))
    if vidsutni:
        if 'porozhni' in ch:                   # збирач 1.0.2+ перелічує порожні групи — решта відсутніх = дефект опису
            doc_mezha = ch.get('doc_bloky')
            defekt = [n for n in vidsutni if n not in set(ch['porozhni'])
                      and not (n.startswith('doc_') and doc_mezha and not doc_mezha[0] <= int(n[4:8]) <= doc_mezha[1])]
            if defekt:
                raise IxNepovnyi(f"в описі частини немає файлів {', '.join(defekt[:5])}"
                                 + (f' і ще {len(defekt) - 5}' if len(defekt) > 5 else ''))
        else:
            mezha('indeks_bez_porozhnikh', 'опис частини не перелічує порожніх груп (збирач до 1.0.2): відсутній файл '
                  'групи не відрізнити від пошкодженого опису', dodaty=False)
    if not names:
        return []
    t = time.time()
    with ThreadPoolExecutor(min(6, len(names))) as ex:
        res = list(ex.map(lambda n: ix_file(ch, n), names))
    obs = sum(ch['files'][n]['size'] for n in names)
    if time.time() - t > 1:
        log(f"  індекс ({ch['chastyna']}): {len(names)} файл(ів), {obs / 1e6:.1f} МБ за {time.time() - t:.0f} с")
    return res


def ix_dicts(ch):
    ix_files(ch, list(DICTS))
    return os.path.join(CACHE, 'indeks', ch['tag'])


def ix_shard(k, n):
    import hashlib
    return int(hashlib.md5(k.encode('utf-8')).hexdigest()[:8], 16) % n


def ix_kliuchi(ch, exact, cs, like):
    """4.5.0 (аудит № 10): ключі для вибору шардів частини. Частина, зібрана до 4.5.0 (kliuch_versiia немає чи 1),
    розкладена за ключем версії 1 — до перебудови читаються шарди обох ключів."""
    if int(ch.get('kliuch_versiia') or 1) >= KLIUCH_VERSIIA:
        return exact
    v1 = [k for c in cs if c not in like for k in case_keys(c, kliuch=case_key_v1)]
    mezha('kliuch_spravy', f"частина {ch['chastyna']}: ключ версії 1 (до перебудови) — прочитано шарди обох ключів", True)
    uvaga(f"частину індексу «{ch['chastyna']}» зібрано з ключем справи версії 1: записи, номер яких у реєстрі має інше "
          f"тире, ніж у запиті (–, —, −), у ній можуть бути не знайдені до найближчої перебудови частини; повна перевірка "
          f"цих років — у річних архівах (--dzherelo dsa чи portal)")
    return list(dict.fromkeys(exact + v1))


def ix_sprava_names(ch, keys):
    return [f"sprava_{ix_shard(k, ch['shardiv']):03d}.parquet" for k in keys]


def ix_sud_names(ch, codes):
    return [f"sud_{int(c) % ch['grup']:02d}.parquet" for c in codes]


def ix_dicts_dir():
    """Довідники з індексу: поточна частина (актуальні назви), за потреби — архівна (ліквідовані суди)."""
    ix = indeks()
    if not ix:
        return []
    order = [ix['meta']['chastyny'][n] for n in ('potochna', 'arkhiv') if n in ix['meta']['chastyny']]
    return [ix_dicts(ch) for ch in order]


def ix_lst(paths):
    return '[' + ','.join(sq(p) for p in paths) + ']'


def spravy_z_failu(path):
    """4.1: номери справ з файла — TSV/CSV з колонкою case_number, cause_num або «номер справи» (вивід
    protokoly_poshuk.py, stan_poshuk.py, meta), інакше — перша колонка; або простий список, по номеру в рядку."""
    with open(path, encoding='utf-8-sig', newline='') as f:
        tekst = f.read()
    rjadky = [r for r in tekst.splitlines() if r.strip()]
    if not rjadky:
        return []
    rozd = '\t' if '\t' in rjadky[0] else (';' if ';' in rjadky[0] else (',' if ',' in rjadky[0] and '/' not in rjadky[0] else None))
    if rozd:
        shapka = [h.strip().lower() for h in rjadky[0].split(rozd)]
        kol = next((shapka.index(h) for h in ('case_number', 'cause_num', 'номер справи', 'nomer_spravy', 'sprava')
                    if h in shapka), None)
        dani = [r.split(rozd) for r in (rjadky[1:] if kol is not None or not re.search(r'\d', rjadky[0]) else rjadky)]
        vals = [r[kol or 0].strip() for r in dani if len(r) > (kol or 0)]
    else:
        vals = [r.strip() for r in rjadky]
    return list(dict.fromkeys(v for v in vals if v and re.search(r'\d', v)))


def cmd_meta(a):
    duckdb = need('duckdb')
    cs = [c.strip() for c in (a.case or '').split(',') if c.strip()]
    if getattr(a, 'case_file', None):
        z_failu = spravy_z_failu(a.case_file)
        if not z_failu:
            sys.exit(f'У файлі {a.case_file} немає номерів справ.')
        log(f'Номерів справ з файла {a.case_file}: {len(z_failu)}')
        cs = list(dict.fromkeys(cs + z_failu))
        a.case = ','.join(cs)
    if a.years:
        years = parse_years(a.years)
    else:
        years = years_from_case(cs) if cs else None
        if not years:
            sys.exit('Задайте --years (роки НАДХОДЖЕННЯ до реєстру, напр. 2023-2026). Без --years можна лише з --case, '
                     'якщо номер справи містить рік («…/24», «…/24-к»).')
        log(f'Роки надходження за номером справи: {years[0]}–{years[-1]} (інший проміжок — --years)')
    a.date_from = iso_date(a.date_from, '--from') if a.date_from else None
    a.date_to = iso_date(a.date_to, '--to') if a.date_to else None
    like = [c for c in cs if '%' in c or '_' in c]
    exact = list(dict.fromkeys(k for c in cs if c not in like for k in case_keys(c)))
    con = duckdb.connect()
    parts, used = [], []
    court_codes = [c.strip().zfill(4) for c in a.court.split(',') if c.strip()] if a.court else []
    # 4.0: індекс — коли є точні номери справ або суди (інакше він не звужує обсяг — річні архіви)
    mozhna_ix = not a.local and (exact or court_codes or a.court_name) and indeks() is not None
    if strogyi() and not mozhna_ix:              # 4.3.0 (№ 15): без неявного переходу на річні архіви
        sys.exit('--dzherelo indeks: цей запит індекс не обслуговує (потрібні точні номери справ, --court чи --court-name; '
                 'без --local) — перевірку зупинено; без --dzherelo indeks скрипт візьме річні архіви')
    ix_roky = {y: ch for y in years if mozhna_ix and (ch := ix_chastyna_roku(y))}
    if a.court_name:                              # довідник найновішого року (актуальні назви); ліквідований суд — у найстарішому
        dirs = ix_dicts_dir() if ix_roky else []
        if dirs:
            for i, dd in enumerate(dirs):
                load_dicts(con, dd)
                codes = resolve_court_names(con, a.court_name, soft=(i < len(dirs) - 1))
                if codes is not None:
                    court_codes += codes
                    break
        else:
            for yy in dict.fromkeys([years[-1], years[0]]):
                load_dicts(con, year_dir(yy, a.local)[0])
                codes = resolve_court_names(con, a.court_name, soft=(yy != years[0]))
                if codes is not None:
                    court_codes += codes
                    break
    if exact and not like:
        ix_vyd = 'sprava'
    elif court_codes:
        ix_vyd = 'sud'
    else:
        if strogyi():
            sys.exit('--dzherelo indeks: шаблон LIKE без --court індекс не обслуговує — перевірку зупинено')
        ix_vyd, ix_roky = None, {}
    ix_paths = {}
    for ch in {id(c): c for c in ix_roky.values()}.values():
        try:
            names = ix_sprava_names(ch, ix_kliuchi(ch, exact, cs, like)) if ix_vyd == 'sprava' else ix_sud_names(ch, court_codes)
            ix_paths[ch['chastyna']] = (ix_files(ch, names), ix_dicts(ch))
        except Exception as e:
            ix_zbii(ch, e)
            ix_roky = {y: c for y, c in ix_roky.items() if c is not ch}
    prefetch([y for y in years if y not in ix_roky], a.local)
    for y in years:
        ch = ix_roky.get(y)
        if ch:
            files, d = ix_paths[ch['chastyna']]
            used.append((y, ix_label(ch, y)))
            if y == years[-1] or not parts:
                load_dicts(con, d)
            if not files:
                continue
            P = f"(SELECT * EXCLUDE (k, archive_year) FROM read_parquet({ix_lst(files)}) WHERE archive_year = '{y}')"
            zm = ''
        else:
            d, src = year_dir(y, a.local)
            used.append((y, src))
            if y == years[-1] or not parts:
                load_dicts(con, d)                # довідники найновішого року (назви судів актуальніші)
            P = f"read_parquet('{d}/documents.parquet')"
            zm = zminni_roku(d)
        w = []
        if court_codes: w.append('court_code IN (' + ','.join(sq(c) for c in court_codes) + ')')
        if a.kind: w.append('justice_kind IN (' + ','.join(sq(k.strip()) for k in a.kind.split(',')) + ')')
        if a.form: w.append('judgment_code IN (' + ','.join(sq(k.strip()) for k in a.form.split(',')) + ')')
        if a.cat: w.append('category_code IN (' + ','.join(sq(k.strip()) for k in a.cat.split(',')) + ')')
        if cs:
            cw = [f"cause_num LIKE {sq(c)}" for c in like]
            if exact: cw.append(f"{case_key_sql('cause_num')} IN (" + ','.join(sq(c) for c in exact) + ')')
            w.append('(' + ' OR '.join(cw) + ')')
        if a.date_from: w.append(f"substr(adjudication_date,1,10) >= '{a.date_from}'")
        if a.date_to: w.append(f"substr(adjudication_date,1,10) <= '{a.date_to}'")
        if a.instance:
            w.append(f"court_code IN (SELECT court_code FROM {rd(d, 'courts.csv')} WHERE instance_code IN ("
                     + ','.join(sq(i.strip()) for i in a.instance.split(',')) + '))')
        if a.judge_like: w.append(f"judge ILIKE {sq('%' + a.judge_like + '%')}")
        if a.judge:
            base = ' AND '.join(w) or 'true'
            vals = [r[0] for r in con.execute(f'SELECT DISTINCT judge FROM {P} WHERE {base}').fetchall()]
            hit = [v for v in vals if riven_zapytu(a.judge, v)]
            if not hit:
                w.append('false')
            else:
                w.append('judge IN (' + ','.join("'" + v.replace("'", "''") + "'" for v in hit) + ')')
        # 3.11: вилучені (status 0) не фільтруються в SQL — їх рахуємо й називаємо, у результат — лише з --include-removed
        parts.append(f"SELECT *{zm}, '{y}' AS archive_year FROM {P}" + (' WHERE ' + ' AND '.join(w) if w else ''))
    if not parts:
        parts.append(f"SELECT {', '.join('NULL::VARCHAR AS ' + c for c in KOLONKY + KOLONKY_NEOBOV)}, NULL AS archive_year WHERE false")
    q = f"""WITH d AS ({' UNION ALL BY NAME '.join(parts)}) SELECT {SELECT_OUT} FROM d {JOINS}
            QUALIFY row_number() OVER (PARTITION BY d.doc_id ORDER BY d.archive_year DESC) = 1
            ORDER BY adjudication_date, d.doc_id"""
    t = time.time()
    rows = con.execute(q).fetchall()
    cols = [c[0] for c in con.description]
    si = cols.index('status')
    vyl = [r for r in rows if r[si] == '0']
    if not a.include_removed:
        rows = [r for r in rows if r[si] != '0']
    if cs and not like:
        ci = cols.index('cause_num')
        inshe_napysannia([{'cause_num': r[ci]} for r in rows], cs)
    write_tsv(a.out, cols, rows)
    log(f'Відібрано {len(rows)} документів за {time.time() - t:.1f} с → {a.out}')
    if vyl:
        if a.include_removed:
            log(f'  з них вилучено з доступу (status 0, тексту немає): {len(vyl)}')
        else:
            uvaga(f'ще {len(vyl)} документів за цими умовами вилучено з доступу (status 0) — у результат не включено; '
                  f'перелік — з --include-removed')
    namesakes = []
    if a.judge:
        cnt = {}
        for r in rows:
            cnt[r[4]] = cnt.get(r[4], 0) + 1
        riv = {v: riven_zapytu(a.judge, v) for v in cnt}
        log('Записи ПІБ судді, що збіглися (перевірте, чи це одна особа; рівень збігу — 4.4.0):')
        for v, n in sorted(cnt.items(), key=lambda x: -x[1]):
            log(f'  {n:>6}  {v}  [{NAZVY_RIVNIV.get(riv[v], "?")}]')
        nepovni = [v for v in cnt if riv[v] == 'nepovnyi']
        if nepovni:                               # 4.4.0 (аудит № 7): кандидати, особу не встановлено
            uvaga('неповний збіг ПІБ (лише прізвище чи частина ініціалів): '
                  + '; '.join(f'{v} — {cnt[v]}' for v in sorted(nepovni, key=lambda v: -cnt[v])[:8])
                  + '. Ці документи — кандидати: особу судді звірити з текстом, судом і періодом')
        hrupy = [g['zapysy'] for g in hrupuvaty_pib(sorted(cnt, key=lambda v: -cnt[v]))]   # 4.1.1 / 4.4.0
        if len({tuple(sorted(jparse(v)[1])) for v in cnt if jparse(v)[1]}) > 1:
            uvaga('кілька різних повних ПІБ судді — можливі тезки; звузьте --court/--court-name або вкажіть повне ПІБ')
        elif len(hrupy) > 1:
            uvaga(f'записи ПІБ, що збіглися, належать щонайменше {len(hrupy)} різним суддям (різні ініціали): '
                  + '; '.join(' / '.join(g) + f' — {sum(cnt[v] for v in g)}' for g in hrupy[:6])
                  + '. Вкажіть ініціали чи повне ПІБ')
        by = {}
        for r in rows:
            by.setdefault(r[4], {}).setdefault(r[6] or r[5], 0)
            by[r[4]][r[6] or r[5]] += 1
        for v, cs in by.items():
            if len(cs) > 1:                       # у даних переважно ініціали: тезок видно лише за судом
                uvaga(f'запис «{v}» є в {len(cs)} судах — це можуть бути різні судді (або відрядження): '
                      + '; '.join(f'{c} — {n}' for c, n in sorted(cs.items(), key=lambda x: -x[1])[:6])
                      + '. Звузьте --court / --court-name')
        namesakes = [{'zapys': v, 'dokumentiv': n, 'zbig': NAZVY_RIVNIV.get(riv[v], '')}
                     for v, n in sorted(cnt.items(), key=lambda x: -x[1])]
    write_sources(a.out, used)
    write_pidsumok(a.out, 'meta', used, dokumentiv=len(rows), vylucheno_status0=len(vyl),
                   vylucheno_vkliucheno=bool(a.include_removed), roky=[years[0], years[-1]],
                   suddia_zapysy=namesakes)
    return a.out


# ---------------------------------------------------------------- doc
def doc_mezhi():
    """3.11: межі doc_id за роками: вшиті + обчислені при побудові років у кеші (CACHE/x<рік>/.mezhi.json)."""
    m = dict(DOC_MEZHI)
    for p in glob.glob(os.path.join(CACHE, 'x*', '.mezhi.json')):
        try:
            y = int(os.path.basename(os.path.dirname(p))[1:])
            j = json.load(open(p))
            if j.get('min') and j.get('max'):
                m[y] = (int(j['min']), int(j['max']))
        except Exception:
            pass
    return m


def years_of_doc(i, m=None):
    """Роки надходження, у межі doc_id яких потрапляє i (у давніх роках межі перетинаються — тоді кілька), новіші першими;
    [] — рік невідомий (немає меж)."""
    m = m or doc_mezhi()
    i = int(i)
    ys = [y for y, (lo, hi) in m.items() if lo <= i <= hi]
    last = max(m)
    if not ys and i > m[last][1]:            # новіший за всі відомі межі: останній відомий рік і пізніші
        ys = list(range(last, max(last, this_year()) + 1))
    return sorted(ys, reverse=True)


def doc_ids(tekst):
    """4.1.1: doc_id з переліку через кому: з посилання — число після «Review/» (нові адреси сайту мають хвіст
    «-<код>», цифри якого не є номером), інакше — ціле число будь-якої довжини (давні номери 2006 р. — 3–4 цифри)."""
    return set(rozibraty_ids(tekst)[0])


def rozibraty_ids(tekst):
    """4.3.0 (аудит № 11) → (doc_id за порядком, нерозпізнані елементи, повтори, кількість елементів запиту).
    Елементи — через кому, крапку з комою чи новий рядок. Розпізнаються: число; посилання …/Review/<id>; пошук сайту
    ?reg_numb=<id> (параметр reg_numb — саме реєстраційний номер). Довільні числа з невідомої адреси (інші параметри,
    шлях) НЕ беруться: раніше «?reg_numb=1234&other=123456» давав 123456, а «?reg_numb=1234» губився."""
    ids, nevyznani, povtory = [], [], []
    elementy = [x.strip() for x in re.split(r'[,;\n]+', tekst or '') if x.strip()]
    for x in elementy:
        from urllib.parse import urlsplit, parse_qs
        i = None
        if re.fullmatch(r'(?:№\s*)?[0-9]+', x):
            i = re.sub(r'\D', '', x)
        else:
            try:
                url = urlsplit(x)
                # 4.7.1 (рецензія R3, № 38, доопрацювання): вузол з www. і стандартний порт схеми — та сама адреса
                # сайту; облікові дані в адресі, інший порт чи інший вузол — не розпізнаються
                if x.startswith('?') or (url.scheme in ('https', 'http') and
                                         (url.hostname or '') in ('reyestr.court.gov.ua', 'www.reyestr.court.gov.ua')
                                         and url.username is None and url.password is None
                                         and url.port in (None, {'https': 443, 'http': 80}[url.scheme])):
                    values = parse_qs(url.query, keep_blank_values=True).get('reg_numb', [])
                    m = re.fullmatch(r'/Review/([0-9]+)(?:-[A-Za-z0-9]+)?/?', url.path)
                    if m and not values:
                        i = m[1]
                    elif url.path in ('', '/') and len(values) == 1 and re.fullmatch('[0-9]+', values[0]):
                        i = values[0]
            except ValueError:
                pass
        if i is None:
            nevyznani.append(x)
            continue
        i = i.lstrip('0') or '0'
        if i in ids:
            povtory.append(i)
        else:
            ids.append(i)
    return ids, nevyznani, povtory, len(elementy)


def cmd_doc(a):
    duckdb = need('duckdb')
    ids, nevyznani, povtory, elementiv = rozibraty_ids(a.id)
    ids = sorted(ids, key=int)
    if nevyznani:
        uvaga(f'не розпізнано як doc_id ({len(nevyznani)} з {elementiv} елементів запиту): ' + '; '.join(nevyznani[:5])
              + (' …' if len(nevyznani) > 5 else '') + ' — очікується число, …/Review/<id> або ?reg_numb=<id>')
    if povtory:
        log(f'Повтори в запиті (враховано один раз): {", ".join(povtory)}')
    mezha('zapyt', {'elementiv': elementiv, 'rozpiznano_id': len(ids), 'nerozpiznano': nevyznani, 'povtory': povtory})
    if not ids:
        sys.exit('Не знайдено doc_id (очікується число, посилання …/Review/<id> або ?reg_numb=<id>)')
    davni = [i for i in ids if int(i) < WEB_VID]
    if davni:
        uvaga(f'doc_id {", ".join(davni[:5])}{" …" if len(davni) > 5 else ""}: для номерів до 23,9 млн (≈ до кінця травня '
              '2012 р.) адреса Review/<число> на сайті reyestr.court.gov.ua — внутрішня, не реєстраційний номер: за нею '
              'відкривається ІНШЕ рішення, ніж запис відкритих даних з тим самим номером. Якщо число взято з адреси сторінки — '
              'візьміть реєстраційний номер із заголовка сторінки («Ухвала № …») або звірте справу, суд і дату')
    con = duckdb.connect()
    found, used, left = [], [], set(ids)
    cols = None
    # 4.0: індекс — покажчик doc_id → ключ справи, потім шард справи
    if strogyi() and (a.years or a.local or SVIZHE):
        sys.exit('--dzherelo indeks несумісне з --years, --svizhe чи --local у doc: вони означають пошук у річних архівах')
    if not a.years and not a.local and indeks():
        for ch in indeks()['meta']['chastyny'].values():
            if not left:
                break
            if ch['chastyna'] in indeks()['staryi'] or (SVIZHE and ch['chastyna'] == 'potochna'):
                mezha('propushcheni_chastyny', ch['chastyna'], True)
                if strogyi():
                    sys.exit(f"--dzherelo indeks: {ch['chastyna']} не перевірено, застаріла частина")
                continue
            ix_uspadkuvaty(ch)
            try:
                paths = ix_files(ch, sorted({f"doc_{int(i) // ch['doc_krok']:04d}.parquet" for i in left}))
                if not paths:
                    continue
                lst = ','.join(sq(i) for i in left)
                hits = con.execute(f'SELECT doc_id, k FROM read_parquet({ix_lst(paths)}) WHERE doc_id IN ({lst})').fetchall()
                if not hits:
                    continue
                sp = ix_files(ch, ix_sprava_names(ch, {h[1] for h in hits}))
                load_dicts(con, ix_dicts(ch))
                rows = con.execute(f"""SELECT {SELECT_OUT} FROM (SELECT * EXCLUDE (k) FROM read_parquet({ix_lst(sp)})
                                       WHERE doc_id IN ({','.join(sq(h[0]) for h in hits)})) d {JOINS}
                                       QUALIFY row_number() OVER (PARTITION BY d.doc_id ORDER BY d.archive_year DESC) = 1""").fetchall()
            except SystemExit:
                raise
            except Exception as e:
                ix_zbii(ch, e, 'пошук у річних архівах')
                continue
            cols = [c[0] for c in con.description]
            found += rows
            left -= {r[0] for r in rows}
            for y in sorted({r[cols.index('archive_year')] for r in rows}):
                used.append((y, ix_label(ch, int(y))))
            log(f"[індекс, {ch['chastyna']}] знайдено {len(rows)}")
    vidomi, years = [], []
    if strogyi():
        if left:
            uvaga(f'--dzherelo indeks: {len(left)} doc_id не знайдено в індексі ({", ".join(sorted(left, key=int)[:10])}) — '
                  f'річні архіви не перевірялися')
            mezha('neperevireno', {'doc_id': sorted(left, key=int), 'prychyna': 'строгий режим: лише індекс'})
    elif a.years:
        years = sorted(parse_years(a.years), reverse=True)
    elif left:
        m = doc_mezhi()
        za_mezhamy = {i: years_of_doc(i, m) for i in sorted(left, key=int)}
        vidomi = sorted({y for ys in za_mezhamy.values() for y in ys}, reverse=True)
        nevidomi = [i for i, ys in za_mezhamy.items() if not ys]
        if vidomi:
            log('Рік надходження за межами doc_id: ' + ', '.join(f'{i} → {"/".join(map(str, ys))}' for i, ys in za_mezhamy.items() if ys))
        years = vidomi
        if nevidomi:                         # межі року невідомі (давні роки) — перебір, як до 3.11
            log(f'Для {", ".join(nevidomi)} межі року невідомі — перебираю архіви від найновішого невідомого року назад.')
            years += [y for y in range(this_year(), 2005, -1) if y not in m and y not in years]
            # 4.3.0 (аудит № 11): номер у прогалині між межами сусідніх років — перевірити обидва сусідні роки
            for i in nevidomi:
                nyzhchi = [y for y, (lo, hi) in m.items() if hi < int(i)]
                vyshchi = [y for y, (lo, hi) in m.items() if lo > int(i)]
                for y in ([max(nyzhchi, key=lambda y: m[y][1])] if nyzhchi else []) + ([min(vyshchi, key=lambda y: m[y][0])] if vyshchi else []):
                    if y not in years:
                        years.append(y)
    prefetch(years[:ZAVANTAZH_PARALEL] if not a.years else years, a.local)
    perevireni_roky = []
    for y in years:
        if not left:
            break
        perevireni_roky.append(y)
        d, src = year_dir(y, a.local)
        used.append((y, src))
        load_dicts(con, d)
        P = f"read_parquet('{d}/documents.parquet')"
        lst = ','.join(sq(i) for i in left)
        rows = con.execute(f"SELECT {SELECT_OUT} FROM (SELECT *{zminni_roku(d)}, '{y}' AS archive_year FROM {P} "
                           f"WHERE doc_id IN ({lst})) d {JOINS}").fetchall()
        cols = [c[0] for c in con.description]
        found += rows
        left -= {r[0] for r in rows}
        if rows:
            log(f'[{y}] знайдено {len(rows)}')
        mn = con.execute(f'SELECT min(CAST(doc_id AS BIGINT)) FROM {P}').fetchone()[0]
        if left and mn and all(int(i) > mn * 1.5 for i in left) and not a.years and not vidomi:
            log(f'  doc_id більші за діапазон {y} року — пошук у попередніх роках малоймовірний, зупиняюся')
            break
    if cols is None:
        cols = list(OUT_COLS)
    write_tsv(a.out, cols, found)
    log(f'Знайдено {len(found)} з {len(ids)} → {a.out}' + (f'; не знайдено: {", ".join(sorted(left))}' if left else ''))
    vyl = [r for r in found if r[cols.index('status')] == '0']
    if vyl:
        uvaga(f'{len(vyl)} із знайдених документів вилучено з доступу (status 0) — тексту немає')
    write_sources(a.out, used)
    if left and not strogyi():
        mezha('ne_znaideno', {'doc_id': sorted(left, key=int), 'perevireni_roky_arkhiviv': perevireni_roky,
                              'indeks': 'перевірено' if (not a.years and not a.local and indeks()) else 'не використано'})
    write_pidsumok(a.out, 'doc', used, dokumentiv=len(found), ne_znaideno=sorted(left), vylucheno_status0=len(vyl))


# ---------------------------------------------------------------- nove (4.0)
def cmd_nove(a):
    """Документи, оприлюднені (date_publ) за останні --dniv днів: індекс (файли novi_*) або архіви минулого й поточного року."""
    duckdb = need('duckdb')
    import datetime as dt
    # 4.3.0 (аудит № 6, K4): період — київські календарні дати; --dniv N = N дат, сьогодні включно (раніше N+1);
    # --vid — від дати включно (моніторинг продовжує з першого непідтвердженого дня попереднього запуску)
    sjogodni = kyiv_now().date()
    if getattr(a, 'vid', None):
        vid = iso_date(a.vid, '--vid')
    else:
        vid = (sjogodni - dt.timedelta(days=max(1, a.dniv) - 1)).isoformat()
    do = sjogodni.isoformat()
    if vid > do:
        sys.exit(f'--vid {vid} пізніше за сьогодні ({do})')
    cs = [c.strip() for c in (a.case or '').split(',') if c.strip()]
    like = [c for c in cs if '%' in c or '_' in c]
    exact = list(dict.fromkeys(k for c in cs if c not in like for k in case_keys(c)))
    con = duckdb.connect()
    parts, used = [], []
    ix = indeks() if not a.local else None
    if strogyi() and (a.local or SVIZHE):
        sys.exit('--dzherelo indeks несумісне з --local чи --svizhe у nove')
    pokryto_do, prymitky = None, []
    ix_mozhna = bool(ix and not SVIZHE and 'potochna' in ix['meta']['chastyny'] and 'potochna' not in ix['staryi'])
    if ix_mozhna:
        pot = ix['meta']['chastyny']['potochna']
        vikno_vid = pot.get('novi_vid') or min(pot.get('novi_dni') or [do])
        if vid < vikno_vid:                     # індекс зберігає лише останні дні — ранішні дати з архівів (№ 6)
            if strogyi():
                sys.exit(f'--dzherelo indeks: індекс зберігає дні оприлюднення з {vikno_vid}, запитано з {vid} — '
                         f'перевірку зупинено (без --dzherelo indeks — річні архіви)')
            uvaga(f'запитано з {vid}, а індекс зберігає дні оприлюднення лише з {vikno_vid} — перевірка з річних архівів')
            ix_mozhna = False
    elif strogyi():
        sys.exit('--dzherelo indeks: поточна частина індексу недоступна чи застаріла — перевірку зупинено')
    nepokryti = {}
    if ix_mozhna:
        # Перевірка опису до читання. Суперечливий індекс не дає навіть часткового нуля.
        for nazva in ('potochna', 'arkhiv'):
            ch = ix['meta']['chastyny'].get(nazva)
            if not ch:
                nepokryti[nazva] = [(dt.date.fromisoformat(vid) + dt.timedelta(days=i)).isoformat()
                                      for i in range((sjogodni - dt.date.fromisoformat(vid)).days + 1)]
                uvaga(f'{nazva}: частини немає, період не перевірено')
                if strogyi():
                    sys.exit(f'--dzherelo indeks: немає частини {nazva}')
                continue
            dates = set(ch.get('novi_dni', []))
            # 4.8.0 (рецензія R4, № 54): одночасне вилучення дня з novi_dni і files не виявлялося — звірка з переліком днів,
            # який збирач бере прямо з річних рядків до розбиття; старі описи без переліку — лише попередження
            if 'dni_dzherela' in ch:
                if set(ch['dni_dzherela']) != dates:
                    sys.exit(f'{nazva}: суперечність dni_dzherela і novi_dni')
            else:
                uvaga(f'{nazva}: немає незалежного переліку днів джерела, нульові дні є припущенням')
            expected = {f'novi_{x}.parquet' for x in dates if vid <= x <= do}
            actual = {n for n in ch['files'] if n.startswith('novi_') and n.endswith('.parquet')
                      and vid <= n[5:-8] <= do}
            if expected != actual:
                sys.exit(f"{nazva}: не перевірено, суперечність novi_dni і files: {sorted(expected ^ actual)[:5]}")
            # 4.7.0 (аудит ЄДРСР № 36, рецензія R3): збирач читає джерело цілим, тож день у межах novi_vid…novi_do
            # без файла novi_ — день без оприлюднених документів у джерелі. Він не рве покриття, крім робочого дня
            # поточної частини (суди оприлюднюють щодня; порожній будній день — імовірна прогалина джерела).
            # Дні до novi_vid і після novi_do — не перевірено.
            start_day = dt.date.fromisoformat(vid)
            z_ = ch.get('novi_vid') or vid
            po_ = ch.get('novi_do') or max(dates, default='')
            gaps, nulovi = [], []
            for i in range((sjogodni - start_day).days + 1):
                d_ = start_day + dt.timedelta(days=i)
                day = d_.isoformat()
                if day in dates and z_ <= day <= po_:
                    continue
                if z_ <= day <= po_ and not (nazva == 'potochna' and d_.weekday() < 5):
                    nulovi.append(day)
                else:
                    gaps.append(day)
            if nulovi:
                mezha('nulovi_dni', {**(MEZHI.get('nulovi_dni') or {}), nazva: nulovi})
                prymitky.append(f'{nazva}: днів без оприлюднених документів у джерелі {len(nulovi)} '
                                f'(вихідні чи рідкі публікації архівної частини; покриття не переривають)')
            if gaps:
                nepokryti[nazva] = gaps
                prymitky.append(f'{nazva}: днів без підтвердження {len(gaps)}, перший {gaps[0]}')
        for name in ('potochna', 'arkhiv'):
            ch = ix['meta']['chastyny'].get(name)
            if not ch:
                continue
            ix_uspadkuvaty(ch)
            ostannii = ch.get('novi_do') or max(ch.get('novi_dni') or [''])     # остання дата оприлюднення в даних частини
            if name == 'potochna':
                pokryto_do = ostannii or None
            elif ostannii and ostannii < do:
                prymitky.append(f'архівну частину (повторно оприлюднені документи років {ch["roky"][0]}–{ch["roky"][-1]}) '
                                f'зібрано {ch["zibrano"][:10]}, дні оприлюднення в ній — до {ostannii}')
            dni = [d for d in ch.get('novi_dni', []) if vid <= d <= do]
            paths = ix_files(ch, [f'novi_{d}.parquet' for d in dni])
            if name == 'potochna' or not parts:
                load_dicts(con, ix_dicts(ch))
            if paths:
                parts.append(f'SELECT * EXCLUDE (k) FROM read_parquet({ix_lst(paths)}, union_by_name=true)')
            used.append((name, f"індекс edrsr-indeks ({name}, збірка {ch['zibrano'].replace('T', ' ')}), роки "
                               f"{ch['roky'][0]}–{ch['roky'][-1]}, дні оприлюднення "
                               + (f'{dni[0]} – {dni[-1]}' if dni else 'немає')))
        if 'arkhiv' in ix['meta']['chastyny']:
            log('Примітка: документи років архівної частини — за станом її збірки (оновлюється щотижня).')
    else:
        y = this_year()
        prefetch([y - 1, y], a.local)
        ostanni = []
        for yy in (y - 1, y):
            d, src = year_dir(yy, a.local)
            load_dicts(con, d)
            parts.append(f"SELECT *{zminni_roku(d)}, '{yy}' AS archive_year FROM read_parquet('{d}/documents.parquet') "
                         f"WHERE substr(date_publ,1,10) >= '{vid}'")
            used.append((yy, src))
            ostanni.append(con.execute(f"SELECT max(substr(date_publ,1,10)) FROM read_parquet('{d}/documents.parquet')").fetchone()[0] or '')
        pokryto_do = max(ostanni) or None
        uvaga(f'без індексу перевірено лише архіви {y - 1}–{y} років; повторно оприлюднені документи давніших років не враховано')
        prymitky.append(f'повторно оприлюднені документи років до {y - 1} не перевірялися')
    court_codes = [c.strip().zfill(4) for c in a.court.split(',') if c.strip()] if a.court else []
    if a.court_name:
        court_codes += resolve_court_names(con, a.court_name)
    if not parts:
        parts.append(f"SELECT {', '.join('NULL::VARCHAR AS ' + c for c in KOLONKY + KOLONKY_NEOBOV)}, NULL AS archive_year WHERE false")
    w = [f"substr(date_publ,1,10) BETWEEN '{vid}' AND '{do}'"]
    if court_codes: w.append('court_code IN (' + ','.join(sq(c) for c in court_codes) + ')')
    if a.kind: w.append('justice_kind IN (' + ','.join(sq(k.strip()) for k in a.kind.split(',')) + ')')
    if a.form: w.append('judgment_code IN (' + ','.join(sq(k.strip()) for k in a.form.split(',')) + ')')
    if cs:
        cw = [f"cause_num LIKE {sq(c)}" for c in like]
        if exact: cw.append(f"{case_key_sql('cause_num')} IN (" + ','.join(sq(c) for c in exact) + ')')
        w.append('(' + ' OR '.join(cw) + ')')
    src_sql = ' UNION ALL BY NAME '.join(parts)
    judge_hits = []
    if a.judge:
        vals = [r[0] for r in con.execute(f"SELECT DISTINCT judge FROM ({src_sql}) WHERE {' AND '.join(w)}").fetchall()]
        hit = [v for v in vals if riven_zapytu(a.judge, v)]
        nepovni = [v for v in hit if riven_zapytu(a.judge, v) == 'nepovnyi']
        judge_hits = [{'zapys': v, 'zbig': NAZVY_RIVNIV.get(riven_zapytu(a.judge, v), '')} for v in hit]
        if nepovni:                               # 4.4.0 (аудит № 7): контроль тезок і в nove
            uvaga('неповний збіг ПІБ (лише прізвище чи частина ініціалів): ' + '; '.join(nepovni[:8])
                  + '. Документи цих записів — кандидати: особу судді звірити з текстом')
        if len(hrupuvaty_pib(hit)) > 1:
            uvaga('записи ПІБ, що збіглися, належать щонайменше двом різним особам: '
                  + ' / '.join('; '.join(g['zapysy']) for g in hrupuvaty_pib(hit)[:6]) + '. Вкажіть ініціали чи повне ПІБ')
        w.append('judge IN (' + (','.join(sq(v) for v in hit) or "''") + ')')
    t = time.time()
    rows = con.execute(f"""WITH d AS (SELECT * FROM ({src_sql}) WHERE {' AND '.join(w)}) SELECT {SELECT_OUT} FROM d {JOINS}
                           QUALIFY row_number() OVER (PARTITION BY d.doc_id ORDER BY d.archive_year DESC) = 1
                           ORDER BY date_publ, d.doc_id""").fetchall()
    cols = [c[0] for c in con.description]
    si = cols.index('status')
    vyl = [r for r in rows if r[si] == '0']
    if not a.include_removed:
        rows = [r for r in rows if r[si] != '0']
    if cs and not like:
        ci = cols.index('cause_num')
        inshe_napysannia([{'cause_num': r[ci]} for r in rows], cs)
    write_tsv(a.out, cols, rows)
    log(f'Оприлюднено з {vid}: {len(rows)} документів за {time.time() - t:.1f} с → {a.out}')
    if vyl and not a.include_removed:
        uvaga(f'ще {len(vyl)} документів за цими умовами вилучено з доступу (status 0) — у результат не включено')
    write_sources(a.out, used)
    # 4.3.0 (аудит № 6): межі перевірки за днями — що запитано, що підтверджено даними, чого не підтверджено
    pid_do = min(pokryto_do, do) if pokryto_do else None
    if nepokryti:
        first = min(days[0] for days in nepokryti.values())
        pid_do = (dt.date.fromisoformat(first) - dt.timedelta(days=1)).isoformat() if first > vid else None
        mezha('dni_bez_dokazu', nepokryti)
    nepidtv = []
    if not pid_do or pid_do < do:
        poch = (dt.date.fromisoformat(pid_do) + dt.timedelta(days=1)).isoformat() if pid_do and pid_do >= vid else vid
        nepidtv = [poch, do]
    mezha('dni', {'zapytano': [vid, do], 'pidtverdzheno': [vid, pid_do] if pid_do and pid_do >= vid else None,
                  'ne_pidtverdzheno': nepidtv or None, 'prymitky': prymitky,
                  'odynytsia': 'документ (doc_id) за датою оприлюднення date_publ, київські дати'})
    fr = lambda d_: dt.date.fromisoformat(d_).strftime('%d.%m.%Y')
    tekst = (f"За {fr(vid)}–{fr(do)} " + (f'знайдено документів: {len(rows)}' if rows else 'у перевіреній частині збігів не виявлено') + '.')
    if nepidtv:
        tekst += (f" Безперервно перевірено до {fr(pid_do)}." if pid_do else ' Безперервне покриття від початку запиту не підтверджене.')
        tekst += f" За {fr(nepidtv[0])}–{fr(nepidtv[1])} повноту перевірки не підтверджено (наступний запуск — з --vid {nepidtv[0]})."
        uvaga(f'за {nepidtv[0]} – {nepidtv[1]} повноту перевірки не підтверджено: кінець безперервного покриття — '
              f'{pid_do or "немає"}; документи цих днів можуть з\'явитися в наступному зрізі')
    for pr in prymitky:
        tekst += f' Примітка: {pr}.'
    log('Підсумок: ' + tekst)
    write_pidsumok(a.out, 'nove', used, dokumentiv=len(rows), vylucheno_status0=len(vyl), oprylyudneno_z=vid,
                   oprylyudneno_do=do, suddia_zapysy=judge_hits, pidtverdzheno_do=pid_do, nastupnyi_vid=nepidtv[0] if nepidtv else
                   (dt.date.fromisoformat(do) + dt.timedelta(days=1)).isoformat(), pidsumok_tekst=tekst)


# ---------------------------------------------------------------- маніфест текстів (4.5.0, аудит ЄДРСР № 12)
# Готовий TXT, RTF чи проміжний PDF використовується повторно лише за тих самих хешів: <тека>/_manifest.json зберігає
# для кожного doc_id відбиток версії документа (VIDBYTOK_POLIA рядка вибірки) і SHA-256 записаних файлів, для PDF —
# SHA-256 джерела, з якого його перетворено. Файли без запису в маніфесті (зокрема створені до 4.5.0) вважаються
# застарілими: texts завантажує їх заново, grep, erdr і report їх не читають. Запис — через тимчасовий файл і заміну.
MANIFEST = '_manifest.json'
MANIFEST_FORMAT = 1
VIDBYTOK_POLIA = ('doc_id', 'doc_url', 'status', 'receipt_date', 'date_publ')


def sha256_failu(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def sha256_bytes(b):
    import hashlib
    return hashlib.sha256(b).hexdigest()


def vidbytok_doc(r):
    """Відбиток версії документа з рядка вибірки: зміна адреси тексту, статусу чи дат надходження й оприлюднення —
    нова версія, готовий текст для неї не придатний."""
    return sha256_bytes('\x1f'.join(str(r.get(k) or '').strip() for k in VIDBYTOK_POLIA).encode('utf-8'))[:24]


def atomarno(path, dani):
    """Записати bytes у path через тимчасовий файл у тій самій теці й os.replace."""
    tmp = f'{path}.{os.getpid()}.{threading.get_ident()}.tmp'
    try:
        with open(tmp, 'wb') as f:
            f.write(dani)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def prybraty(*paths):
    for p in paths:
        if p and os.path.lexists(p):
            os.remove(p)


def manifest_tekstiv(d):
    p = os.path.join(d, MANIFEST)
    porozhnii = {'format': MANIFEST_FORMAT, 'teksty': {}, 'pdf': {}}
    try:
        with open(p, encoding='utf-8') as f:
            m = json.load(f)
    except FileNotFoundError:
        return porozhnii
    except Exception as e:
        uvaga(f'маніфест текстів {p} непридатний ({str(e)[:80]}) — усі тексти теки вважаються неперевіреними')
        return porozhnii
    if not isinstance(m, dict) or m.get('format') != MANIFEST_FORMAT or not isinstance(m.get('teksty'), dict):
        uvaga(f'маніфест текстів {p} невідомого формату — усі тексти теки вважаються неперевіреними')
        return porozhnii
    if not isinstance(m.setdefault('pdf', {}), dict):
        m['pdf'] = {}
    for vyd in ('teksty', 'pdf'):                   # запис не того типу — як відсутній: текст не вважається перевіреним
        m[vyd] = {k: v for k, v in m[vyd].items() if isinstance(v, dict)}
    return m


def zberehty_manifest(d, m):
    m.update(format=MANIFEST_FORMAT, versiia=VERSION, onovleno=kyiv_now().strftime('%Y-%m-%dT%H:%M:%S'))
    atomarno(os.path.join(d, MANIFEST), json.dumps(m, ensure_ascii=False, indent=0).encode('utf-8'))


def zapysaty_tekst(d, r, txt, syri=None, html=False):
    """TXT (і за syri — RTF як отримано) атомарно; RTF і позначка HTML попередньої версії прибираються → запис маніфесту."""
    i = r['doc_id']
    pt, pr, pf = (os.path.join(d, i + s) for s in ('.txt', '.rtf', '.html.flag'))
    tb = txt.encode('utf-8')
    if syri is not None:
        atomarno(pr, syri)
    else:
        prybraty(pr)
    atomarno(pt, tb)
    if html:                                 # 3.11: старі тексти (2019 р.) — часто обрізаний HTML без змісту
        open(pf, 'w').close()
    else:
        prybraty(pf)
    return {'dzherelo': vidbytok_doc(r), 'txt': sha256_bytes(tb), 'rtf': sha256_bytes(syri) if syri is not None else None,
            'html': bool(html), 'chas': kyiv_now().strftime('%Y-%m-%dT%H:%M:%S')}


def prybraty_tekst(d, m, i):
    """Застарілі файли документа (і проміжний PDF) — геть, щоб стара редакція не видавалася за поточну."""
    prybraty(*(os.path.join(d, i + s) for s in ('.txt', '.rtf', '.html.flag')), os.path.join(d, '_pdf', i + '.pdf'))
    m['teksty'].pop(i, None)
    m['pdf'].pop(i, None)


def zberehty_teksty(d, pary):
    """Записати тексти [(рядок вибірки, текст)] з маніфестом (для текстів, отриманих поза texts, і тестів)."""
    os.makedirs(d, exist_ok=True)
    m = manifest_tekstiv(d)
    for r, t in pary:
        m['teksty'][r['doc_id']] = zapysaty_tekst(d, r, t)
    zberehty_manifest(d, m)


def tekst_dijsnyi(d, m, r, z_rtf=False):
    """→ {'txt', 'rtf' (або None), 'txt_sha', 'rtf_sha'} лише для файлів, записаних для тієї самої версії документа
    і не змінених після запису; інакше None."""
    e = m['teksty'].get(r['doc_id'])
    if not e or e.get('dzherelo') != vidbytok_doc(r):
        return None
    pt, pr = os.path.join(d, r['doc_id'] + '.txt'), os.path.join(d, r['doc_id'] + '.rtf')
    if not os.path.exists(pt) or sha256_failu(pt) != e.get('txt'):
        return None
    rtf_ok = bool(e.get('rtf')) and os.path.exists(pr) and sha256_failu(pr) == e['rtf']
    if z_rtf and not rtf_ok:
        return None
    return {'txt': pt, 'rtf': pr if rtf_ok else None, 'txt_sha': e['txt'], 'rtf_sha': e['rtf'] if rtf_ok else None}


def teksty_dijsni(d, rows):
    """→ ({doc_id: tekst_dijsnyi}, [doc_id з TXT у теці, не підтвердженим маніфестом]) + попередження."""
    m = manifest_tekstiv(d) if os.path.isdir(d) else {'format': MANIFEST_FORMAT, 'teksty': {}, 'pdf': {}}
    res, neperev = {}, []
    for r in rows:
        t = tekst_dijsnyi(d, m, r)
        if t:
            res[r['doc_id']] = t
        elif os.path.exists(os.path.join(d, r['doc_id'] + '.txt')):
            neperev.append(r['doc_id'])
    if neperev:
        uvaga(f'{len(neperev)} файлів TXT у {d} не підтверджено маніфестом для поточної версії документів (створені до '
              f'4.5.0, для іншої версії документа чи змінені після завантаження) — не використано; запустіть texts з '
              f'цією вибіркою (файли буде перевірено й за потреби завантажено заново)')
    return res, neperev


# ---------------------------------------------------------------- texts
TEXT_HOSTY = {'od.reyestr.court.gov.ua'}          # 4.6.2 (аудит № 30): звідки дозволено брати тексти
WEB_HOSTY = {'reyestr.court.gov.ua'}             # і куди можуть вести посилання в Excel


def adresa_dozvolena(u, hosty):
    """4.6.2 (аудит ЄДРСР № 30): адреса з вхідного TSV — лише http(s) на дозволений вузол, без облікових даних і
    нестандартного порту. file:// — лише в офлайн-тестах (EDRSR_TESTY_FILE=1)."""
    try:
        p = urllib.parse.urlsplit((u or '').strip())
        port = p.port
    except ValueError:
        return False
    if p.scheme == 'file':
        return os.environ.get('EDRSR_TESTY_FILE') == '1'
    return (p.scheme in ('https', 'http') and (p.hostname or '').lower() in hosty and not p.username and not p.password
            and port in (None, 80, 443))


def read_tsv(path, dani=True):
    """Вхідна вибірка. 4.6.2 (аудит ЄДРСР № 30): вміст TSV — лише дані. Якщо є колонка doc_id: рядок із нецифровим
    doc_id (його беруть за ім'я файла тексту) відкидається; doc_url поза od.reyestr.court.gov.ua і web_url поза
    reyestr.court.gov.ua прибираються з рядка (текст не завантажується, посилання не ставиться). Кожне відхилення —
    у попередженні й межах перевірки (vidkhyleno_vkhid), з doc_id."""
    with open(path, encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    if not dani or not rows or 'doc_id' not in rows[0]:
        return rows
    ok, vidkh = [], []
    for r in rows:
        d = (r.get('doc_id') or '').strip()
        if not re.fullmatch(r'\d{1,12}', d):
            vidkh.append(f'{d[:40]!r}: doc_id не число — рядок відкинуто'); continue
        r['doc_id'] = d
        if r.get('doc_url') and not adresa_dozvolena(r['doc_url'], TEXT_HOSTY):
            vidkh.append(f'{d}: адреса тексту поза od.reyestr.court.gov.ua — не завантажується'); r['doc_url'] = ''
        if r.get('web_url') and not adresa_dozvolena(r['web_url'], WEB_HOSTY):
            vidkh.append(f'{d}: посилання поза reyestr.court.gov.ua — прибрано'); r['web_url'] = ''
        ok.append(r)
    if vidkh:
        uvaga(f'{os.path.basename(path)}: {len(vidkh)} відхилень вхідних даних (doc_id не число, адреса поза реєстром) — '
              + '; '.join(vidkh[:5]) + (' …' if len(vidkh) > 5 else ''))
        for v in vidkh[:500]:
            mezha('vidkhyleno_vkhid', v, dodaty=True)
    return ok


def tekst_bez_formul(wb):
    """4.6.2 (аудит № 30): значення з даних, що починаються з «=», — текст, а не формула Excel (скрипт формул не пише)."""
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith('='):
                    c.data_type = 's'


def html_to_text(raw):
    """4.1.1: тексти давніх рішень (2006–2016 рр. і частина 2019 р.) — HTML (Word): без стилів, скриптів, коментарів
    і HTML-сутностей; абзаци зберігаються. До 4.1.1 у тексті лишалися CSS, JavaScript і «&nbsp;»."""
    import html as _html
    t = re.sub(r'(?is)<(script|style|xml)\b[^>]*>.*?</\1\s*>', ' ', raw)
    t = re.sub(r'(?s)<!--.*?-->', ' ', t)
    t = re.sub(r'(?i)<br\s*/?>|</(p|div|tr|li|h\d|table)\s*>', '\n', t)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = _html.unescape(t).replace('\xa0', ' ')
    t = re.sub(r'[ \t\r\f\v]+', ' ', t)
    t = re.sub(r' *\n *', '\n', t)
    return re.sub(r'\n{3,}', '\n\n', t).strip() + '\n'


def cmd_texts(a):
    need('striprtf')
    import importlib
    sr = importlib.import_module('striprtf.striprtf')
    os.makedirs(a.dir, exist_ok=True)
    vsi = read_tsv(a.inp)
    rows = [r for r in vsi if r.get('doc_url')]
    bez_url = [r['doc_id'] for r in vsi if not r.get('doc_url')]
    # 4.5.0 (аудит № 12): повторно — лише TXT (і RTF) тієї самої версії документа з тими самими хешами (маніфест)
    m = manifest_tekstiv(a.dir)
    gotovi_id = {r['doc_id'] for r in rows if tekst_dijsnyi(a.dir, m, r, z_rtf=a.keep_rtf)}
    todo = [r for r in rows if r['doc_id'] not in gotovi_id]
    zastarili = [r['doc_id'] for r in todo if os.path.exists(os.path.join(a.dir, r['doc_id'] + '.txt'))]
    gotovi = len(gotovi_id)
    log(f'З посиланням на текст: {len(rows)}, до завантаження: {len(todo)}'
        + (f' (з них {len(zastarili)} — наявні файли без підтвердження маніфестом: інша версія документа, змінений '
           f'файл чи створені до 4.5.0)' if zastarili else ''))
    ctx = ssl_ctx()

    def get(r):
        err = ''
        for att in range(4):
            try:
                data = urllib.request.urlopen(r['doc_url'], timeout=40, context=ctx).read()
                if len(data) < 300:
                    raise IOError('порожня відповідь')
                raw = data.decode('cp1251', 'replace')
                is_rtf = raw.lstrip().startswith('{\\rtf')
                txt = sr.rtf_to_text(raw, errors='ignore') if is_rtf else html_to_text(raw)
                return r['doc_id'], None, zapysaty_tekst(a.dir, r, txt, data if a.keep_rtf else None, html=not is_rtf)
            except Exception as e:
                err = str(e)[:80]
                if '404' in err:
                    break
                time.sleep(2 * (att + 1))
        return r['doc_id'], err, None

    t = time.time(); fails = []; n = 0
    with ThreadPoolExecutor(a.threads) as ex:
        for i, err, zapys in ex.map(get, todo):
            n += 1
            if zapys:
                m['teksty'][i] = zapys
                m['pdf'].pop(i, None)
            else:
                fails.append((i, err))
                prybraty_tekst(a.dir, m, i)          # стара редакція не лишається замість не отриманої нової
            if n % 500 == 0:
                zberehty_manifest(a.dir, m)
                log(f'  {n}/{len(todo)} за {time.time() - t:.0f} с, помилок {len(fails)}')
    zberehty_manifest(a.dir, m)
    dt = time.time() - t
    log(f'Готово: {n} за {dt:.0f} с ({n / max(dt, 1):.1f} док/с), помилок {len(fails)}')
    if not fails and os.path.exists(os.path.join(a.dir, '_fails.tsv')):
        os.remove(os.path.join(a.dir, '_fails.tsv'))       # перелік помилок попереднього запуску більше не чинний
    if fails:
        with open(os.path.join(a.dir, '_fails.tsv'), 'w', encoding='utf-8') as f:
            for i, e in fails: f.write(f'{i}\t{e}\n')
        log(f'  перелік помилок → {a.dir}/_fails.tsv')
        if len(fails) == n and n:
            log('  Усі завантаження невдалі: можливо, od.reyestr.court.gov.ua заблоковано — запустіть «check».')
        # 4.3.0 (аудит № 25): збої завантаження — у попередження, а не лише в журнал
        uvaga(f'{len(fails)} текстів не завантажено (перелік — {a.dir}/_fails.tsv): висновки за текстом їх не охоплюють')
    zast_fail = sorted(set(zastarili) & {i for i, _ in fails})
    if zast_fail:
        uvaga(f'{len(zast_fail)} наявних текстів попередньої версії вилучено з теки, бо нову версію не завантажено — '
              f'старі редакції не використовуються')
    nep = nepovni_teksty(a.dir, [r['doc_id'] for r in rows if r['doc_id'] in m['teksty']])
    write_tsv(os.path.join(a.dir, '_nepovni.tsv'), ['doc_id', 'prychyna'], sorted(nep.items()))
    if nep:
        uvaga(f'{len(nep)} текстів можуть бути неповними (порожні, дуже короткі чи HTML замість RTF) — перелік у '
              f'{a.dir}/_nepovni.tsv, позначка в Excel; такий текст вважати недоступним, доки не перевірено')
    # 4.6.0 (аудит № 4): тип публікації і придатність для аналізу мотивів — окремо від технічного стану
    dijsni_t, _ = teksty_dijsni(a.dir, rows)
    pub = publikatsii(a.dir, rows, dijsni_t)
    zapysaty_publikatsii(a.dir, pub)
    uvaga_publikatsii(pub, a.dir)
    if bez_url:
        uvaga(f'{len(bez_url)} документів вибірки без посилання на текст (переважно вилучені, status 0) — текстів немає')
    balans = gotovi + (n - len(fails)) + len(fails) == len(rows)
    onovyty_pidsumok(a.inp + '.pidsumok.json', teksty={
        'odynytsia': 'документ (doc_id)', 'vhid': len(vsi), 'z_posylanniam': len(rows), 'bez_posylannia': len(bez_url),
        'vzhe_buly': gotovi, 'zavantazheno_zaraz': n - len(fails), 'pomylky': len(fails),
        'zastarili_zamineno': len(zastarili) - len(zast_fail), 'zastarili_vylucheno': len(zast_fail),
        'pomylky_id': [i for i, _ in fails][:500], 'bez_posylannia_id': bez_url[:500],
        'mozhlyvo_nepovni': len(nep), 'publikatsii': pidsumok_publikatsii(pub), 'balans_zbihaietsia': balans, 'teka': a.dir,
        'manifest': os.path.join(a.dir, MANIFEST), 'vhid_sha256': sha256_failu(a.inp)})


MIN_ZNAKIV = 300   # 3.11: текст коротший — «майже порожній»
MIN_ZNAKIV_HTML = 1000        # 4.1.1: HTML коротший — імовірно обрізаний (2019 р.); довший — повний текст давнього рішення


def nepovni_teksty(dirpath, ids):
    """3.11: {doc_id: причина} для текстів, які варто вважати неповними."""
    res = {}
    for i in ids:
        p = os.path.join(dirpath, i + '.txt')
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8', errors='replace') as f:
            n = len(re.sub(r'\s+', ' ', f.read()).strip())
        if os.path.exists(os.path.join(dirpath, i + '.html.flag')) and n < MIN_ZNAKIV_HTML:
            res[i] = f'HTML замість RTF, лише {n} знаків — перевірити повноту'   # 4.1.1: повний HTML не позначається
        elif n < MIN_ZNAKIV:
            res[i] = f'майже порожній текст ({n} знаків)'
    return res


# ---------------------------------------------------------------- 4.6.0: тип публікації (аудит № 4)
# Технічно справний файл може містити лише вступну й резолютивну частини (ч. 2 ст. 376 КПК, ст. 268 ЦПК, ст. 243 КАС
# тощо). Три окремі ознаки: технічний стан файла (nepovni_teksty), тип публікації (повна / скорочена / не встановлено)
# і придатність для аналізу мотивів (так / ні / не встановлено). Записи не об'єднуються: для скороченої публікації
# пропонується кандидат повного тексту (той самий суд, справа, дата, форма; найбільша схожість резолютивної частини),
# а не «документ тієї самої дати».
_NL = r'(?<![А-ЯІЇЄҐа-яіїєґA-Za-z])'
_MOTYV_SLOVO = r'(?:в|у)\s*с\s*т\s*а\s*н\s*о\s*в\s*и\s*(?:в|л\s*а|л\s*и)'
_REZ_SLOVO = (r'(?:у\s*х\s*в\s*а\s*л\s*и|п\s*о\s*с\s*т\s*а\s*н\s*о\s*в\s*и|з\s*а\s*с\s*у\s*д\s*и|'
              r'в\s*и\s*р\s*і\s*ш\s*и)\s*(?:в|л\s*а|л\s*и)')
# заголовок — слово з двокрапкою або окремим рядком («В С Т А Н О В И В» без двокрапки — у постановах апеляційних судів)
MOTYV_ZAHOL_RE = re.compile(_NL + r'(?:' + _MOTYV_SLOVO + r'\s*:|(?<=\n)[ ]?' + _MOTYV_SLOVO + r'[ ]?(?=\n)|'
                            r'мотивувальн\w*\s+частин\w*|мотиви,?\s+з\s+яких|оцінка\s+(?:суду|аргументів)|'
                            r'позиція\s+(?:верховного\s+)?суду|обставини\s+справи\s*:)', re.I)
REZ_ZAHOL_RE = re.compile(_NL + r'(?:' + _REZ_SLOVO + r'\s*:|(?<=\n)[ ]?' + _REZ_SLOVO + r'[ ]?(?=\n))', re.I)
VSTUP_REZ_RE = re.compile(r'вступн\w*\s+(?:і|та|й)\s+резолютивн\w*\s+частин\w*', re.I)
MYNULE_RE = re.compile(r'проголошен|оголошен|проголоси(?:в|ла|ли)\b|оголоси(?:в|ла|ли)\b', re.I)
UMOVA_RE = re.compile(r'(?<![а-яіїєґ])(?:якщо|у разі|в разі)(?![а-яіїєґ])', re.I)   # роз'яснення порядку оскарження
TEPERISHNIE_RE = re.compile(r'проголошу|оголошу|проголосити|оголосити|376\s*КПК', re.I)
MAIBUTNII_POVNYI_RE = re.compile(
    r'повн\w*\s+(?:текст|рішенн|ухвал|постанов|вирок)\w*[^.]{0,120}?(?:буде|будуть|виготовл\w*ться|склада\w*ться|'
    r'складатиметься|оголос\w*ться|проголос\w*ться)|(?:проголошення|оголошення|виготовлення|складення)\s+повного\s+'
    r'тексту[^.]{0,80}?(?:признач|відклас|о\s*\d{1,2}\s*[:.]\s*\d{2})', re.I)
ARHUMENTY_RE = re.compile(r'відповідно до|оскільки|враховуючи|з огляду на', re.I)
MIN_MOTYVY = 400            # мотивувальна частина коротша — наявність мотивів не встановлено
MOTYVY_KONFLIKT = 1500      # ознака скорочення за такої довгої мотивувальної частини — «не встановлено» (звірити)
SKHOZHIST_KANDYDATA = 0.6   # мінімальна схожість резолютивних частин для кандидата повного тексту
NAZVY_PUBLIKATSII = {'povna': 'повна', 'skorochena': 'скорочена (вступна й резолютивна частини)',
                     'ne_vstanovleno': 'не встановлено'}
NAZVY_PRYDATNOSTI = {'tak': 'так', 'ni': 'ні', 'ne_vstanovleno': 'не встановлено'}


def norm_tekst(tekst):
    """Пробіли в рядку — один, порожні рядки прибрано; межі рядків зберігаються (заголовки без двокрапки)."""
    t = re.sub(r'[^\S\n]+', ' ', tekst or '')
    return '\n' + re.sub(r' ?\n[\s]*', '\n', t).strip() + '\n'


def chastyny_tekstu(t):
    """→ (кінець заголовка мотивувальної частини чи None, початок останнього заголовка резолютивної чи None)."""
    op = None
    for x in REZ_ZAHOL_RE.finditer(t):
        op = x
    op_s = op.start() if op else None
    mh = next((x for x in MOTYV_ZAHOL_RE.finditer(t) if op_s is None or x.start() < op_s), None)
    return (mh.end() if mh else None), op_s, (op.end() if op else None)


def vyd_publikatsii(tekst):
    """4.6.0 (аудит № 4): → {'publikatsiia': povna|skorochena|ne_vstanovleno, 'oznaka', 'motyvy_znakiv', 'zghadky'}.
    Ознака скорочення — теперішній чи інфінітив («проголошує вступну та резолютивну частини»), заголовок у дужках,
    посилання на ч. 2 ст. 376 КПК у тому самому реченні, майбутнє оголошення повного тексту. Минулий час
    («вступну та резолютивну частини проголошено …») — згадка, а не ознака. Ознака всередині довгої мотивувальної
    частини (згадка скороченого оголошення іншого рішення) не враховується."""
    t = norm_tekst(tekst)
    mh, op, op_end = chastyny_tekstu(t)
    motyvy = len(t[mh:op if op is not None else len(t)].strip()) if mh is not None else None
    oznaky, zghadky = [], []

    def rechennia(p, q):
        a_ = max(t.rfind('.', 0, p) + 1, t.rfind('\n', 0, p) + 1, p - 200)
        b_ = min(x_ for x_ in (t.find('.', q), t.find('\n', q), q + 200) if x_ >= 0)
        return t[a_:b_].replace('\n', ' ')

    def vseredyni_motyviv(p):
        return mh is not None and op is not None and mh <= p < op - 400

    for x in VSTUP_REZ_RE.finditer(t):
        r_ = rechennia(x.start(), x.end())
        if mh is not None and op is not None and mh <= x.start() < op and re.search(
                r'цитує|цитата|іншого суду', r_, re.I):
            zghadky.append(r_.strip()[:160])
            continue
        duzhky = t[max(0, x.start() - 3):x.start()].rstrip().endswith('(')
        if (MYNULE_RE.search(r_) and not duzhky) or UMOVA_RE.search(r_):
            continue                    # «проголошено» — про вже проголошене; «якщо … скорочене» — роз'яснення
        if duzhky or TEPERISHNIE_RE.search(r_):
            (zghadky if vseredyni_motyviv(x.start()) else oznaky).append(r_.strip()[:160])
    maibutnii = []
    for x in MAIBUTNII_POVNYI_RE.finditer(t):
        (zghadky if vseredyni_motyviv(x.start()) else maibutnii).append(x.group(0).replace('\n', ' ')[:160])
    res = {'motyvy_znakiv': motyvy, 'zghadky': len(zghadky)}
    # 4.8.0 (рецензія R4, № 53): одна літера чи цифра після «УХВАЛИВ:» не підтверджує завершення — потрібні два слова
    if op_end is None or not re.search(r'[^\W\d_]{2,}\s+[^\W\d_]{2,}', t[op_end:]):
        return dict(res, publikatsiia='ne_vstanovleno', oznaka='немає підтвердженого завершення акта')
    if maibutnii and not oznaky and motyvy is not None and motyvy >= MOTYVY_KONFLIKT:
        # повний текст, у якому лишилася фраза скороченої версії про майбутнє оголошення повного тексту
        return dict(res, publikatsiia='povna', oznaka=f'мотивувальна частина {motyvy} знаків (у тексті лишилася фраза '
                    f'«{maibutnii[0][:60]}…»)')
    oznaky += maibutnii
    if oznaky:
        if motyvy is not None and motyvy >= MOTYVY_KONFLIKT:
            return dict(res, publikatsiia='ne_vstanovleno', oznaka=f'ознака скороченої публікації («{oznaky[0]}») за '
                        f'мотивувальної частини {motyvy} знаків — звірити')
        return dict(res, publikatsiia='skorochena', oznaka=oznaky[0])
    if motyvy is not None and motyvy >= MIN_MOTYVY:
        return dict(res, publikatsiia='povna', oznaka=f'мотивувальна частина {motyvy} знаків')
    if motyvy is None and op is not None and op >= 3000 and ARHUMENTY_RE.search(t[:op]):
        return dict(res, publikatsiia='povna', oznaka=f'без заголовка мотивувальної частини; до резолютивної — {op} знаків')
    return dict(res, publikatsiia='ne_vstanovleno',
                oznaka='мотивувальної частини не знайдено' if motyvy is None else f'мотивувальна частина лише {motyvy} знаків')


def _rezoliutyvna(t):
    t = norm_tekst(t)
    _, _, op_end = chastyny_tekstu(t)
    r_ = t[op_end:] if op_end is not None else t[-800:]
    r_ = re.sub(r'(ОСОБА|ІНФОРМАЦІЯ|АДРЕСА|НОМЕР)_\d+', r'\1', r_)
    return re.findall(r'[0-9a-zа-яіїєґ]+', r_.lower())


def publikatsii(dirpath, rows, dijsni=None):
    """4.6.0 (аудит № 4): {doc_id: запис} для документів з дійсним текстом: технічний стан, тип публікації,
    придатність для аналізу мотивів, кандидати повного тексту для скорочених (лише пропозиція для звірки)."""
    import difflib
    if dijsni is None:
        dijsni = teksty_dijsni(dirpath, rows)[0] if dirpath and os.path.isdir(dirpath) else {}
    nep = nepovni_teksty(dirpath, list(dijsni)) if dijsni else {}
    res, teksty = {}, {}
    for r in rows:
        i = r['doc_id']
        if i not in dijsni or i in res:
            continue
        with open(dijsni[i]['txt'], encoding='utf-8', errors='replace') as fh:
            teksty[i] = fh.read()
        v = vyd_publikatsii(teksty[i])
        tekhn = nep.get(i, 'справний')
        if i in nep:
            v['publikatsiia'] = 'ne_vstanovleno'
        pryd = 'ni' if (i in nep or v['publikatsiia'] == 'skorochena') else \
            ('tak' if v['publikatsiia'] == 'povna' else 'ne_vstanovleno')
        res[i] = dict(v, tekhnichnyi_stan=tekhn, prydatnist_motyvy=pryd, kandydat='', skhozhist='', kandydaty=[])
    po_id = {r['doc_id']: r for r in rows}

    def kl(r):
        return (r.get('court_code') or r.get('court_name') or '', case_key(r.get('cause_num')),
                (r.get('adjudication_date') or '')[:10], r.get('judgment_code') or r.get('judgment_form') or '')

    for i, v in res.items():
        if v['publikatsiia'] != 'skorochena':
            continue
        k_ = kl(po_id[i])
        rs = _rezoliutyvna(teksty[i])
        kand = []
        for j, w in res.items():
            if j == i or w['publikatsiia'] == 'skorochena' or kl(po_id[j]) != k_:
                continue
            kand.append((round(difflib.SequenceMatcher(None, rs, _rezoliutyvna(teksty[j]), autojunk=False).ratio(), 2), j))
        kand.sort(reverse=True)
        v['kandydaty'] = [f'{j} ({s})' for s, j in kand]
        dobri = [(s, j) for s, j in kand if s >= SKHOZHIST_KANDYDATA]
        if len(dobri) == 1 or (len(dobri) > 1 and dobri[0][0] - dobri[1][0] >= 0.1):
            v['kandydat'], v['skhozhist'] = dobri[0][1], dobri[0][0]
        elif dobri:
            v['kandydat'] = 'неоднозначно: ' + ', '.join(f'{j} ({s})' for s, j in dobri[:3])
    return res


def zapysaty_publikatsii(dirpath, pub):
    write_tsv(os.path.join(dirpath, '_publikatsii.tsv'),
              ['doc_id', 'tekhnichnyi_stan', 'publikatsiia', 'prydatnist_motyvy', 'oznaka', 'motyvy_znakiv',
               'kandydat_povnoho_tekstu', 'skhozhist_rezoliutyvnoi', 'usi_kandydaty'],
              [[i, v['tekhnichnyi_stan'], NAZVY_PUBLIKATSII[v['publikatsiia']], NAZVY_PRYDATNOSTI[v['prydatnist_motyvy']],
                v['oznaka'], '' if v['motyvy_znakiv'] is None else v['motyvy_znakiv'], v['kandydat'], v['skhozhist'],
                '; '.join(v['kandydaty'])] for i, v in sorted(pub.items())])


def pidsumok_publikatsii(pub):
    po = {k: sorted(i for i, v in pub.items() if v['publikatsiia'] == k) for k in NAZVY_PUBLIKATSII}
    return {'odynytsia': 'документ (doc_id) з дійсним текстом', 'perevireno': len(pub),
            'povna': len(po['povna']), 'skorochena': len(po['skorochena']), 'ne_vstanovleno': len(po['ne_vstanovleno']),
            'prydatni_dlia_motyviv': sum(v['prydatnist_motyvy'] == 'tak' for v in pub.values()),
            'skorocheni_id': po['skorochena'][:500], 'ne_vstanovleno_id': po['ne_vstanovleno'][:500],
            'kandydaty_povnoho_tekstu': {i: v['kandydat'] for i, v in pub.items() if v['publikatsiia'] == 'skorochena'},
            'balans_zbihaietsia': sum(len(x) for x in po.values()) == len(pub)}


def uvaga_publikatsii(pub, dirpath):
    s = [i for i, v in pub.items() if v['publikatsiia'] == 'skorochena']
    nv = [i for i, v in pub.items() if v['publikatsiia'] == 'ne_vstanovleno' and v['tekhnichnyi_stan'] == 'справний']
    if s:
        z_kand = sum(bool(pub[i]['kandydat']) and not pub[i]['kandydat'].startswith('неоднозначно') for i in s)
        uvaga(f'{len(s)} скорочених публікацій (лише вступна й резолютивна частини): резолютивну частину читати можна, '
              f'висновок про відсутність мотивів — ні; кандидата повного тексту запропоновано для {z_kand} (схожість '
              f'резолютивної частини, той самий суд, справа, дата й форма) — {dirpath}/_publikatsii.tsv; записи не '
              f'об\'єднано, дві публікації одного акта — не дві процесуальні події: звірити')
    if nv:
        uvaga(f'{len(nv)} текстів — наявність мотивувальної частини автоматично не встановлено (_publikatsii.tsv): для '
              f'висновку про мотиви відкрити повний текст')


# ---------------------------------------------------------------- grep
def cmd_grep(a):
    rx = re.compile(a.pattern, 0 if a.case_sensitive else re.I)
    rows = read_tsv(a.inp)
    out, keep = [], []
    no_text = 0
    dijsni, _ = teksty_dijsni(a.dir, rows)          # 4.5.0 (аудит № 12): лише тексти поточної версії документів
    for r in rows:
        if r['doc_id'] not in dijsni:
            no_text += 1
            continue
        p = dijsni[r['doc_id']]['txt']
        t = re.sub(r'\s+', ' ', open(p, encoding='utf-8', errors='replace').read())
        ms = list(rx.finditer(t))
        if a.invert:
            if not ms:
                keep.append(r)
            continue
        if not ms:
            continue
        keep.append(dict(r, hits=str(len(ms)), snippet=' … '.join(t[max(0, m.start() - a.context):m.end() + a.context] for m in ms[:3])))
        for m in ms[:a.max_per_doc]:
            out.append([r['doc_id'], r.get('cause_num', ''), r.get('adjudication_date', ''), r.get('judgment_form', ''),
                        m.group(0), t[max(0, m.start() - a.context):m.end() + a.context], r.get('web_url', '')])
    write_tsv(a.out, ['doc_id', 'cause_num', 'adjudication_date', 'judgment_form', 'match', 'fragment', 'web_url'], out)
    # 4.6.0 (аудит № 4): «збігу немає» в скороченій публікації, тексті з невстановленою мотивувальною частиною чи
    # технічно сумнівному тексті не доводить відсутності фрагмента в повному акті
    pub = publikatsii(a.dir, rows, dijsni)
    sumnivni = {i for i, v in pub.items() if v['prydatnist_motyvy'] != 'tak'}
    zi_zbihom = {k['doc_id'] for k in keep} if not a.invert else {r['doc_id'] for r in rows if r['doc_id'] in dijsni} - {k['doc_id'] for k in keep}
    bez_zbihu_sumn = sorted(i for i in dijsni if i not in zi_zbihom and i in sumnivni)
    fn = a.out + '.docs.neperevireni.tsv'
    prybraty(fn)
    if a.invert and bez_zbihu_sumn:                  # негативний результат — лише за придатними текстами
        vidk = set(bez_zbihu_sumn)
        write_tsv(fn, ['doc_id', 'cause_num', 'adjudication_date', 'judgment_form', 'publikatsiia', 'tekhnichnyi_stan',
                       'oznaka', 'kandydat_povnoho_tekstu', 'web_url'],
                  [[k['doc_id'], k.get('cause_num', ''), k.get('adjudication_date', ''), k.get('judgment_form', ''),
                    NAZVY_PUBLIKATSII[pub[k['doc_id']]['publikatsiia']], pub[k['doc_id']]['tekhnichnyi_stan'],
                    pub[k['doc_id']]['oznaka'], pub[k['doc_id']]['kandydat'], k.get('web_url', '')]
                   for k in keep if k['doc_id'] in vidk])
        keep = [k for k in keep if k['doc_id'] not in vidk]
        uvaga(f'--invert: {len(vidk)} документів без збігу — скорочені публікації, тексти з невстановленою '
              f'мотивувальною частиною чи технічно сумнівні: у результат «без збігу» не включено (відсутність фрагмента '
              f'не встановлено) → {fn}')
    elif bez_zbihu_sumn:
        uvaga(f'{len(bez_zbihu_sumn)} документів без збігу — скорочені публікації чи тексти з невстановленою '
              f'мотивувальною частиною (_publikatsii.tsv): відсутність фрагмента в повному акті не встановлено')
    # завжди перезаписуємо: інакше після пошуку без збігів лишався б файл попереднього пошуку
    cols = list(keep[0].keys()) if keep else (list(rows[0].keys()) if rows else ['doc_id']) + ([] if a.invert else ['hits', 'snippet'])
    write_tsv(a.out + '.docs.tsv', cols, [[k.get(c, '') for c in cols] for k in keep])
    if os.path.exists(a.inp + '.dzherela.txt'):
        shutil.copy(a.inp + '.dzherela.txt', a.out + '.docs.tsv.dzherela.txt')
    else:                                            # 4.5.0 (№ 12): джерела попереднього пошуку не лишаються
        prybraty(a.out + '.docs.tsv.dzherela.txt')
    log(f'Документів зі збігом{" (інвертовано: без збігу)" if a.invert else ""}: {len(keep)} з {len(rows)}; '
        f'фрагментів: {len(out)} → {a.out}; документи → {a.out}.docs.tsv' + (f'; без тексту: {no_text}' if no_text else ''))
    # 4.3.0 (аудит № 25): підсумок етапу — скільки документів перевірено і скільки ні (без тексту, можливо неповні)
    bez = [r['doc_id'] for r in rows if r['doc_id'] not in dijsni]
    nep = nepovni_teksty(a.dir, list(dijsni)) if os.path.isdir(a.dir) else {}
    if bez:
        uvaga(f'{len(bez)} документів вибірки без тексту — пошук їх не охоплює; «збігів немає» стосується лише '
              f'{len(rows) - len(bez)} документів з текстом')
    if nep:
        uvaga(f'{len(nep)} текстів можуть бути неповними (_nepovni.tsv) — відсутність збігу в них не доводить відсутності '
              f'відповідного фрагмента в повному тексті')
    pid = {'versiia': VERSION, 'komanda': 'grep', 'chas': kyiv_now().strftime('%d.%m.%Y %H:%M'), 'pattern': a.pattern,
           'invert': bool(a.invert), 'odynytsia': 'документ (doc_id)', 'vhid': len(rows), 'perevireno_z_tekstom': len(rows) - len(bez),
           'bez_tekstu_id': bez[:500], 'mozhlyvo_nepovni_id': sorted(nep)[:500], 'zi_zbihom': len(keep),
           'publikatsii': pidsumok_publikatsii(pub), 'bez_zbihu_ne_vstanovleno_id': bez_zbihu_sumn[:500],
           'vyklucheno_z_invert': len(bez_zbihu_sumn) if a.invert else 0,
           'balans_zbihaietsia': len(keep) + (len(rows) - len(bez) - len(keep)) + len(bez) == len(rows),
           'poperedzhennia': list(UVAGA)}
    json.dump(pid, open(a.out + '.docs.tsv.pidsumok.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- report
def _data(v):
    import datetime as dt
    try:
        return dt.date.fromisoformat((v or '')[:10])
    except ValueError:
        return None


def xlsx_report(rows, path, sources=None, dirpath=None):
    need('openpyxl')
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    from openpyxl.utils import get_column_letter
    # 3.11: дати — справжні дати Excel; затримка надсилання до реєстру; дата оприлюднення; позначка неповного тексту
    # 4.6.0 (аудит № 20): різниця дат — «днів від ухвалення до надходження», а не «затримка надсилання»
    cols = [('№', None, 6), ('Дата ухвалення', 'adjudication_date', 12), ('Дата надходження', 'receipt_date', 12),
            ('Днів від ухвалення до надходження', '_zatrymka', 13), ('Дата оприлюднення', 'date_publ', 12),
            ('Суд', 'court_name', 32), ('Суддя-доповідач', 'judge', 24), ('Форма', 'judgment_form', 14),
            ('Вид судочинства', 'justice_kind_name', 16), ('Категорія', 'category_name', 40), ('Номер справи', 'cause_num', 18),
            ('Посилання', 'web_url', 14), ('Статус', 'status', 8), ('doc_id', 'doc_id', 11)]
    dijsni = teksty_dijsni(dirpath, rows)[0] if dirpath and os.path.isdir(dirpath) else {}
    nep = nepovni_teksty(dirpath, list(dijsni)) if dijsni else {}
    pub = publikatsii(dirpath, rows, dijsni) if dijsni else {}
    if dirpath and os.path.isdir(dirpath):
        cols.append(('Текст', '_tekst', 28))
        # 4.6.0 (аудит № 4): тип публікації і придатність для аналізу мотивів — окремо від технічного стану
        cols += [('Публікація', '_publ', 22), ('Придатний для аналізу мотивів', '_motyvy', 14),
                 ('Імовірний повний текст (звірити)', '_kand', 18)]
    if rows and 'hits' in rows[0]:
        cols += [('Збігів', 'hits', 8), ('Фрагмент', 'snippet', 60)]
    DATY = {'adjudication_date', 'receipt_date', 'date_publ'}
    wb = Workbook()
    ws = wb.active
    ws.title = 'Реєстр'
    ws.append([c[0] for c in cols])
    keys = [c[1] for c in cols]
    for i, r in enumerate(rows, 1):
        d1, d2 = _data(r.get('adjudication_date')), _data(r.get('receipt_date'))
        extra = {'_zatrymka': (d2 - d1).days if d1 and d2 else None}
        if dirpath:
            ok = r['doc_id'] in dijsni
            extra['_tekst'] = nep.get(r['doc_id']) or ('є' if ok else 'немає (не завантажено або вилучено)')
            v = pub.get(r['doc_id'])
            extra['_publ'] = NAZVY_PUBLIKATSII[v['publikatsiia']] if v else ''
            extra['_motyvy'] = NAZVY_PRYDATNOSTI[v['prydatnist_motyvy']] if v else 'ні (тексту немає)'
            extra['_kand'] = v['kandydat'] if v else ''
        vals = []
        for k in keys[1:]:
            v = extra[k] if k in extra else r.get(k, '')
            if k in DATY:
                v = _data(v) or v
            elif k == 'web_url':
                w = r.get('web_url') or ''
                v = ('пошук на сайті' if 'reg_numb=' in w else 'відкрити') if w else ('текст (od.reyestr)' if r.get('doc_url') else '')
            vals.append(v)
        ws.append([i] + vals)
        cell = ws.cell(row=i + 1, column=keys.index('web_url') + 1)
        if r.get('web_url') or r.get('doc_url'):
            cell.hyperlink = r.get('web_url') or r.get('doc_url')
        cell.font = Font(color='0563C1', underline='single')
        for k in DATY:
            if k in keys:
                ws.cell(row=i + 1, column=keys.index(k) + 1).number_format = 'DD.MM.YYYY'
    for j, (_, _, wdt) in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(j)].width = wdt
    def shapka(sheet):
        for c in sheet[1]:
            c.font = Font(bold=True)
            c.fill = PatternFill('solid', fgColor='DDEBF7')
            c.alignment = Alignment(wrap_text=True, vertical='center')
        sheet.freeze_panes = 'A2'
        sheet.auto_filter.ref = sheet.dimensions
    shapka(ws)
    # 3.11: аркуш «Справи» — ланцюжок інстанцій за номером справи
    sp = obiednaty_spravy(rows)                       # 4.5.0 (№ 10): без суперечливих суфіксів і видів
    s2 = wb.create_sheet('Справи')
    s2.append(['Номер справи', 'Документів', 'Перша дата ухвалення', 'Остання дата ухвалення', 'Суди (за першою появою)',
               'Судді-доповідачі', 'Найбільше днів від ухвалення до надходження', 'Написання номера в реєстрі'])
    for k, rs in sorted(sp.items(), key=lambda x: min((r.get('adjudication_date') or '') for r in x[1])):
        ds = sorted(r.get('adjudication_date') or '' for r in rs)
        sudy = list(dict.fromkeys(r.get('court_name') or r.get('court_code', '') for r in sorted(rs, key=lambda r: r.get('adjudication_date') or '')))
        suddi = list(dict.fromkeys(r.get('judge', '') for r in sorted(rs, key=lambda r: r.get('adjudication_date') or '')))
        zt = [(_data(r.get('receipt_date')) - _data(r.get('adjudication_date'))).days for r in rs
              if _data(r.get('receipt_date')) and _data(r.get('adjudication_date'))]
        s2.append([rs[0].get('cause_num', k), len(rs), _data(ds[0]), _data(ds[-1]), ' → '.join(sudy), '; '.join(suddi),
                   max(zt) if zt else None, '; '.join(dict.fromkeys(r.get('cause_num', '') for r in rs))])
        for c in (3, 4):
            s2.cell(row=s2.max_row, column=c).number_format = 'DD.MM.YYYY'
    for j, wdt in enumerate((20, 11, 12, 12, 60, 40, 12, 30), 1):
        s2.column_dimensions[get_column_letter(j)].width = wdt
    shapka(s2)
    if sources:
        s = wb.create_sheet('Джерела')
        for line in sources:
            s.append(line.rstrip('\n').split('\t'))
        s.append([])
        s.append(['Примітка', 'Суддя — суддя-доповідач за метаданими реєстру; у текстах рішень ПІБ суддів знеособлено. '
                  'Днів від ухвалення до надходження — різниця дат реєстру (не встановлена затримка надсилання: дата ухвалення ≠ дата повного тексту, дата надходження ≠ дата надсилання).'])
        s.column_dimensions['A'].width = 12
        s.column_dimensions['B'].width = 80
    wb.properties.creator = AUTHOR
    wb.properties.title = 'Реєстр судових рішень (ЄДРСР)'
    tekst_bez_formul(wb)
    tmp = f'{path}.{os.getpid()}.tmp.xlsx'                 # 4.5.0 (№ 12): атомарна заміна
    try:
        wb.save(tmp)
        os.replace(tmp, path)
    finally:
        prybraty(tmp)
    log(f'Excel: {len(rows)} рядків, {len(sp)} справ → {path}')


def pdf_report(rows, dirpath, path):
    """4.5.0 (аудит № 12): джерело PDF — лише RTF чи TXT, підтверджені маніфестом для поточної версії документа;
    проміжний <тека>/_pdf/<id>.pdf — повторно лише за того самого SHA-256 джерела; перетворення — у тимчасову теку,
    перевірка й заміна; зведений PDF — через тимчасовий файл."""
    need('pypdf')
    from pypdf import PdfWriter, PdfReader
    soffice = shutil.which('soffice') or shutil.which('libreoffice')
    if not soffice:
        log('PDF не створено: немає LibreOffice (soffice). Встановіть його або обмежтеся Excel.')
        return
    tmp = os.path.join(dirpath, '_pdf')
    os.makedirs(tmp, exist_ok=True)
    m = manifest_tekstiv(dirpath)
    dijsni, _ = teksty_dijsni(dirpath, rows)
    srcs, missing, dzh_sha = [], [], {}
    for r in rows:
        i = r['doc_id']
        t = dijsni.get(i)
        if not t:
            missing.append(i); continue
        src, dzh_sha[i] = (t['rtf'], t['rtf_sha']) if t['rtf'] else (t['txt'], t['txt_sha'])
        e, pp = m['pdf'].get(i), os.path.join(tmp, i + '.pdf')
        if e and e.get('z') == dzh_sha[i] and os.path.exists(pp) and sha256_failu(pp) == e.get('pdf'):
            continue
        prybraty(pp)                                  # застарілий проміжний PDF не використовується
        m['pdf'].pop(i, None)
        srcs.append((i, src))
    t = time.time()
    nova = os.path.join(tmp, f'.novi_{os.getpid()}')
    ne_vdalosia = []
    try:
        for k in range(0, len(srcs), 100):
            shutil.rmtree(nova, ignore_errors=True)
            os.makedirs(nova)
            chastyna = srcs[k:k + 100]
            subprocess.run([soffice, '--headless', '--norestore', '-env:UserInstallation=file:///tmp/lo_edrsr', '--convert-to',
                            'pdf', '--outdir', nova] + [s_ for _, s_ in chastyna],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3600)
            for i, s_ in chastyna:
                np_ = os.path.join(nova, os.path.splitext(os.path.basename(s_))[0] + '.pdf')
                try:
                    if not len(PdfReader(np_).pages):
                        raise ValueError('порожній PDF')
                except Exception:
                    ne_vdalosia.append(i); continue
                os.replace(np_, os.path.join(tmp, i + '.pdf'))
                m['pdf'][i] = {'z': dzh_sha[i], 'pdf': sha256_failu(os.path.join(tmp, i + '.pdf'))}
            log(f'  PDF: {min(k + 100, len(srcs))}/{len(srcs)} за {time.time() - t:.0f} с')
    finally:
        shutil.rmtree(nova, ignore_errors=True)
        zberehty_manifest(dirpath, m)
    w = PdfWriter()
    n = 0
    for r in rows:
        i = r['doc_id']
        if i in missing or i in ne_vdalosia or i not in m['pdf']:
            continue
        start = len(w.pages)
        for pg in PdfReader(os.path.join(tmp, i + '.pdf')).pages:
            w.add_page(pg)
        w.add_outline_item(f"{r.get('adjudication_date', '')} · {r.get('judgment_form', '')} · {r.get('cause_num', '')} · {i}", start)
        n += 1
    w.add_metadata({'/Author': AUTHOR, '/Title': 'Тексти судових рішень (ЄДРСР)'})
    import io as _io
    buf = _io.BytesIO()
    w.write(buf)
    atomarno(path, buf.getvalue())
    lost = len(rows) - n - len(missing)
    log(f'PDF: {n} документів, {len(w.pages)} сторінок → {path}' + (f'; без тексту: {len(missing)}' if missing else '')
        + (f'; НЕ перетворено в PDF (LibreOffice): {lost}' if lost else ''))
    if missing or lost:                         # 4.3.0 (аудит № 25): втрати PDF — у попередження й підсумок
        uvaga(f'PDF містить {n} з {len(rows)} документів: без тексту — {len(missing)}, не перетворено — {lost}')
    return {'odynytsia': 'документ (doc_id)', 'vhid': len(rows), 'u_pdf': n, 'storinok': len(w.pages),
            'bez_tekstu_id': missing[:500], 'ne_peretvoreno': lost, 'peretvoreno_zaraz': len(srcs) - len(ne_vdalosia),
            'povtorno_za_heshem': n - (len(srcs) - len(ne_vdalosia))}


def cmd_report(a):
    rows = read_tsv(a.inp)
    src = a.inp + '.dzherela.txt'
    sources = open(src, encoding='utf-8').readlines() if os.path.exists(src) else None
    if not a.pdf and a.xlsx:                     # 4.8.0 (рецензія R4, № 55): PDF попереднього запуску не лишається в підсумку
        onovyty_pidsumok(a.inp + '.pidsumok.json', pdf={'stan': 'не запитано'}, manifest_zapusku={'stvoreno': {}})
    stvoreno = {}
    if a.xlsx:
        xlsx_report(rows, a.xlsx, sources, a.dir)
        stvoreno[a.xlsx] = sha256_failu(a.xlsx)
    if a.pdf:
        pdf = None
        path_pid = a.inp + '.pidsumok.json'
        onovyty_pidsumok(path_pid, pdf={'stan': 'не завершено'}, manifest_zapusku={'stvoreno': {}})
        if len(rows) > 2000 and not a.force:
            log(f'PDF на {len(rows)} документів буде дуже великим; додайте --force або звузьте вибірку (напр. через grep).')
        else:
            pdf = pdf_report(rows, a.dir, a.pdf)
        if pdf is None:
            reason = 'перевищено ліміт' if len(rows) > 2000 and not a.force else 'перетворення відсутнє або невдале'
            uvaga('PDF не створено — ' + reason)
            onovyty_pidsumok(path_pid, pdf={'stan': 'не створено', 'prychyna': reason, 'vhid': len(rows),
                                           'u_pdf': 0, 'storinok': 0, 'propushcheni_id': [r['doc_id'] for r in rows]})
        else:
            onovyty_pidsumok(path_pid, pdf=pdf)
        if pdf is None and os.path.exists(a.pdf):      # 4.5.0 (№ 12): PDF попереднього запуску не видається за новий
            os.remove(a.pdf)
            uvaga(f'PDF цього запуску не створено — файл {a.pdf} попереднього запуску видалено')
        elif pdf is not None:
            stvoreno[a.pdf] = sha256_failu(a.pdf)
    if os.path.exists(a.inp + '.pidsumok.json'):       # 4.5.0 (№ 12): маніфест запуску — вхід і створені файли
        onovyty_pidsumok(a.inp + '.pidsumok.json', manifest_zapusku={
            'chas': kyiv_now().strftime('%Y-%m-%dT%H:%M:%S'), 'vhid': {a.inp: sha256_failu(a.inp)},
            'teksty': os.path.join(a.dir, MANIFEST), 'stvoreno': stvoreno})


def cmd_all(a):
    a.out = a.name + '.tsv'
    # 4.5.0 (аудит № 12): результати попереднього запуску з тією самою назвою прибираються до початку — у теці
    # лишаються тільки файли цього запуску (нульова вибірка не повертає старих XLSX і PDF)
    stari = [f for f in (a.name + '.xlsx', a.name + '.pdf', a.out, a.out + '.pidsumok.json', a.out + '.dzherela.txt')
             if os.path.exists(f)]
    prybraty(*stari)
    if stari:
        log(f'Прибрано результати попереднього запуску: {", ".join(stari)}')
    cmd_meta(a)
    n = len(read_tsv(a.out, dani=False)) if os.path.exists(a.out) else 0
    if not n:
        return
    a.inp, a.dir = a.out, a.name + '_texts'
    a.keep_rtf = not a.no_pdf
    cmd_texts(a)
    a.xlsx = a.name + '.xlsx'
    a.pdf = None if a.no_pdf else a.name + '.pdf'
    cmd_report(a)


# ---------------------------------------------------------------- zatrymka (4.1)
def _dni(d1, d2):
    import datetime as dt
    try:
        return (dt.date.fromisoformat(d2[:10]) - dt.date.fromisoformat(d1[:10])).days
    except (TypeError, ValueError):
        return None


def _stat(xs, porih):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return {'dokumentiv': 0}
    def q(p):
        i = (len(xs) - 1) * p
        lo = int(i)
        return round(xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (i - lo), 1)
    return {'dokumentiv': len(xs), 'mediana': q(0.5), 'p90': q(0.9), 'max': xs[-1],
            'chastka_ponad_porih': round(100 * sum(x > porih for x in xs) / len(xs), 1)}


def cmd_zatrymka(a):
    """Затримка надсилання до реєстру (дата надходження − дата ухвалення) по судді на тлі суду: медіана, 90-й
    перцентиль, максимум, частка понад поріг; рейтинг суддів суду; топ документів судді. Вибірка суду — як у meta
    (з індексу, якщо є), без фільтра судді; суддю зіставляє judge_match."""
    if not (a.court or a.court_name):
        sys.exit('Задайте суд (--court або --court-name): затримку судді порівнюють із судом.')
    if not a.judge:
        sys.exit('Задайте --judge.')
    osnova = re.sub(r'\.(tsv|xlsx)$', '', a.out)
    suddia, a.judge = a.judge, None
    a.out = osnova + '.sud.tsv'
    cmd_meta(a)
    rows = read_tsv(a.out)
    for r in rows:
        r['_z'] = _dni(r.get('adjudication_date'), r.get('receipt_date'))
    nezvazh = [r for r in rows if r['_z'] is None or r['_z'] < 0]
    rows = [r for r in rows if r not in nezvazh]
    zapysy = {}
    for r in rows:
        zapysy.setdefault(r['judge'], []).append(r)
    # 4.4.0 (аудит № 7): до вибірки судді — лише точний чи скорочений збіг; неповний — окремо, без рейтингу
    riv = {v: riven_zapytu(suddia, v) for v in zapysy}
    svoi = {v for v in zapysy if riv[v] in SYLNI_PIB}
    nepovni = sorted((v for v in zapysy if riv[v] == 'nepovnyi'), key=lambda v: -len(zapysy[v]))
    if not svoi:
        sys.exit(f'Суддю «{suddia}» у вибірці суду не знайдено ({len(rows)} документів)'
                 + (f'; лише неповні збіги ПІБ: {"; ".join(nepovni[:6])} — вкажіть ініціали чи повне ПІБ' if nepovni else '')
                 + '. Перевірте ПІБ, суд і період.')
    log('Записи ПІБ судді, що збіглися (перевірте, чи це одна особа):')
    for v in sorted(svoi, key=lambda v: -len(zapysy[v])):
        log(f'  {len(zapysy[v]):>6}  {v}  [{NAZVY_RIVNIV[riv[v]]}]')
    # групи суддів суду: запис — у групі, лише якщо збігається з кожним її членом точно чи скорочено
    hrupy_p = hrupuvaty_pib(sorted(zapysy, key=lambda v: -len(zapysy[v])))
    hrupy = [g['zapysy'] for g in hrupy_p]
    tsia_neodnoznachna = bool(nepovni) or len({id(g) for g in hrupy_p for v in svoi if v in g['zapysy']}) > 1
    if nepovni:
        uvaga('неповний збіг ПІБ (лише прізвище чи частина ініціалів) — не враховано в показниках судді: '
              + '; '.join(f'{v} — {len(zapysy[v])}' for v in nepovni[:8])
              + '. Особу не встановлено однозначно: місце в рейтингу не обчислюється')
    elif tsia_neodnoznachna:
        uvaga('записи ПІБ судді не збігаються між собою точно чи скорочено — особу не встановлено однозначно: місце в '
              'рейтингу не обчислюється')
    p = a.porih
    sv = [r for v in svoi for r in zapysy[v]]
    inshi = [r for r in rows if r['judge'] not in svoi]
    st_s, st_i = _stat([r['_z'] for r in sv], p), _stat([r['_z'] for r in inshi], p)
    st_sud = _stat([r['_z'] for r in rows], p)
    # 4.6.0 (аудит № 19): один поріг для всіх — місце лише групам із ≥ min_dok документів (зокрема й цьому судді);
    # місце — за медіаною, однакова медіана — однакове місце (p90 лише впорядковує рядки в межах місця)
    rejt, mali = [], []
    for g in hrupy:
        xs = [r['_z'] for v in g for r in zapysy[v]]
        zap = {'suddia': g[0], 'zapysy_pib': '; '.join(g), **_stat(xs, p), 'tsei': bool(set(g) & svoi), 'misce': None}
        if len(xs) >= a.min_dok:
            rejt.append(zap)
        elif zap['tsei']:
            mali.append(zap)
    rejt.sort(key=lambda x: (-(x.get('mediana') or 0), -(x.get('p90') or 0), x['suddia']))
    for i, x in enumerate(rejt):
        x['misce'] = rejt[i - 1]['misce'] if i and x.get('mediana') == rejt[i - 1].get('mediana') else i + 1
    tsei_r = next((x for x in rejt if x['tsei']), None)
    malo = tsei_r is None and bool(mali)
    misce = None if (tsia_neodnoznachna or tsei_r is None) else tsei_r['misce']
    rivni = sum(1 for x in rejt if tsei_r and x.get('mediana') == tsei_r.get('mediana')) if tsei_r else 0
    if malo:
        uvaga(f'у судді {mali[0]["dokumentiv"]} документів — менше порогу {a.min_dok}: місце в рейтингу не '
              f'обчислюється (показники наведено без місця)')
    top = sorted(sv, key=lambda r: -r['_z'])[:a.top]
    # помісячно
    mis = {}
    for r in sv:
        mis.setdefault(r['adjudication_date'][:7], []).append(r['_z'])
    misi = {}
    for r in inshi:
        misi.setdefault(r['adjudication_date'][:7], []).append(r['_z'])
    pomis = [{'misiats': m, **{f's_{k}': v for k, v in _stat(mis[m], p).items()},
              **{f'i_{k}': v for k, v in _stat(misi.get(m, []), p).items()}} for m in sorted(mis)]
    # 4.6.0 (аудит № 20): показник — дні від ухвалення до надходження до реєстру; пізні надходження останніх місяців
    # ще можуть бути невідомі (межа даних — найпізніша дата надходження у вибірці суду)
    import datetime as dt
    mezha_d = max((r['receipt_date'][:10] for r in rows if r.get('receipt_date')), default='')
    p90_sud = st_sud.get('p90') or 0
    nepovni_mis = []
    if mezha_d:
        md = dt.date.fromisoformat(mezha_d)
        for x in pomis:
            r_, m_ = map(int, x['misiats'].split('-'))
            kin = (dt.date(r_ + (m_ == 12), m_ % 12 + 1, 1) - dt.timedelta(days=1))
            x['povnota'] = ('неповний: пізні надходження ще можуть бути невідомі' if (md - kin).days < p90_sud else 'так')
            if x['povnota'] != 'так':
                nepovni_mis.append(x['misiats'])
    log('')
    log(f'Дні від ухвалення до надходження до реєстру (дата надходження − дата ухвалення), поріг {p} дн.:')
    for naz, st in (('суддя', st_s), ('інші судді суду', st_i), ('суд загалом', st_sud)):
        if st['dokumentiv']:
            log(f"  {naz:<16} док. {st['dokumentiv']:>6}  медіана {st['mediana']:>6}  p90 {st['p90']:>6}  "
                f"макс. {st['max']:>5}  понад {p} дн.: {st['chastka_ponad_porih']} %")
    if tsia_neodnoznachna:
        log('  місце судді в рейтингу не обчислено: неоднозначна ідентифікація за ПІБ')
    elif malo:
        log(f'  місце судді в рейтингу не обчислено: менше {a.min_dok} документів')
    if misce:
        log(f'  місце судді за медіаною серед {len(rejt)} суддів суду із ≥{a.min_dok} док. (від найбільшої медіани; '
            f'однакова медіана — однакове місце): {misce}' + (f' (разом з {rivni - 1} суддями з тією самою медіаною)'
                                                              if rivni > 1 else ''))
    if nezvazh:
        uvaga(f'{len(nezvazh)} документів без дати або з датою надходження раніше ухвалення — не враховано')
    pid_sud = {}
    try:
        with open(a.out + '.pidsumok.json', encoding='utf-8') as fh:
            pid_sud = json.load(fh)
        if not isinstance(pid_sud, dict):
            raise ValueError('не словник')
    except Exception as e:
        pid_sud = {}
        uvaga(f'підсумок вибірки суду {a.out}.pidsumok.json непридатний ({str(e)[:60]}) — джерела не перенесено')
    vyl_sud = pid_sud.get('vylucheno_status0')
    if vyl_sud:
        uvaga(f'{vyl_sud} документів суду за цими умовами вилучено з доступу (status 0) — у показники не увійшли')
    if not (getattr(a, 'kind', None) or getattr(a, 'form', None)):
        uvaga('показники охоплюють усі види судочинства й форми рішень разом: для порівняння судді з іншими суддями '
              'дивіться аркуш «За видом і формою» або задайте --kind і --form')
    if nepovni_mis:
        uvaga(f'межа даних — надходження до {mezha_d}: для місяців ухвалення {", ".join(nepovni_mis)} пізні надходження '
              f'(понад p90 суду, {p90_sud} дн.) ще можуть бути невідомі — менші показники не означають поліпшення')
    uvaga('показник — дні від ухвалення до надходження до реєстру, а не встановлена затримка надсилання судом: дата '
          'ухвалення — не дата складення повного тексту (вироки, рішення зі скороченим проголошенням), дата надходження — '
          'не дата фактичного надсилання; висновок про порушення строку чи причини інтервалу — лише після звірки з '
          'текстом (дата повного тексту) і з даними про надсилання у топ-документах')
    za_vydom = []
    for kv in sorted({(r.get('justice_kind_name') or '', r.get('judgment_form') or '') for r in sv}):
        xs_s = [r['_z'] for r in sv if (r.get('justice_kind_name') or '', r.get('judgment_form') or '') == kv]
        xs_i = [r['_z'] for r in inshi if (r.get('justice_kind_name') or '', r.get('judgment_form') or '') == kv]
        za_vydom.append({'vyd': kv[0], 'forma': kv[1], 'suddia': _stat(xs_s, p), 'inshi': _stat(xs_i, p)})
    tsv = osnova + '.tsv'
    with open(tsv, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['dniv_vid_ukhvalennia_do_nadkhodzhennia'] + OUT_COLS_Z)
        for r in sorted(sv, key=lambda r: -r['_z']):
            w.writerow([r['_z']] + [r.get(c, '') for c in OUT_COLS_Z])
    xlsx = osnova + '.xlsx'
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
        wb = Workbook()
        ws = wb.active
        ws.title = 'Підсумок'
        ws.append(['Показник', 'Суддя', 'Інші судді суду', 'Суд загалом'])
        ws.append(['Показник: дні від ухвалення до надходження до реєстру'])
        for k, naz in (('dokumentiv', 'Документів'), ('mediana', 'Медіана, днів'), ('p90', '90-й перцентиль, днів'),
                       ('max', 'Максимум, днів'), ('chastka_ponad_porih', f'Частка понад {p} дн., %')):
            ws.append([naz, st_s.get(k), st_i.get(k), st_sud.get(k)])
        ws.append([])
        ws.append(['Суддя (записи ПІБ)', '; '.join(sorted(svoi))])
        ws.append(['Місце за медіаною серед суддів суду', f'{misce} з {len(rejt)}' + (
                   f' (однакова медіана ще в {rivni - 1} суддів — однакове місце)' if rivni > 1 else '') if misce else
                   ('не обчислено: неоднозначна ідентифікація за ПІБ' if tsia_neodnoznachna else
                    f'не обчислено: менше {a.min_dok} документів' if malo else '—')])
        ws.append(['Правило рейтингу', f'місце — лише суддям із ≥{a.min_dok} документів; за медіаною; однакова медіана — '
                   f'однакове місце; p90 — лише порядок рядків'])
        ws.append(['Період ухвалення', f"{min(r['adjudication_date'] for r in sv)} – {max(r['adjudication_date'] for r in sv)}"])
        ws.append(['Межа даних (найпізніше надходження)', mezha_d])
        ws.append(['Застереження', 'Різниця дат, а не встановлена затримка надсилання: дата ухвалення ≠ дата повного '
                   'тексту, дата надходження ≠ дата надсилання; звіряти топ-документи з текстом; порівнювати співмірні '
                   'види судочинства і форми (аркуш «За видом і формою»)'])
        ws['A1'].font = ws['B1'].font = ws['C1'].font = ws['D1'].font = Font(bold=True)
        ws.column_dimensions['A'].width = 38
        for c in 'BCD':
            ws.column_dimensions[c].width = 18
        w2 = wb.create_sheet('Судді суду')
        w2.append([f'Місце (за медіаною; однакова медіана — однакове місце; лише ≥{a.min_dok} док.)', 'Суддя',
                   'Записи ПІБ', 'Документів', 'Медіана, днів', 'p90, днів (лише порядок рядків)', 'Макс.',
                   f'Понад {p} дн., %'])
        for x in rejt + mali:
            w2.append([x['misce'] if x['misce'] else f'без місця (< {a.min_dok} док.)', x['suddia'], x['zapysy_pib'],
                       x['dokumentiv'], x.get('mediana'), x.get('p90'), x.get('max'), x.get('chastka_ponad_porih')])
            if x['tsei']:
                for c in w2[w2.max_row]:
                    c.font = Font(bold=True)
        w2.column_dimensions['B'].width = 34
        w2.column_dimensions['C'].width = 50
        w3 = wb.create_sheet('Помісячно')
        w3.append(['Місяць ухвалення', 'Суддя: док.', 'Суддя: медіана', 'Суддя: p90', 'Інші: док.', 'Інші: медіана',
                   'Інші: p90', 'Дані повні'])
        for x in pomis:
            w3.append([x['misiats'], x.get('s_dokumentiv'), x.get('s_mediana'), x.get('s_p90'),
                       x.get('i_dokumentiv'), x.get('i_mediana'), x.get('i_p90'), x.get('povnota', 'не встановлено')])
        w5 = wb.create_sheet('За видом і формою')
        w5.append(['Вид судочинства', 'Форма', 'Суддя: док.', 'Суддя: медіана', 'Суддя: p90', 'Інші: док.',
                   'Інші: медіана', 'Інші: p90'])
        for x in za_vydom:
            w5.append([x['vyd'], x['forma'], x['suddia'].get('dokumentiv'), x['suddia'].get('mediana'),
                       x['suddia'].get('p90'), x['inshi'].get('dokumentiv'), x['inshi'].get('mediana'),
                       x['inshi'].get('p90')])
        w6 = wb.create_sheet('Джерела')
        w6.append(['Рік', 'Джерело'])
        for y, d_ in sorted((pid_sud.get('dzherela') or {}).items()):
            w6.append([y, d_])
        for u in UVAGA:
            w6.append(['Попередження', u])
        w4 = wb.create_sheet('Топ документів')
        w4.append(['Днів від ухвалення до надходження', 'Справа', 'Ухвалено', 'Надійшло', 'Оприлюднено', 'Форма', 'Вид',
                   'Суддя', 'Посилання'])
        for r in top:
            w4.append([r['_z'], r['cause_num'], _data(r['adjudication_date']), _data(r['receipt_date']),
                       _data(r.get('date_publ')), r['judgment_form'], r['justice_kind_name'], r['judge'], r['web_url']])
            if r['web_url']:
                w4.cell(w4.max_row, 9).hyperlink = r['web_url']
        for c in 'CDE':
            for cell in w4[c][1:]:
                cell.number_format = 'DD.MM.YYYY'
        w4.column_dimensions['B'].width = 22
        w4.column_dimensions['I'].width = 48
        for wsx in wb.worksheets:
            wsx.freeze_panes = 'A2'
        wb.properties.creator = AUTHOR
        tekst_bez_formul(wb)
        wb.save(xlsx)
    except ImportError:
        xlsx = None
        uvaga('немає openpyxl — Excel не створено (лише TSV)')
    log(f'→ {tsv} (документи судді за спаданням кількості днів)' + (f', {xlsx}' if xlsx else ''))
    # 4.6.0 (№ 19): джерела вибірки суду переносяться в підсумок (раніше поле dzherela порожнє)
    for k_, v_ in (pid_sud.get('mezhi_perevirky') or {}).items():
        if k_ != 'rezhym_dzherela':
            MEZHI.setdefault(k_, v_)
    write_pidsumok(tsv, 'zatrymka', sorted((pid_sud.get('dzherela') or {}).items()), porih=p, suddia=st_s, inshi=st_i,
                   sud=st_sud, pokaznyk='дні від ухвалення до надходження до реєстру (receipt_date − adjudication_date)',
                   misce=misce, misce_rivnykh=rivni if misce else 0, suddiv=len(rejt), min_dok=a.min_dok,
                   bez_mistsia='неоднозначна ідентифікація' if tsia_neodnoznachna else
                   (f'менше {a.min_dok} документів' if malo else ''),
                   zapysy_pib=sorted(svoi), nepovni_zapysy_pib=nepovni,
                   identyfikatsiia='неоднозначна' if tsia_neodnoznachna else 'однозначна', vyklucheno_bez_daty=len(nezvazh),
                   vylucheno_status0=vyl_sud, mezha_danykh=mezha_d, nepovni_misiatsi=nepovni_mis, za_vydom_i_formoiu=za_vydom,
                   vybirka_sudu=a.out)
    return tsv


OUT_COLS_Z = ['doc_id', 'cause_num', 'adjudication_date', 'receipt_date', 'date_publ', 'judge', 'court_name',
              'judgment_form', 'justice_kind_name', 'web_url']


# ---------------------------------------------------------------- erdr (4.1)
# Номер ЄРДР — 17 цифр: орган (1 — НП, 4 — СБУ, 5 — НАБУ, 6 — ДБР, 7 — БЕБ, 2 — прокуратура тощо), рік (2012–2039), 12 цифр.
# У текстах ЄДРСР номер не знеособлюється (перевірено 12.12.2026). Пробіли всередині номера — рідкість, але трапляються.
# 4.6.0 (аудит № 17): рік — 2012–2039 (вираз раніше пропускав і 2010–2011). Число того самого вигляду з іншим роком,
# роком після ухвалення акта чи стороннім контекстом («рахунок», «IBAN») — не номер ЄРДР, а відкинуте число з причиною.
ERDR_RE = re.compile(r'(?<!\d)([1-9])\s?(201[2-9]|20[23]\d)\s?(\d{4})\s?(\d{4})\s?(\d{4})(?!\d)')
ERDR_SHYROKYI_RE = re.compile(r'(?<!\d)([1-9])\s?(20\d\d)\s?(\d{4})\s?(\d{4})\s?(\d{4})(?!\d)')
ERDR_PERSHYI_RIK = 2012                      # ЄРДР діє з 20.11.2012
KONTEKST_ERDR_RE = re.compile(r'ЄРДР|Єдин\w*\s+реєстр\w*\s+досудов|досудов\w*\s+розслідуван|провадженн|внесен\w*\s+до',
                              re.I)
STORONNII_RE = re.compile(r'(?:рахун\w*|IBAN|р/р|МФО|ЄДРПОУ|РНОКПП|ІПН|паспорт\w*|телефон\w*|тел\.|картк\w*|'
                          r'накладн\w*|договор\w*|поліс\w*|квитанці\w*|ID|№\s*документа)[^\d]{0,25}$', re.I)
NAZVY_ZVIAZKU = {'provadzhennia_akta': 'номер провадження акта (перший з контекстом ЄРДР; шапка — насамперед)',
                 'zghadka': 'згадка іншого провадження (контекст ЄРДР)',
                 'kandydat': 'число формату ЄРДР без контексту ЄРДР — не підтверджено',
                 'nevidomo': 'невідомо (документ покажчика ще не звірено збирачем 1.6.0+)'}


OPYSKA_RE = re.compile(r'(?:ЄРДР|розслідувань|провадженн\w*)[^.\d]{0,40}?№\s*(\d{14,19})(?!\d)')

# 4.1.5: номер, що об'єднує понад стільки справ вибірки, — «масове провадження» (за пілотом 19.12.2026: у Печерському
# районному суді м. Києва за 2025 р. один номер — 2 438 справ); у виводі такі номери йдуть після решти.
MASOVYI = 10


def erdr_nomery(tekst, rik_akta=None):
    """Номери ЄРДР тексту (порядок першої появи); 4.6.0: рік 2012–2039 і не пізніше року ухвалення акта."""
    return list(erdr_analiz(tekst, rik_akta)['nomery'])


def _rik(v):
    try:
        return int(str(v or '')[:4])
    except ValueError:
        return None


def erdr_analiz(tekst, rik_akta=None):
    """4.6.0 (аудит № 17): → {'nomery': {номер: {'pozytsiia', 'kontekst', 'zghadok', 'zviazok'}}, 'vidkynuti':
    [(число, причина)], 'zamina': [(номер, схожий номер)]}. Згадку відділено від номера провадження самого акта:
    'provadzhennia_akta' — перший номер з контекстом ЄРДР у шапці (якщо в шапці немає — перший у тексті); 'zghadka' —
    інший номер з контекстом ЄРДР (провадження, з якого виділено матеріали, тощо); 'kandydat' — без контексту ЄРДР. Номери, що різняться однією
    цифрою (можлива описка заміною), лише позначаються — текст автоматично не виправляється."""
    import datetime as dt
    t = norm_tekst(tekst)
    mh, op, _ = chastyny_tekstu(t)
    mezha_rik = min(x for x in (_rik(rik_akta), this_year()) if x)
    nomery, vidk = {}, []
    for m in ERDR_SHYROKYI_RE.finditer(t):
        n, rik, p = ''.join(m.groups()), int(m.group(2)), m.start()
        pered = t[max(0, p - 150):p]
        if rik < ERDR_PERSHYI_RIK:
            vidk.append((n, f'рік {rik} — до запровадження ЄРДР (20.11.2012)')); continue
        if rik > mezha_rik:
            vidk.append((n, f'рік {rik} — після ' + (f'року ухвалення акта ({mezha_rik})' if _rik(rik_akta) and
                                                      mezha_rik == _rik(rik_akta) else f'поточного року ({mezha_rik})')))
            continue
        ms = STORONNII_RE.search(pered[-60:])
        if ms and not KONTEKST_ERDR_RE.search(ms.group(0)):
            vidk.append((n, 'сторонній контекст: «' + ms.group(0).strip()[:40] + '»')); continue
        if op is not None and p >= op:
            poz = 'rezoliutyvna'
        elif mh is not None:
            poz = 'motyvuvalna' if p >= mh else 'shapka'
        elif op is not None and (op < 3000 or not ARHUMENTY_RE.search(t[:op])):
            poz = 'shapka'                      # без мотивувальної частини (скорочена публікація) — усе до резолютивної
        else:
            poz = 'shapka' if p < 0.15 * len(t) else 'motyvuvalna'
        kont = bool(KONTEKST_ERDR_RE.search(pered))
        e = nomery.setdefault(n, {'pozytsiia': poz, 'kontekst': False, 'zghadok': 0, '_sh': None, '_k': None})
        e['zghadok'] += 1
        if kont:
            e['kontekst'] = True
            e['_k'] = p if e['_k'] is None else e['_k']
            if poz == 'shapka' and e['_sh'] is None:
                e['_sh'] = p
    # номер провадження самого акта — перший номер з контекстом ЄРДР у шапці, а якщо в шапці такого немає (апеляційні
    # ухвали) — перший з контекстом у тексті; інші номери з контекстом — згадки інших проваджень
    z_sh = [(e['_sh'], n) for n, e in nomery.items() if e['_sh'] is not None]
    z_k = [(e['_k'], n) for n, e in nomery.items() if e['_k'] is not None]
    vlasnyi = min(z_sh)[1] if z_sh else (min(z_k)[1] if z_k else None)
    for n, e in nomery.items():
        del e['_sh'], e['_k']
        e['zviazok'] = 'provadzhennia_akta' if n == vlasnyi else ('zghadka' if e['kontekst'] else 'kandydat')
    vidk = list(dict.fromkeys(vidk))
    ns = list(nomery)
    zamina = [(a_, b_) for i_, a_ in enumerate(ns) for b_ in ns[i_ + 1:] if sum(x != y for x, y in zip(a_, b_)) == 1]
    return {'nomery': nomery, 'vidkynuti': vidk, 'zamina': zamina}


def odna_tsyfra(opyska, nomer):
    """4.1.5: True, якщо описка відрізняється від 17-значного номера однією пропущеною (16 цифр) чи зайвою (18 цифр)
    цифрою. Заміну цифри так не розпізнати — така описка лишається без імовірного номера."""
    a, b = (opyska, nomer) if len(opyska) < len(nomer) else (nomer, opyska)
    if len(b) - len(a) != 1:
        return False
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


def imovirnyi_nomer(opyska, u_dokumenti, u_spravi):
    """4.1.5: імовірний 17-значний номер для описки — спершу серед номерів того самого документа, потім тієї самої
    справи (вибірки); лише якщо кандидат один. Повертає (номер, 'dokument'|'sprava'|'kilka'|'')."""
    for nomery, dz in ((u_dokumenti, 'dokument'), (u_spravi, 'sprava')):
        k = sorted({n for n in nomery if odna_tsyfra(opyska, n)})
        if len(k) == 1:
            return k[0], dz
        if len(k) > 1:
            return '', 'kilka'
    return '', ''


def cmd_erdr(a):
    """Номери ЄРДР у текстах вибірки (texts) і пов'язані провадження: справи, у текстах яких той самий номер.
    З --nomer — лише документи з цими номерами. 4.1.5: справи рахуються за ключем справи (case_key: «752/16875/24» і
    «752/16875/24-к» — одна справа); масові номери (понад MASOVYI справ) позначаються й ідуть після решти,
    --maks-sprav N прибирає з виводу номери, що об'єднують понад N справ; описки на одну цифру отримують імовірний номер
    з того самого документа чи справи (лише в <out>.opysky.tsv, до зв'язків не включаються).
    4.2.0: без --in — пошук у покажчику ЄРДР (erdr_indeks.py, релізи e-… у edrsr-indeks) за --nomer чи --case."""
    if not a.inp:
        return cmd_erdr_ix(a)
    if not a.dir:
        sys.exit('erdr: з --in потрібна й --dir (тексти вибірки)')
    rows = read_tsv(a.inp)
    fo = re.sub(r'\.tsv$', '', a.out) + '.opysky.tsv'
    prybraty(fo, re.sub(r'\.tsv$', '', a.out) + '.imovirni.tsv')                                     # 4.5.0 (№ 12): описки попереднього запуску не лишаються
    shukani = {re.sub(r'\D', '', n) for n in (a.nomer or '').split(',') if n.strip()}
    za_doc, bez, opysky, vsi_za_doc = {}, 0, [], {}
    zviazky, vidkynuti, zamina = {}, [], []
    dijsni, _ = teksty_dijsni(a.dir, rows)
    for r in rows:
        if r['doc_id'] not in dijsni:
            bez += 1
            continue
        f = dijsni[r['doc_id']]['txt']
        tekst = open(f, encoding='utf-8', errors='replace').read()
        an = erdr_analiz(tekst, r.get('adjudication_date'))       # 4.6.0 (№ 17): рік, контекст, згадка чи зв'язок
        ns = list(an['nomery'])
        vsi_za_doc[r['doc_id']] = ns
        vidk_n = {n for n, _ in an['vidkynuti']}
        for n, pr in an['vidkynuti']:
            vidkynuti.append((r, n, pr))
        for x, y in an['zamina']:
            zamina.append((r, x, y))
        for o in dict.fromkeys(OPYSKA_RE.findall(tekst)):
            if (len(o) != 17 or o not in ns) and o not in vidk_n:
                opysky.append((r, o))
        if shukani:
            ns = [n for n in ns if n in shukani]
        for n in ns:
            zviazky[(n, r['doc_id'])] = an['nomery'][n]['zviazok']
        if ns:
            za_doc[r['doc_id']] = ns
    po_spravi = {}                                   # 4.1.5: номери справи — для імовірних номерів описок
    for r in rows:
        po_spravi.setdefault(case_key(r['cause_num']), set()).update(vsi_za_doc.get(r['doc_id'], []))
    z_imovirnym = 0
    if opysky or vidkynuti or zamina:
        with open(fo, 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f, delimiter='\t', lineterminator='\n')
            w.writerow(['doc_id', 'cause_num', 'nomer_u_teksti', 'tsyfr', 'imovirnyi', 'imovirnyi_z', 'prychyna', 'web_url'])
            for r, o in opysky:
                im, dz = imovirnyi_nomer(o, vsi_za_doc.get(r['doc_id'], []), po_spravi.get(case_key(r['cause_num']), ()))
                z_imovirnym += bool(im)
                w.writerow([r['doc_id'], r['cause_num'], o, len(o), im, dz, 'інша кількість цифр', r['web_url']])
            for r, o, pr in vidkynuti:              # 4.6.0 (№ 17): не номер ЄРДР — причина
                w.writerow([r['doc_id'], r['cause_num'], o, len(o), '', '', pr, r['web_url']])
            for r, x, y in zamina:                  # 4.6.0 (№ 17): можлива описка заміною цифри — не виправляється
                w.writerow([r['doc_id'], r['cause_num'], y, 17, x, 'dokument', 'різниться однією цифрою з номером того '
                            'самого документа — можлива описка заміною; обидва номери лишаються, звірити', r['web_url']])
    # 4.6.0 (№ 4): скорочені публікації — кандидати двох записів одного акта, а не двох процесуальних подій
    pub = publikatsii(a.dir, [r for r in rows if r['doc_id'] in za_doc], dijsni)
    dod = erdr_vyvid(a, rows, za_doc, zviazky=zviazky, publ=pub)
    if opysky:
        uvaga(f'{len(opysky)} номерів після «провадження №» не мають формату ЄРДР (17 цифр) — імовірні описки в текстах, '
              f'до зв\'язків не включено; для {z_imovirnym} з них знайдено імовірний номер (одна цифра пропущена чи '
              f'зайва; той самий документ чи справа) — колонка imovirnyi, перевіряти за текстом; перелік → {fo}')
    if vidkynuti:
        uvaga(f'{len(vidkynuti)} 17-значних чисел вигляду номера ЄРДР відкинуто (рік до 2012, після року ухвалення акта '
              f'чи сторонній контекст — рахунок, договір тощо) — до зв\'язків не включено, причини → {fo}')
    if zamina:
        uvaga(f'{len(zamina)} пар номерів в одному документі різняться однією цифрою (можлива описка заміною) — обидва '
              f'номери лишаються, текст не виправлено; перелік → {fo}')
    if bez:
        uvaga(f'для {bez} документів немає тексту в {a.dir} (не завантажено або вилучено) — не перевірено')
    uvaga('пов\'язані провадження знайдено лише в межах вибірки (--in); справи інших судів чи періодів — окремою '
          'вибіркою (meta) і texts')
    write_pidsumok(a.out, 'erdr', [], dokumentiv=len(rows), z_nomerom=len(za_doc), bez_tekstu=bez,
                   opysky=len(opysky), opysky_z_imovirnym=z_imovirnym, vidkynuto_chysel=len(vidkynuti),
                   vidkynuti=[[r['doc_id'], n, pr] for r, n, pr in vidkynuti][:200],
                   zamina_tsyfry=[[r['doc_id'], x, y] for r, x, y in zamina][:200], **dod)
    return a.out


def erdr_vyvid(a, rows, za_doc, pozytsii=None, zviazky=None, publ=None):
    """Спільний вивід erdr (вибірка чи покажчик): <out> рядок на пару номер—документ; → дані для pidsumok.
    4.6.0: колонки zviazok (№ 17: номер провадження акта / згадка / без контексту) і publikatsiia (№ 4)."""
    po_nomeru = {}
    for r in rows:
        for n in za_doc.get(r['doc_id'], []):
            po_nomeru.setdefault(n, []).append(r)

    def spravy(rs):                                  # 4.1.5: справа = ключ; показується перше написання номера
        s = {}                                       # 4.5.0 (№ 10): без суперечливих суфіксів і видів
        for k, gr in obiednaty_spravy(sorted(rs, key=lambda r: (r['adjudication_date'], r['doc_id']))).items():
            s[k] = gr[0]['cause_num']
        return sorted(s.values())

    spr_n = {n: spravy(rs) for n, rs in po_nomeru.items()}
    prybrano = {}
    if a.maks_sprav:
        prybrano = {n: len(s) for n, s in spr_n.items() if len(s) > a.maks_sprav}
        for n in prybrano:
            del po_nomeru[n], spr_n[n]
    pozytsii, zviazky, publ = pozytsii or {}, zviazky or {}, publ or {}
    with open(a.out, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(['erdr', 'sprav', 'dokumentiv', 'masovyi', 'spravy', 'doc_id', 'cause_num', 'adjudication_date',
                    'court_name', 'judge', 'judgment_form', 'web_url', 'pozytsiia', 'zviazok', 'publikatsiia'])
        for n, rs in sorted(po_nomeru.items(), key=lambda x: (len(spr_n[x[0]]) > MASOVYI, -len(spr_n[x[0]]), x[0])):
            spr = spr_n[n]
            for r in sorted(rs, key=lambda r: (r['adjudication_date'], r['doc_id'])):
                zv = zviazky.get((n, r['doc_id']), '')
                pb = publ.get(r['doc_id'])
                w.writerow([n, len(spr), len(rs), 1 if len(spr) > MASOVYI else 0, '; '.join(spr), r['doc_id'],
                            r['cause_num'], r['adjudication_date'], r['court_name'], r['judge'], r['judgment_form'],
                            r['web_url'], pozytsii.get((n, r['doc_id']), ''), NAZVY_ZVIAZKU.get(zv, zv),
                            NAZVY_PUBLIKATSII[pb['publikatsiia']] if pb else ''])
    kilka = {n: s for n, s in spr_n.items() if len(s) > 1}
    # 4.6.0 (№ 17): спільні номери лише за номерами провадження самих актів (без згадок і чисел без контексту)
    pidtv = {}
    if zviazky:
        for n, rs in po_nomeru.items():
            s_ = spravy([r for r in rs if zviazky.get((n, r['doc_id'])) == 'provadzhennia_akta'])
            if len(s_) > 1:
                pidtv[n] = s_
        nepidtv = {k: v for k, v in collections.Counter(zviazky.values()).items()
                   if k not in ('provadzhennia_akta', 'nevidomo')}
        if nepidtv:
            uvaga('пари номер—документ без підтвердження контекстом номера провадження акта: '
                  + ', '.join(f'{NAZVY_ZVIAZKU[k]} — {v}' for k, v in sorted(nepidtv.items()))
                  + '; згадка чи число без контексту ЄРДР — кандидат, а не встановлений зв\'язок проваджень (колонка zviazok)')
    skor = sorted({r['doc_id'] for rs in po_nomeru.values() for r in rs
                   if publ.get(r['doc_id'], {}).get('publikatsiia') == 'skorochena'})
    if skor:
        uvaga(f'{len(skor)} документів із номером — скорочені публікації (колонка publikatsiia): разом із повним текстом '
              f'того самого акта — дві публікації однієї процесуальної події, а не дві події')
    masovi = {n: s for n, s in kilka.items() if len(s) > MASOVYI}
    log(f'Документів із номером ЄРДР: {len(za_doc)} з {len(rows)}; різних номерів: {len(spr_n) + len(prybrano)}; '
        f'номерів, спільних для кількох справ: {len(kilka) + len(prybrano)} → {a.out}')
    for n, s in sorted(((n, s) for n, s in kilka.items() if n not in masovi), key=lambda x: -len(x[1]))[:15]:
        log(f'  {n}: {len(s)} справ — {", ".join(s[:8])}{" …" if len(s) > 8 else ""}')
    if masovi:
        naib = sorted(masovi.items(), key=lambda x: -len(x[1]))[:5]
        log(f'  масові провадження (понад {MASOVYI} справ): {len(masovi)} номерів, у виводі — після решти '
            f'(колонка masovyi); найбільші: ' + ', '.join(f'{n} ({len(s)})' for n, s in naib))
    if prybrano:
        uvaga(f'--maks-sprav {a.maks_sprav}: з виводу прибрано {len(prybrano)} номерів, що об\'єднують більше справ '
              f'(найбільший — {max(prybrano.values())} справ)')
    return dict(nomeriv=len(spr_n) + len(prybrano), spilni=kilka, masovykh=len(masovi), prybrano_maks_sprav=prybrano,
                spilni_za_nomeramy_provadzhennia=pidtv if zviazky else 'не перевірялося',
                zviazok_nevidomyi=sum(1 for v in zviazky.values() if v == 'nevidomo'),
                zviazky={NAZVY_ZVIAZKU.get(k, k): v for k, v in collections.Counter(zviazky.values()).items()},
                skorocheni_publikatsii=skor)


# ---------------------------------------------------------------- покажчик ЄРДР (4.2.0)
# erdr_indeks.py: релізи e-… у edrsr-indeks, опис — erdr_meta.json у main. EDRSR_ERDR — інша адреса чи локальна тека
# (з erdr_meta.json і теками релізів; тести, ПК).
ERDR_IX = os.environ.get('EDRSR_ERDR', 'https://raw.githubusercontent.com/viacheslavpleskach-cpu/edrsr-indeks/main/erdr_meta.json')
ERDR_STARYI_H = 72


def erdr_ix_teka():
    """→ (meta, тека з файлами чинного релізу в кеші) — завантажує й звіряє sha256."""
    import hashlib
    src = ERDR_IX
    if os.path.isdir(src):
        src = os.path.join(src, 'erdr_meta.json')
    try:
        if os.path.isfile(src):
            meta = json.load(open(src, encoding='utf-8'))
            base = ('dir', os.path.dirname(os.path.abspath(src)))
        else:
            meta = json.loads(http_get(src, 30))
            base = ('url', meta['repo'])
    except Exception as e:
        sys.exit(f'Покажчик ЄРДР недоступний ({str(e)[:120]}). Без покажчика — erdr --in <вибірка> --dir <тексти>.')
    if not isinstance(meta, dict) or meta.get('format') == 1 and not (
            isinstance(meta.get('tag'), str) and isinstance(meta.get('files'), dict)
            and all(isinstance(i, dict) and 'bytes' in i and 'sha256' in i for i in meta['files'].values())):
        sys.exit('Покажчик ЄРДР: опис (erdr_meta.json) непридатний — не той тип даних. Без покажчика — erdr --in <вибірка> --dir <тексти>.')
    if meta.get('format') != 1:
        sys.exit(f"Невідомий формат покажчика ЄРДР: {meta.get('format')} — оновіть edrsr.py")
    d = os.path.join(CACHE, 'erdr', meta['tag'])
    os.makedirs(d, exist_ok=True)
    for name, info in meta['files'].items():
        p = os.path.join(d, name)
        if kesh_tsilyi(p, info['bytes'], info['sha256']):
            continue
        tmp = f'{p}.{os.getpid()}'
        if base[0] == 'dir':
            shutil.copy(os.path.join(base[1], meta['tag'], name), tmp)
        else:
            url = f"https://github.com/{base[1]}/releases/download/{meta['tag']}/{urllib.parse.quote(name)}"
            subprocess.run(['curl', '-sS', '-L', '-f', '--retry', '3', '-m', '900', '-o', tmp, url], check=True)
        h = hashlib.sha256()
        with open(tmp, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''):
                h.update(b)
        if h.hexdigest() != info['sha256']:
            os.remove(tmp)
            sys.exit(f'Файл покажчика ЄРДР {name}: sha256 не збігається')
        os.replace(tmp, p)
    return meta, d


def cmd_erdr_ix(a):
    """Пошук у покажчику ЄРДР: --nomer (номери) і/або --case (номери ЄРДР у документах цих справ → усі їхні документи)."""
    import datetime as dt
    if not (a.nomer or a.case):
        sys.exit('erdr без --in: задайте --nomer (номер ЄРДР) або --case (номер справи) — пошук у покажчику ЄРДР')
    duckdb = need('duckdb')
    fi = re.sub(r'\.tsv$', '', a.out) + '.imovirni.tsv'
    prybraty(fi, re.sub(r'\.tsv$', '', a.out) + '.opysky.tsv')                                     # 4.5.0 (№ 12): імовірні описки попереднього запуску не лишаються
    meta, d = erdr_ix_teka()
    con = duckdb.connect()
    pary = f"read_parquet('{d}/pary_*.parquet', union_by_name=true)"   # 4.6.1: роки з колонкою zviazok і без неї
    nomery = {re.sub(r'\D', '', n) for n in (a.nomer or '').split(',') if n.strip()}
    nevirni = sorted(n for n in nomery if len(n) != 17)
    if nevirni:
        uvaga(f'номер ЄРДР має 17 цифр; {", ".join(nevirni)} — шукаю лише серед описок')
    z_spravy = set()
    if a.case:
        kl = sorted({k for c in a.case.split(',') if c.strip() for k in case_keys(c.strip())})
        # 4.5.0 (№ 10): ключ версії 2 — з cause_num (у покажчику до 4.5.0 k — версії 1), а також збережений k обох версій
        kl1 = sorted({k for c in a.case.split(',') if c.strip() for k in case_keys(c.strip(), kliuch=case_key_v1)})
        z_spravy = {x[0] for x in con.execute(f"SELECT DISTINCT erdr FROM {pary} WHERE {case_key_sql('cause_num')} IN "
                                              f"(SELECT unnest(?)) OR k IN (SELECT unnest(?))", [kl, kl + kl1]).fetchall()}
        log(f'Справа {a.case}: номерів ЄРДР у покажчику — {len(z_spravy)}' + (f' ({", ".join(sorted(z_spravy))})' if z_spravy else ''))
    nomery_17 = sorted({n for n in nomery if len(n) == 17} | z_spravy)
    rows, za_doc, poz, vidk_ix, zv_ix, publ_ix = [], {}, {}, [], {}, {}
    # 4.6.1 (№ 222): тип зв'язку й тип публікації — зі збирача 1.6.0+; у старих рядках колонок немає (NULL → «невідомо»)
    kol_p = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {pary}").fetchall()}
    zv_sel = 'zviazok' if 'zviazok' in kol_p else 'NULL'
    dok = f"read_parquet('{d}/dok_*.parquet', union_by_name=true)"
    kol_d = {r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {dok}").fetchall()}
    if nomery_17:
        for r in con.execute(f"SELECT erdr, doc_id::VARCHAR, cause_num, strftime(adjudication_date, '%Y-%m-%d'), court_name, "
                             f"judge, judgment_form, pozytsiia, {zv_sel} FROM {pary} WHERE erdr IN (SELECT unnest(?))",
                             [nomery_17]).fetchall():
            n, doc = r[0], r[1]
            rik_n, rik_a = int(n[1:5]), _rik(r[3])     # 4.6.0 (№ 17): покажчик, зібраний до 4.6.0, міг містити 2010–2011
            if rik_n < ERDR_PERSHYI_RIK or (rik_a and rik_n > rik_a):
                vidk_ix.append((n, doc, f'рік {rik_n} — ' + ('до запровадження ЄРДР' if rik_n < ERDR_PERSHYI_RIK else
                                                             f'після року ухвалення акта ({rik_a})')))
                continue
            if doc not in za_doc:
                rows.append({'doc_id': doc, 'cause_num': r[2], 'adjudication_date': r[3], 'court_name': r[4],
                             'judge': r[5], 'judgment_form': r[6], 'web_url': f'https://reyestr.court.gov.ua/Review/{doc}'})
            za_doc.setdefault(doc, []).append(n)
            poz[(n, doc)] = r[7]
            zv_ix[(n, doc)] = r[8] or 'nevidomo'
        if za_doc and 'publikatsiia' in kol_d:
            for doc, pb in con.execute(f"SELECT doc_id::VARCHAR, publikatsiia FROM {dok} WHERE doc_id::VARCHAR IN "
                                       f"(SELECT unnest(?)) AND publikatsiia IS NOT NULL", [sorted(za_doc)]).fetchall():
                if pb in NAZVY_PUBLIKATSII:
                    publ_ix[doc] = {'publikatsiia': pb}
    dod = erdr_vyvid(a, rows, za_doc, poz, zviazky=zv_ix, publ=publ_ix)
    if vidk_ix:
        uvaga(f'{len(vidk_ix)} пар покажчика відкинуто: рік у номері до 2012 чи після року ухвалення акта — не номер ЄРДР '
              f'(покажчик зібрано за ширшим виразом): ' + '; '.join(f'{n} у {d}' for n, d, _ in vidk_ix[:5]))
    nevid = sum(1 for v in zv_ix.values() if v == 'nevidomo')
    if nevid:
        uvaga(f'{nevid} з {len(zv_ix)} пар покажчика зібрано до збирача 1.6.0: тип зв\'язку (номер провадження акта чи '
              f'згадка іншого провадження) і тип публікації для них невідомі — заповнюються щотижневою звіркою вмісту '
              f'(план — 13 груп, завершення звіряти окремо); колонка pozytsiia: «shapka» — імовірно номер провадження акта; для висновку '
              f'про зв\'язок проваджень звірити з текстом (erdr --in)')
    # описки на одну цифру, що можуть бути шуканим номером
    shukani_im = sorted(set(nomery_17) | set(nevirni))
    imov = []
    if shukani_im:
        for r in con.execute(f"SELECT nomer, doc_id::VARCHAR, cause_num, strftime(adjudication_date, '%Y-%m-%d'), court_name, "
                             f"judge, judgment_form FROM read_parquet('{d}/opysky_*.parquet')").fetchall():
            for n in shukani_im:
                if (len(n) == 17 and odna_tsyfra(r[0], n)) or r[0] == n:
                    imov.append([n, r[0], r[1], r[2], r[3], r[4], r[5], r[6], f'https://reyestr.court.gov.ua/Review/{r[1]}'])
    if imov:
        write_tsv(fi, ['erdr', 'nomer_u_teksti', 'doc_id', 'cause_num', 'adjudication_date', 'court_name', 'judge',
                       'judgment_form', 'web_url'], imov)
        uvaga(f'{len(imov)} документів містять число на одну цифру відмінне від шуканого номера (імовірні описки) — '
              f'до результату не включено, перевірити за текстом → {fi}')
    vik = (kyiv_now().replace(tzinfo=None) - dt.datetime.strptime(meta['zibrano'], '%Y-%m-%dT%H:%M')).total_seconds()
    # 4.3.0 (аудит № 18): час збірки релізу і час останньої перевірки (perevireno, vidmitka) — окремо; свіже perevireno
    # не усуває прогалин у джерелі й не робить старий реліз новішим
    perev = meta.get('perevireno')
    if vik > ERDR_STARYI_H * 3600:
        uvaga(f"покажчик ЄРДР зібрано {meta['zibrano'].replace('T', ' ')} — понад 3 доби тому; новіші рішення не охоплено"
              + (f"; дорахунок без змін востаннє перевірено {perev.replace('T', ' ')}" if perev else
                 '; підтвердження пізнішої перевірки без змін немає'))
    sudy = '; '.join(f'{v} ({k})' for k, v in meta['sudy'].items())
    by_year = meta.get('kilkist', {})
    mixed = {}
    for field in ('nemaie_failu', 'bez_adresy', 'neprydatnyi_tekst', 'bez_nomera'):
        unknown = [y for y, val in by_year.items() if val.get(field) is None]
        known = [val[field] for val in by_year.values() if val.get(field) is not None]
        if unknown and known:
            mixed[field] = {'vidomo': sum(known), 'nevidomi_roky': unknown}
            uvaga(f'{field} — часткова кількість {sum(known)}, невідомі роки {", ".join(unknown)}')
    k_ = list(meta.get('kilkist', {}).values())                # 4.2.1: документи без тексту — у звіт
    ne_zav = sum(x.get('ne_zavantazheno', 0) for x in k_)
    if 'nemaie_failu' in mixed:
        bez_failu = ne_zav = None
    elif any('nemaie_failu' in x for x in k_):                   # нова схема (збирач 1.1.0+): 404 — окремо
        bez_failu = sum(x.get('nemaie_failu', 0) for x in k_)
        if bez_failu or ne_zav:
            uvaga(f'у покажчику ЄРДР немає документів, тексту яких немає на сервері реєстру (404): {bez_failu}, і тих, що '
                  f'не завантажилися (повтор — під час дорахунку): {ne_zav}; їхні номери ЄРДР не охоплено')
    else:                                                       # стара схема: 404 входять у ne_zavantazheno, окремо невідомі
        bez_failu = None
        if ne_zav:
            uvaga(f'у покажчику ЄРДР немає {ne_zav} документів, текст яких не завантажено (опис релізу старої схеми: '
                  f'скільки з них — 404, тобто файлу немає на сервері, невідомо); їхні номери ЄРДР не охоплено')
    # 4.5.1 (аудит № 18): вилучені з доступу й документи без адреси тексту — окремо (збирач 1.4.0+, поле bez_adresy);
    # у старих описах «вилучено» включає й документи без адреси тексту
    vyl = sum(x.get('vylucheno', 0) for x in k_)
    if 'bez_adresy' in mixed:
        bez_adr = vyl = None
    elif any('bez_adresy' in x for x in k_):
        bez_adr = sum(x.get('bez_adresy', 0) for x in k_)
        if bez_adr:
            uvaga(f'у покажчику ЄРДР {bez_adr} документів не вилучено з доступу, але в метаданих немає адреси тексту — їхні '
                  f'номери ЄРДР не охоплено')
    else:
        bez_adr = None
    # 4.6.2 (аудит № 18, залишок): непридатний після перетворення текст (збирач 1.7.0+) і документи з текстом без номера
    neprydatni = sum(x.get('neprydatnyi_tekst', 0) for x in k_) if 'neprydatnyi_tekst' not in mixed and any('neprydatnyi_tekst' in x for x in k_) else None
    bez_nomera = sum(x.get('bez_nomera', 0) for x in k_) if 'bez_nomera' not in mixed and any('bez_nomera' in x for x in k_) else None
    if neprydatni:
        uvaga(f'у покажчику ЄРДР {neprydatni} документів мають порожній чи закороткий текст після перетворення — їхні номери '
              f'ЄРДР не охоплено (не «номера немає»)')
    # 4.5.0 (аудит № 9): чи відстежено зміни метаданих і виправлення текстів після збору документа
    vv, zv = meta.get('vidbytky_vid'), meta.get('zvirka_vmistu') or {}
    if not vv:
        uvaga('покажчик ЄРДР зібрано без відбитків метаданих (збирач до 1.3.0): зміну номера справи, дати ухвалення чи '
              'адреси тексту після збору документа не відстежено — зв\'язки для висновку звіряти з реєстром')
    zminy = (f'зміни номера справи, дати, адреси тексту й статусу відстежуються з {vv} (раніші зміни адреси тексту — не '
             f'перевірено); виправлення тексту за сталої адреси — щотижнева звірка частинами (план за успішних запусків — '
             f'{zv.get("chastka", "?")} тижнів; остання — {zv.get("ostannia") or "ще не проводилась"})') if vv else \
        'зміни метаданих і текстів після збору документа не відстежено (реліз без відбитків)'
    mezha('pokazhchyk_erdr', {'reliz': meta.get('tag'), 'zibrano': meta.get('zibrano'), 'perevireno': perev,
                              'ne_zavantazheno': ne_zav, 'nemaie_failu_404': bez_failu,
                              'vylucheno': vyl, 'bez_adresy_tekstu': bez_adr if bez_adr is not None else
                              'невідомо (у старій схемі входять у «вилучено»)',
                              'neprydatnyi_tekst': neprydatni if neprydatni is not None else 'невідомо (бракує даних за окремі або всі роки)',
                              'z_tekstom_bez_nomera': bez_nomera if bez_nomera is not None else 'невідомо (бракує даних за окремі або всі роки)',
                              'sudy': list(meta.get('sudy', {})), 'roky': meta.get('roky'), 'zminy_pislia_zboru': zminy,
                              'chastkovi_pokaznyky': mixed, 'kilkist_za_rokamy': by_year,
                              'ne_v_metadanykh': meta.get('ne_v_metadanykh')})
    uvaga(f"покажчик ЄРДР охоплює лише суди: {sudy}; {meta['vyd']}; ухвалені {meta['roky'][0]}–{meta['roky'][-1]} рр.; "
          f"лише документи з текстом (вилучені з доступу — ні); збірка {meta['zibrano'].replace('T', ' ')} "
          f"(реліз {meta['tag']}). Справи інших судів — вибіркою meta, texts і erdr --in")
    if not rows:
        uvaga('збігів у покажчику ЄРДР не виявлено. Це не означає, що рішень із цим номером немає: покажчик охоплює лише '
              'названі суди, роки й документи з текстом (без вилучених з доступу й тих, що не завантажилися); інші суди — '
              'вибіркою meta → texts → erdr --in, окремі акти — пошуком на сайті реєстру')
    write_pidsumok(a.out, 'erdr', [], dzherelo=f"покажчик ЄРДР {meta['tag']} (збірка {meta['zibrano']})",
                   nomery=nomery_17, z_spravy=sorted(z_spravy), dokumentiv=len(rows), imovirnykh=len(imov),
                   vidkynuti=[list(x) for x in vidk_ix][:200], **dod)
    return a.out


# ---------------------------------------------------------------- CLI
def utf8_streams():
    """3.11: на Windows вивід у файл чи інший процес іде в кодуванні системи (cp1251/cp1252), і символи на кшталт «→»
    обривали б скрипт. Не термінал — UTF-8; термінал — кодування лишається, незображувані символи замінюються."""
    for st in (sys.stdout, sys.stderr):
        try:
            if (st.encoding or '').lower().replace('-', '') != 'utf8':
                st.reconfigure(**({'errors': 'replace'} if st.isatty() else {'encoding': 'utf-8'}))
        except (AttributeError, ValueError, OSError):
            pass


def main():
    utf8_streams()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('check')

    def common_src(p):
        p.add_argument('--local', help='тека з архівами edrsr_data_РРРР.zip (якщо портал і сайт ДСА недоступні); '
                                       'з --local мережа не використовується — архіви всіх потрібних років мають бути в теці')
        p.add_argument('--dzherelo', choices=['auto', 'indeks', 'portal', 'dsa'], default='auto',
                       help='auto — індекс edrsr-indeks, коли він звужує вибірку (справа, суд, doc_id, nove), інакше річні архіви: '
                            'свіжіший із двох (сайт ДСА; data.gov.ua — якщо новіший більш ніж на 12 год або ДСА недоступний); '
                            'indeks — лише індекс: без неявного переходу на річні архіви (помилка, якщо індекс недоступний, застарілий '
                            'чи не обслуговує запит); dsa / portal — лише річні архіви цього джерела')
        p.add_argument('--cache', help='тека кешу архівів (типово ~/.cache/edrsr)')
        p.add_argument('--source', help=argparse.SUPPRESS)  # сумісність із edrsr_vybirka.py 2.x; ігнорується
        p.add_argument('--svizhe', action='store_true',
                       help=f'перевірити версію архівів у джерелі зараз (типово — не частіше ніж раз на {PEREVIRKA_H} год)')

    c = sp.add_parser('courts'); common_src(c)
    c.add_argument('--name', help='частини назви суду (усі мають входити)')
    c.add_argument('--code', help='код(и) ЄДРСР через кому')
    c.add_argument('--prefix', help='префікс номера справи (перші 3 цифри, напр. 757 або 640)')
    c.add_argument('--year', type=int, help='рік архіву, довідник якого брати (для ліквідованих судів)')

    def filters(p):
        common_src(p)
        p.add_argument('--years', help='роки НАДХОДЖЕННЯ: 2023-2026 або 2025 (з --case можна не задавати — від року в номері справи)')
        p.add_argument('--court', help='код(и) суду ЄДРСР через кому, напр. 2606')
        p.add_argument('--court-name', help="назва суду або її частини (кілька судів — через ';')")
        p.add_argument('--judge', help="ПІБ у будь-якому записі: «Вовк С. В.», «Вовк Сергій Володимирович»; кілька — через ';'")
        p.add_argument('--judge-like', help='частина рядка judge (ILIKE)')
        p.add_argument('--kind', help='justice_kind через кому: 1 цив., 2 крим., 3 госп., 4 адм., 5 адмінправопорушення')
        p.add_argument('--form', help='judgment_code через кому: 1 вирок, 2 постанова, 3 рішення, 4 наказ, 5 ухвала, 6 окрема ухвала, 7 додаткове, 10 окрема думка')
        p.add_argument('--instance', help='інстанція суду: 1 касаційна, 2 апеляційна, 3 перша')
        p.add_argument('--cat', help='category_code через кому (ненадійно — краще grep за текстом)')
        p.add_argument('--case', help="номер(и) справи через кому (суфікс -к/-ц/-а ігнорується) або шаблон LIKE '757/%%/26-к'")
        p.add_argument('--case-file', help='файл з номерами справ: TSV/CSV з колонкою case_number чи cause_num '
                                           '(напр. вивід protokoly_poshuk.py) або список, по номеру в рядку')
        p.add_argument('--from', dest='date_from', help='дата ухвалення від, РРРР-ММ-ДД')
        p.add_argument('--to', dest='date_to', help='дата ухвалення до, РРРР-ММ-ДД')
        p.add_argument('--include-removed', action='store_true', help='включити документи зі status=0 (вилучені, без тексту)')

    m = sp.add_parser('meta'); filters(m); m.add_argument('--out', required=True)
    zt = sp.add_parser('zatrymka', help='дні від ухвалення до надходження до реєстру: суддя на тлі суду'); filters(zt)
    zt.add_argument('--porih', type=int, default=30, help='поріг, днів (частка документів понад нього; типово 30)')
    zt.add_argument('--top', type=int, default=30, help='скільки документів судді з найбільшою кількістю днів (типово 30)')
    zt.add_argument('--min-dok', type=int, default=20, help='поріг рейтингу: суддям (зокрема шуканому) з меншою кількістю документів місце не обчислюється (типово 20)')
    zt.add_argument('--out', required=True, help='основа назв: <out>.tsv, <out>.xlsx, <out>.sud.tsv')
    er = sp.add_parser('erdr', help="номери ЄРДР у текстах і пов'язані провадження")
    er.add_argument('--in', dest='inp', help='вибірка (meta); без --in — пошук у покажчику ЄРДР (--nomer чи --case)')
    er.add_argument('--dir', help='тексти вибірки (texts); потрібна з --in')
    er.add_argument('--nomer', help='лише ці номери ЄРДР, через кому'); er.add_argument('--out', required=True)
    er.add_argument('--case', help='без --in: номер(и) справи через кому — номери ЄРДР у її документах і всі пов\'язані документи')
    er.add_argument('--maks-sprav', type=int, default=0,
                    help=f'не виводити номери, що об\'єднують понад N справ (масові провадження; типово — усі; '
                         f'понад {MASOVYI} справ позначаються в колонці masovyi)')
    nv = sp.add_parser('nove', help='документи, оприлюднені за останні N днів (моніторинг)'); common_src(nv)
    nv.add_argument('--dniv', type=int, default=7, help='за скільки календарних дат, сьогодні включно (типово 7)')
    nv.add_argument('--vid', help='від дати оприлюднення РРРР-ММ-ДД включно (замість --dniv; моніторинг — nastupnyi_vid '
                                  'з <out>.pidsumok.json попереднього запуску)')
    nv.add_argument('--case'); nv.add_argument('--court'); nv.add_argument('--court-name'); nv.add_argument('--judge')
    nv.add_argument('--kind'); nv.add_argument('--form')
    nv.add_argument('--include-removed', action='store_true'); nv.add_argument('--out', required=True)
    d = sp.add_parser('doc'); common_src(d)
    d.add_argument('--id', required=True, help='doc_id або посилання через кому')
    d.add_argument('--years', help='роки надходження, якщо відомі (інакше — від поточного назад)')
    d.add_argument('--out', default='doc.tsv')
    t = sp.add_parser('texts')
    t.add_argument('--in', dest='inp', required=True); t.add_argument('--dir', required=True)
    t.add_argument('--threads', type=int, default=16)
    t.add_argument('--keep-rtf', action='store_true', help='зберігати RTF (потрібно для PDF у форматуванні оригіналу)')
    g = sp.add_parser('grep')
    g.add_argument('--in', dest='inp', required=True); g.add_argument('--dir', required=True)
    g.add_argument('--pattern', required=True, help='регулярний вираз Python')
    g.add_argument('--context', type=int, default=200); g.add_argument('--max-per-doc', type=int, default=5)
    g.add_argument('--case-sensitive', action='store_true'); g.add_argument('--invert', action='store_true', help='документи БЕЗ збігу')
    g.add_argument('--out', required=True)
    r = sp.add_parser('report')
    r.add_argument('--in', dest='inp', required=True); r.add_argument('--dir', default='texts')
    r.add_argument('--xlsx'); r.add_argument('--pdf'); r.add_argument('--force', action='store_true')
    al = sp.add_parser('all'); filters(al)
    al.add_argument('--name', required=True, help='основа назв файлів результату')
    al.add_argument('--threads', type=int, default=16); al.add_argument('--no-pdf', action='store_true'); al.add_argument('--force', action='store_true')
    a = ap.parse_args()
    global CACHE
    if getattr(a, 'cache', None):
        CACHE = os.path.abspath(a.cache)
    global SOURCE, SVIZHE
    SOURCE = getattr(a, 'dzherelo', None) or 'auto'
    SVIZHE = bool(getattr(a, 'svizhe', False))
    if getattr(a, 'source', None):
        log('УВАГА: --source застарів і ігнорується; джерело задає --dzherelo (або --local).')
    {'check': cmd_check, 'courts': cmd_courts, 'meta': cmd_meta, 'doc': cmd_doc, 'nove': cmd_nove, 'texts': cmd_texts,
     'grep': cmd_grep, 'report': cmd_report, 'all': cmd_all, 'zatrymka': cmd_zatrymka, 'erdr': cmd_erdr}[a.cmd](a)


if __name__ == '__main__':
    main()

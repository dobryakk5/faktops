# «Исчезнувшие клиенты» — пять сцен FaktOps

**Редакция 2.1 · по визуальному гайду 1.4**

Демонстрационная история: у двух предпринимателей одна и та же проблема. Аркадий уже получает автоматическую сводку, Борис решает проверить свой бизнес и обнаруживает забытые обращения. Ролик заканчивается шуткой, а не отдельной рекламой.

## Монтажный план

Вертикаль 9:16, мастер 1080 × 1920, 30 кадров/с. Пять статичных иллюстраций с локальной анимацией пара во всех сценах. В сценах 1 и 5 бордовая линия обводит участок отчёта, а в сцене 3 облака движутся внутри газетной иллюстрации. Монтажный хронометраж после записи диктора — 29 секунд (870 кадров).

| Сцена | Время | file | frames | headline | headline_height |
|---|---:|---|---:|---|---:|
| 1 | 0–3,9 с | frame1.png | 117 | ИСЧЕЗНУВШИЕ КЛИЕНТЫ | 112 px |
| 2 | 3,9–10 с | frame2.png | 183 | ОБЕЩАЛИ ПЕРЕЗВОНИТЬ.<br>НО ЭТО НЕ ТОЧНО | 230 px* |
| 3 | 10–17,4 с | frame3.png | 222 | КОМУ НЕ ПЕРЕЗВОНИЛИ | 104 px |
| 4 | 17,4–21 с | frame4.png | 108 | ЗАТЕСТИМ. | 152 px |
| 5 | 21–29 с | frame5.png | 240 | ПРОПАВШИЕ КЛИЕНТЫ НАЙДЕНЫ | 152 px |

* Высота шапки сцены 2 увеличена под две строки; вторую строку можно выделить бордовым. Проверить переносы на телефоне. Шапки начинаются примерно на 10% высоты, пятая занимает примерно 10–19%, двухстрочная вторая — 10–22%. Для уже сгенерированных полос под заголовки измерить их фактические границы и настроить монтаж под них, не накладывать вторую рамку. В новых кадрах генератор не рисует плашку и типографские линии. Текст появляется с первого кадра каждой сцены. Все заголовки, название FaktOps и штампы добавляются монтажом, не генератором изображений. Указанные параметры — спецификация для переноса в существующий JSON, а не утверждение о поддержке каждой опции текущим кодом сборки.

## Озвучка целиком

> У Бориса начали исчезать клиенты.
>
> Менеджеры обещали перезвонить. Иногда даже перезванивали.
>
> А у Аркадия Факт-Опс сам сверял обещания в разговорах с историей звонков.
>
> Затестим, — решил Борис.
>
> Пропавшие клиенты найдены. Всё это время они находились на другом конце телефонной линии.

Один закадровый рассказчик, сухая интонация с короткими паузами; никаких голосов котов и анимации рта. Последняя фраза — с серьёзностью, без рекламной интонации. Бренд произносится только в третьей сцене. После последней фразы — максимум короткий шелест бумаги и чистая склейка в начало.

## Референсы персонажей

- Борис: утверждённый портрет из первого ролика; тот же файл как референс внешности для сцен 1, 4 и 5. Для сцены 5 не прикладывать прежнюю иллюстрацию с утренней газетой в качестве референса композиции: это приводит к повторению позы и ракурса. Сохранять лицо, шерсть, пропорции, одежду, стиль, но изменять сюжет и композицию.
- Аркадий: для сцены 3 используется [Аркадий читает FaktOps.png](Аркадий%20читает%20FaktOps.png). В следующих выпусках файл служит референсом внешности.
- Для сцены 4 используется готовый портрет «Борис в задумчивом кабинете». Кадр рыжего менеджера для сцены 2 создан по промпту ниже.

## 1. Крючок · 0–3,9 с · frame1.png

**Заголовок:** ИСЧЕЗНУВШИЕ КЛИЕНТЫ

**Диктор:** «У Бориса начали исчезать клиенты».

**Звук:** короткий хруст бумаги. Кадр статичен. Можно оставить уже выбранную иллюстрацию, если положение героя и шапки соответствует шаблону.

```text
One vertical 9:16 hand-drawn editorial illustration for an adult business satire. Use the attached Boris portrait as the exact character reference: a stocky silver-gray cat director with very fluffy round cheeks, amber eyes, small reading glasses, a slightly rumpled charcoal suit, white shirt and muted burgundy tie. Show a tight portrait at his worn wooden office desk, just as he notices an unexpected gap in a report. A small lift of the eyebrows and a sudden attentive look convey quiet surprise. Place his highest ear tip around 24% down the frame and his eyes around 38%. Reserve a low-detail band only between 10% and 19% of the frame height for the headline. Use continuous office wall texture around the band and let soft window light carry into the upper part of the frame. Keep the report secondary. Expressive dark ink, pencil hatching, matte watercolor, warm paper #EEE6D7, charcoal ink #252321, restrained burgundy #91382F. Dry adult humor. No lettering, numbers, logos or speech bubbles. A still frame with fixed camera.
```

## 2. Обычный офис · 3,9–10 с · frame2.png

**Заголовок:** ОБЕЩАЛИ ПЕРЕЗВОНИТЬ. / НО ЭТО НЕ ТОЧНО

**Диктор:** «Менеджеры обещали перезвонить. Иногда даже перезванивали».

**Звук и движение:** короткий офисный звонок, спокойный пар над кружкой. Визуальный юмор — телефон в лапе, бумажка для обратного звонка остаётся лежать на краю стола. Менеджер занят, а не карикатурно ленив. Разрешено повторно использовать прежний кадр только если двухстрочная шапка не перекрывает героя.

```text
One vertical 9:16 editorial illustration in ink, pencil crosshatching and matte watercolor on warm textured paper #EEE6D7. An ordinary Russian sales office on a busy weekday, seen from a fixed medium-wide angle. The main subject is a tall, lanky adult ginger cat manager in a rumpled shirt and loose tie, holding the handset of a dark office telephone with a professionally attentive expression. A blank ivory callback note lies unobtrusively on the edge of his desk beside a pen, and a ceramic mug with clear space above its rim sits beside the phone. A few coworkers and worn desks sit softly in the background. Reserve a low-detail horizontal band from 10% to 22% of the frame height for a two-line headline; place the manager's highest ear tip below 25% of the frame. Continue the office wall texture naturally across and above the reserved band. Restrained charcoal #252321, subtle burgundy #91382F, believable daylight and understated dry humor. Keep essential details within the middle 80% horizontally and above the bottom 20%. No readable text, numbers, logos, speech bubbles or glowing screens. A still frame with fixed camera.
```

## 3. Тем временем у Аркадия · 10–17,4 с · frame3.png

**Заголовок:** КОМУ НЕ ПЕРЕЗВОНИЛИ

**Диктор:** «А у Аркадия Факт-Опс сам сверял обещания в разговорах с историей звонков».

**Образ:** ясно другой руководитель и другая компания. Аркадий читает уже сформированную сводку. На ней — два компактных, различимых фрагмента: обещание обратного звонка и отсутствие соответствующего звонка в истории (без вымышленных цифр). При необходимости монтаж добавляет к сводке маленькое название FaktOps и подписи «Обещание» / «Звонок не найден», только если они остаются читаемыми и не перегружают основной заголовок. Голос объясняет происхождение результата. Сам Аркадий не сортирует данные вручную.

**Звук и движение:** тихий шелест бумаги; допускается пар над чашкой. Никаких анимированных интерфейсов, движения глаз или лап.

```text
One vertical 9:16 adult editorial illustration in the established FaktOps ink-and-watercolor style. Use the supplied approved Arkady character reference exactly: a tall thin adult black cat entrepreneur, round reading glasses, dark muted olive waistcoat and pale shirt. Show a distinctly different ordinary office with soft morning light, a wooden desk, and Arkady calmly reading an already prepared business broadsheet on the desk. A three-quarter medium close-up from slightly above makes the open report visible and the character recognizable. Arkady's highest ear tip is below 24% of frame height; preserve a low-detail continuous office-wall band between 10% and 19% for the headline. The report shows only two simple editorial data fragments in its printed illustration, a miniature phone waveform on the left and a few call-log lines with one conspicuously empty row on the right, with a thin muted burgundy connection. Leave sufficient clean paper space for a small masthead and optional short overlay labels in post. A small coffee cup can sit to one side with clear space for steam. Calm practical attitude, not smug, not a sales demonstration. Expressive ink #252321, pencil crosshatching, matte watercolor, warm paper #EEE6D7, muted colors, no gloss or futuristic screens. No readable writing, numbers, logos or speech bubbles. Fixed camera, still frame.
```

## 4. Решение · 17,4–21 с · frame4.png

**Заголовок:** ЗАТЕСТИМ.

**Диктор:** «Затестим, — решил Борис».

**Звук:** сухой короткий удар печати в начале. Никакой рекламы и отдельной карточки с логотипом. Неподвижная реакция Бориса — серьёзное решение с едва заметным комическим эффектом.

```text
One vertical 9:16 hand-drawn editorial illustration for the same adult business satire. Match the exact supplied Boris portrait: same stocky silver-gray cat director, very fluffy broad cheeks, amber eyes, small reading glasses, charcoal suit, white shirt and muted burgundy tie. Tight expressive portrait of Boris at his own familiar wooden office desk, looking thoughtfully over the top of his reading glasses with a small determined, slightly skeptical expression, as if privately deciding to try something. A different pose and expression from the opening scene. Highest ear tip around 24% down the frame, eyes around 38%; reserve a low-detail band only between 10% and 19% of height for the short editorial headline, keeping the surrounding office wall continuous. Hand-drawn ink, pencil hatching, matte watercolor, warm paper #EEE6D7, dark ink #252321, restrained burgundy #91382F. Dry humor through his dignified seriousness. No lettering, logos, speech bubbles or motion. Fixed camera.
```

## 5. Развязка · 21–29 с · frame5.png

**Заголовок:** ПРОПАВШИЕ КЛИЕНТЫ НАЙДЕНЫ

**Диктор:** «Пропавшие клиенты найдены. Всё это время они находились на другом конце телефонной линии».

**Образ:** Борис уже в своём кабинете, на его столе лежит раскрытая сводка FaktOps. Он держит телефонную трубку у уха. Выражение — лёгкое удивление и сдержанное облегчение: загадка оказалась совершенно обыденной. Новый средний план в три четверти, немного сверху, а не фронтальный портрет с поднятой газетой. Телефон и сводка связывают кадр с предыдущими сценами. Борис неподвижен: зритель видит один выразительный момент, а не разговор с анимацией губ. Художественно показано начало обратного звонка, а не подтверждённое возвращение клиентов или продажи.

**Штамп:** ВЫЯВЛЕНО АВТОМАТИЧЕСКИ — опционально через 1,2 секунды, на свободном участке сводки. Настроить позицию после утверждения новой картинки. Штамп относится к выявленным обещаниям.

**Движение:** только тонкий пар над чашкой, если она есть. Облака допустимы только внутри печатного рисунка, если он имеется и не отвлекает от телефонной трубки. Последняя фраза — кульминация. Короткий шелест бумаги и чистая склейка в начало; никакой рекламы и чёрного хвоста.

```text
Create ONE new vertical 9:16 scene for the established FaktOps adult business satire. Use the supplied Boris character reference ONLY for his identity and drawing style: the same stocky silver-gray fluffy cat, broad round furry cheeks, amber eyes, small reading glasses, slightly rumpled charcoal suit, pale shirt and muted burgundy tie. Preserve his recognizable face and body, but DO NOT copy the reference composition, camera angle, pose or kitchen background.

A genuinely different story moment: after discovering the missed callbacks, Boris is now in his own modest director's office, holding a dark corded desk-telephone handset to one ear with one natural feline paw. His other paw rests beside an open FaktOps business broadsheet lying FLAT on the wooden desk, not held up in front of his face. Show the telephone base and its cord clearly. Boris looks slightly surprised and quietly relieved, as if the solution turned out to be absurdly ordinary. No exaggerated grin, no anger, no hand under chin, no detective props.

Use an off-center medium three-quarter side view from slightly above desk height, showing Boris's upper body, the phone and the report together. Put Boris on the right half of the frame and the telephone base and open report on the left/lower middle. The report has a small printed phone illustration, understated abstract call-log rows, and a clean space for a small stamp; no rising revenue chart, invented figures or readable words. A modest ceramic cup may sit nearby with a little free space above its rim for later steam animation. Office shelves and soft daylight are secondary, no kitchen jars or breakfast props.

Keep continuous low-detail office-wall texture between 10% and 19% of the frame height for a headline added in editing, with the highest ear tip below 24%; keep key objects above the bottom 20%. Do not draw any blank title banner, borders, stripes, newspaper masthead text, labels, stamps, numerals or logos. Expressive dark ink #252321, natural pencil crosshatching, matte watercolor, warm paper #EEE6D7, restrained burgundy #91382F. Dry adult newspaper satire, fixed camera, completely still image.
```

## Что переиспользовать, что заменить

- Сохранить `frame1.png`, если подходит под заголовок.
- Для `frame2.png` использовать новый кадр рыжего менеджера с телефоном. Заголовок в два ряда добавляется при монтаже.
- Для `frame3.png` использовать указанный пользователем файл «Аркадий читает FaktOps.png».
- Для `frame4.png` использовать присланный кадр задумчивого Бориса, не перегенерировать без необходимости.
- Для `frame5.png` создать новый ракурс по обновлённому промпту. Не использовать прежний кадр с Борисом, читающим поднятую перед собой газету: он повторяет уже знакомую композицию, а не показывает развитие истории.
- Убрать `frame6.png` из таймлайна (не требуется удалять исходник). Вместе с ним убрать финальный слоган, адрес сайта и CTA, отдельную фонограмму. Штамп сохранить в сюжетном кадре 5.
- При переносе в исходный `episode_01.json` проверить все зависимые тайминги, дорожку диктора, события звука, текст шапок, параметры штампов и маски эффектов. Готовую сборку проверить на телефоне. Не подставлять новые координаты вслепую: привязать их к выбранным PNG.
- Для описания публикации можно использовать: «FaktOps сопоставляет обещания из разговоров с подключёнными данными телефонии. Хотите проверить, какие обещания остаются без подтверждения? faktops.ru». Не вставлять это в сам ролик.

Пример является постановочной историей. Выявление пропущенных звонков требует пригодных записей разговоров и достаточно полной истории звонков; при неполных данных корректная формулировка — «звонок не найден». Возврат клиентов или рост выручки не обещается. Точный темп, читаемость и пригодность иллюстраций проверяются после записи озвучки и монтажа.

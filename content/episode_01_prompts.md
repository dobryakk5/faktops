# «Исчезнувшие клиенты» — шесть промптов FaktOps

Каждый блок можно целиком вставить в генератор. Запрашивай вертикальный кадр 9:16 и сохраняй выбранный результат под именем из заголовка. Для сцен 1 и 5 приложи один и тот же [портрет Бориса](<Подозрительный отчёт Бориса-2.png>) как референс персонажа. Для сцены 5 отдельно приложи [Бориса с газетой](<Борис читает утреннюю газету-1.png>) как референс композиции. Монтаж добавит надписи и штампы. [Визуальный гайд](FaktOps_visual_style_guide.md)

## Шаблон кадра с заголовком

| Что задать в промпте | Что указать для монтажа |
| --- | --- |
| Вертикальная иллюстрация 9:16. Укажи номер сцены, референс и что происходит в кадре. | `file` и `frames` определяют имя исходника и длительность при 30 кадрах/с. |
| Оставь полосу с минимумом деталей на месте плашки. Для обычной шапки это примерно 10–19% высоты, считая сверху. | `headline` задаёт текст. `headline_height` задаёт высоту плашки в пикселях при 1080 × 1920. Обычная шапка — 152 px, компактная шапка сцены 5 — 86 px, то есть примерно 10–15% высоты кадра. |
| Задай ориентиры для героя. В крупном плане Бориса верх ушей находится примерно на 24% высоты, глаза — на 38%. Продолжи интерьер вокруг этой композиции. | Заголовок появляется с первого кадра. Сверь полоску под него и положение героя при выборе иллюстрации. |

Блок для повторного использования. Замени описание момента и, если нужна компактная шапка, диапазон высоты.

```text
One vertical 9:16 hand-drawn FaktOps editorial illustration. Match the attached Boris portrait. Show [story moment and setting] in a tight portrait. Place the highest ear tip around 24% down the frame and the eyes around 38%. Reserve a low-detail band only between 10% and 19% of the frame height for a headline. Continue the office background above and around the band so it feels like one room. No lettering, numbers, logos or speech bubbles. A still frame with fixed camera.
```

Сохрани выбранный PNG под именем из поля `file` в папке `--assets`. [Раскадровка для конвейера](episode_01.json) · [Сборка одной сцены](README.md#просмотр-отдельной-сцены)

## 1. Крючок · 0–3 с · frame1.png

Диктор — «У Бориса исчезают клиенты». Заголовок «ИСЧЕЗНУВШИЕ КЛИЕНТЫ» виден с первого кадра. Звук — короткий хруст бумаги.

```text
One vertical 9:16 hand-drawn editorial illustration for an adult business satire. Use the attached Boris portrait as the exact character reference: a stocky silver-gray cat director with very fluffy round cheeks, amber eyes, small reading glasses, a slightly rumpled charcoal suit, white shirt and muted burgundy tie. Show a tight portrait at his worn wooden office desk, just as he notices an unexpected gap in a report. A small lift of the eyebrows and a sudden attentive look convey quiet surprise. Place his highest ear tip around 24% down the frame and his eyes around 38%. Reserve a low-detail band only between 10% and 19% of the frame height for the headline. Use continuous office wall texture around the band and let the soft window light carry into the upper part of the frame. Keep the report secondary. Expressive dark ink, pencil hatching, matte watercolor, warm paper #EEE6D7, charcoal ink #252321, restrained burgundy #91382F. Dry adult humor. No lettering, numbers, logos or speech bubbles. A still frame with fixed camera.
```

## 2. Обычный офис · 3–9 с · frame2.png

Диктор — «Телефоны звонили. Менеджеры работали. В отчётах всё выглядело неплохо». Можно оживить только пар над кружкой. Звук — короткий офисный звонок.

```text
One vertical 9:16 editorial illustration in ink, pencil crosshatching and matte watercolor on warm textured paper #EEE6D7. An ordinary Russian sales office on a busy weekday, seen from a fixed medium-wide angle. The main subject is a tall, lanky adult ginger cat manager in a rumpled shirt and loose tie, about to answer a dark desk telephone. An ordinary ceramic mug with clear space above its rim sits beside the phone. A few coworkers and worn desks sit softly out of focus behind him. Restrained charcoal #252321, subtle burgundy #91382F, believable daylight and understated dry humor. Keep essential details inside the middle 80% horizontally and above the bottom 20%. No readable text, numbers, logos, speech bubbles or glowing screens.
```

## 3. Забытый звонок · 9–13 с · frame3.png

Диктор — «Но некоторых клиентов так и не набрали повторно». Скрипт добавит «Перезвонить» на записку. Звук — тихое тиканье.

```text
One vertical 9:16 still editorial illustration, almost directly overhead. A worn wooden desk in an empty sales office late in the day. A dark office phone with its handset in the cradle sits slightly to the left of a warm ivory sticky note. The note is the main subject: flat, almost square to the camera, with parallel horizontal edges. Leave its face entirely blank. It must cover the central area from about 30% to 70% of the image width and from 44% to 53% of the image height so a word can be placed there later. Put a pen and a closed folder to the side. Use long afternoon shadows, matte watercolor, dark ink #252321, warm paper #EEE6D7 and fine pencil hatching. The office feels quiet and ordinary. No writing, scribbles, logos, numbers or people.
```

## 4. Сопоставление · 13–19 с · frame4.png

Диктор — «FaktOps автоматически сопоставил разговоры с данными CRM». На 2,5-й секунде сцены появится «ДАННЫЕ СОПОСТАВЛЕНЫ». Звуки — перелистывание и мягкий удар штампа.

```text
One vertical 9:16 investigative-newspaper illustration, seen straight from above. Exactly two small archival fragments sit side by side near the middle of warm newsprint #EEE6D7. On the left is a printed telephone waveform and a small black phone icon. On the right is a simple CRM activity card with a few blank rows and one empty callback row. One thin muted burgundy line #91382F connects the conversation fragment to that row. Editorial dark ink #252321, subtle halftone and hand-drawn texture. Clear at mobile size. Keep the lower middle of the page, around 68% of frame height, empty for an editorial stamp. No readable text, numerals, brand marks, people, hands or extra panels. The camera and paper are static.
```

## 5. Борис читает газету · 19–25 с · frame5.png

Диктор — «Утром Борис узнал, где терялись клиенты. Без ручного прослушивания звонков». Шапка «ОБЕЩАННЫХ ЗВОНКОВ НЕ БЫЛО». На 1,2-й секунде сцены — «ВЫЯВЛЕНО АВТОМАТИЧЕСКИ» и сухой удар печати. Для первого прогона используется готовая иллюстрация. Координаты пара и штампа в раскадровке привязаны к её композиции.

```text
One vertical 9:16 hand-drawn editorial illustration. Match the exact Boris character in the attached reference: stocky silver-gray fluffy cat, broad cheeks, amber eyes, small reading glasses, charcoal suit, white shirt and restrained burgundy tie. Use the second reference for framing: a quiet kitchen in morning window light, seated Boris looking down at a large folded broadsheet with restrained realization, a ceramic cup on the table at lower left. Keep the top 15% clear of ears and furniture detail for a headline. Position the center of the cup rim around 28% across and 75% down the image. Leave room above its rim for a small animated wisp and keep the lower-right area around 45–90% across and 69–78% down relatively quiet for a stamp. Ink crosshatching, quiet matte watercolor, warm newsprint #EEE6D7, charcoal #252321, muted burgundy #91382F. The open broadsheet can show a small ink cityscape and abstract column rules. No readable words, logos, numerals or speech bubbles.
```

## 6. Заставка · 25–29 с · frame6.png

Диктор — «FaktOps. Бизнес без слепых зон». Скрипт добавит знак FaktOps, слоган, штамп и faktops.ru. Можно использовать несколько тихих щелчков пишущей машинки.

```text
One vertical 9:16 flat background for the closing card of an adult business-satire series. Fill the image with warm uncoated newsprint #EEE6D7, faint paper fibers and extremely subtle old-print grain. Use an even tone with generous uninterrupted space, especially in the center and upper half. Straight-on, flat, and clean enough to read dark editorial typography on a phone. No characters, cups, objects, vignette, frames, decorative columns, text or logos.
```

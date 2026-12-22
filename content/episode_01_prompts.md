# «Исчезнувшие клиенты» · 5 кадров, 25 секунд

Заголовки и тайминги берём из [раскадровки](episode_01.json). Она же содержит текст диктора в полях `narration`. [Визуальный гайд](FaktOps_visual_style_guide.md)

## Сценарий

| Время | Заголовок | Озвучка |
| --- | --- | --- |
| 0–3 с | ИСЧЕЗНУВШИЕ КЛИЕНТЫ | У Бориса начали исчезать клиенты. |
| 3–8 с | ОБЕЩАЛИ ПЕРЕЗВОНИТЬ. НО ЭТО НЕ ТОЧНО | Менеджеры обещали перезвонить. Иногда даже перезванивали. |
| 8–15 с | ТЕМ ВРЕМЕНЕМ У АРКАДИЯ | А у Аркадия FaktOps сам сверял обещания в разговорах с историей звонков. |
| 15–17 с | ЗАТЕСТИМ. | Затестим, — решил Борис. |
| 17–25 с | ПРОПАВШИЕ НАЙДЕНЫ | Борис собирался искать новых клиентов. Оказалось, сначала стоило перезвонить старым. |

Произношение в третьей сцене — «Факт Опс». Финальная реплика читается с короткой паузой после «клиентов». Последний кадр держим на Борисе с газетой до самой склейки.

## Общая композиция

Сохраняйте PNG вертикально в 9:16. Для кадров 1, 4 и 5 приложите [портрет Бориса](<Подозрительный отчёт Бориса-2.png>), для кадра 5 добавьте [Бориса с газетой](<Борис читает утреннюю газету-1.png>). В кадрах с заголовком оставляем малодетальную полосу на 10–19% высоты, в кадрах 4 и 5 достаточно 10–15%. За пределами полосы продолжается интерьер. В крупном плане ориентиры для Бориса — верх ушей около 24%, глаза около 38%. Заголовки добавляет конвейер. FaktOps оформляем как название газеты в кадрах 3 и 5, без адреса сайта. Название на самой газете можно набрать при подготовке PNG, если генератор исказил буквы.

## 1. Крючок · frame1.png

```text
Vertical 9:16 hand-drawn editorial illustration for an adult business satire. Match the attached Boris portrait: a stocky silver-gray fluffy cat director with amber eyes, small reading glasses, charcoal suit, white shirt and muted burgundy tie. Show a tight portrait at his worn wooden desk, visibly surprised by an unexpected gap in a report. Highest ear tip at about 24% down the frame, eyes around 38%. Keep a low-detail band only between 10% and 19% down the frame. Continue the office wall texture and window light above and around the band. Expressive dark ink, pencil hatching, matte watercolor and warm paper. Fixed camera, no generated text.
```

Звук — короткий шелест бумаги.

## 2. Обещали перезвонить · frame2.png

```text
Vertical 9:16 editorial illustration in dark ink, pencil crosshatching and matte watercolor on warm textured paper. A lanky adult ginger cat sales manager with a rolled-up shirt and loose tie holds an office telephone receiver beside a cluttered desk. He looks casually convincing while an unchecked note sits near his paw. Everyday sales office, soft daylight, dry humor, restrained burgundy accents. Keep a low-detail band for the headline between 10% and 19% down the frame, then let the room continue naturally above and around it. No generated text, fixed camera.
```

Звук — короткий офисный звонок.

## 3. Тем временем у Аркадия · frame3.png

```text
Vertical 9:16 hand-drawn editorial illustration in the same warm office-satire world. Arkady, an adult anthropomorphic cat director with short dark tabby fur and a neat navy cardigan, calmly reads his morning newspaper at a practical wooden desk. If an approved Arkady portrait is supplied, use it as the character reference. Turn the front page slightly toward the camera. Leave a clean, flat masthead area for the newspaper name. Use understated lines and marks for two corresponding paper records, a promised callback and a call history. Keep a low-detail band from 10% to 19% down the frame for the scene headline. Fixed camera, restrained expression, no generated text.
```

## 4. Затестим · frame4.png

```text
Vertical 9:16 close portrait in the existing Boris office. Match the reference character and keep his glasses, charcoal suit and muted burgundy tie. Boris looks briefly over the top of his reading glasses toward the camera, already making up his mind. Closed mouth, slightly lifted brow, understated comic timing. Highest ear tip around 24% and eyes around 38% down the frame. Use continuous office texture with a low-detail band at 10–15% down for a short headline. Hand-drawn ink and pencil on warm paper. Fixed camera, no generated text.
```

## 5. Пропавшие найдены · frame5.png

```text
Vertical 9:16 editorial illustration matching the attached Boris portrait and his established office. Boris reads his own morning newspaper with the same masthead layout as Arkady's edition. The expression is a restrained recognition of the obvious. Face and folded paper are both legible, with a ceramic cup on the table and clear space above its rim for a thin plume of steam. Leave a clean masthead area angled as little as possible and reserve only 10–15% down the frame for the scene headline. Warm paper, pencil hatching and matte watercolor. Fixed camera, no generated text.
```

В монтаже остаётся лёгкий пар над чашкой. Если положение чашки изменилось, обновите `steam_origin` в раскадровке. Формат координат — 1080 × 1920.

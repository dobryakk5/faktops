# Приёмка выпуска 001 «Исчезнувшие клиенты»

Статус — собран, ожидает утверждения. Монтажный мастер хранится в `content/.local/episode-01-archive/faktops-episode-01-live.mp4`.

- Пять сцен, 870 кадров за 29 секунд. Разрешение 1080 × 1920, 30 кадров/с, H.264 и AAC.
- Сохранён первый кадр с Борисом. Для сцен 3 и 4 взяты «Аркадий читает FaktOps.png» и «Борис в задумчивом кабинете.png». Для сцен 2 и 5 использован встроенный ImageGen. [Промпты и референсы](../../episode_01_prompts.md).
- Шапки сцен 1 и 4 размещены на полосах исходных изображений. У Аркадия компактная контрастная шапка. Пар поднимается над кружками во всех пяти сценах. В сценах 1 и 5 на отчёте появляются пометки. В сцене 3 облака движутся внутри газетного рисунка. Финальная склейка на Борисе с трубкой, без отдельной заставки. Сюжетный штамп в пятой сцене опционален и в мастер не вошёл.
- Озвучка из пользовательской записи. Оговорка перед третьей репликой и длинные межсценовые паузы вырезаны, темп сохранён. Границы сцен от начала мастера — 0, 3,9, 10, 17,4 и 21 с.
- Валидатор раскадровки завершился без ошибок и предупреждений. Проверен контактный лист и декодирование экспортированного видео. Просмотр на физическом телефоне остаётся за автором.

## Remotion, редакция 4

План [remotion-v4.json](remotion-v4.json) использует пять клипов Kling и общую звуковую дорожку из второй редакции. На 13,7 с появляется «Затестим», ниже — «Подумал Борис». Две анимации сопоставляют обещание с тишиной и обратный звонок с заказом. В примере сводки используются условные числа. Финал с оплатой — сюжетная развязка вымышленной истории.

С 22,5 до 25,4 с — новая иллюстрация `boris-paid.png` и анимированный штамп со звуком механической кассы. Референс — `frame5.png`. Промпт для встроенного ImageGen:

> Create a NEW portrait 9:16 full-bleed final illustration, next moment of this original illustrated story. Identical Boris, fluffy broad grey tabby cat director with amber eyes, little round gold spectacles low on nose, charcoal suit, burgundy tie, same old-fashioned modest office, warm sepia ink crosshatching on watercolor paper. Different composition: closer straight-on view. The call is over. Black phone resting on its base at left edge. Boris looks down with unmistakably delighted, satisfied closed-mouth smile, half closed contented eyes, proud chest, paws together by three growing stacks of gleaming gold ruble coins on his desk in front of him. A small invoice beside them. Make coins very clear around 68% image height. Keep upper quarter as uninterrupted warm light office wall for editorial header. No text, no charts, no banners, no titles, no numbers. Charming dry adult satire. Match the reference illustration's quality, brushwork, facial identity and palette.

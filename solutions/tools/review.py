"""Static reading paths and consultation blocks for public pages."""
import re
from html import escape, unescape

READ = {
    'start': ('avtomatizaciya-biznes-processov', 'Как выбрать первый процесс для автоматизации'),
    'risk': ('ushcherb-ot-ii-avtomatizacii', 'Где ошибки ИИ обходятся дорого'),
    'safety': ('bezopasnost-ii-agentov', 'Как проверить доступы ИИ-агентов'),
    'injection': ('prompt-injection', 'Как чужой текст меняет поведение агента'),
    'money': ('kalkulyator-ii', 'Рассчитать стоимость и окупаемость'),
    'effect': ('effekt-ot-vnedreniya-ii', 'Как измерить эффект внедрения ИИ'),
    'choose': ('kak-vybrat-podryadchika-po-ii', 'Пять вопросов подрядчику'),
    'pilot': ('pilot', 'Как проходит пилот по неделям'),
    'catalog': ('use-cases', 'Найти решение для своей задачи'),
}
OFFERS = {
    '/diagnostika.html': ('Обсудим вашу задачу?', 'За 20 минут определим первый шаг. Если вы завершили диагностику, вместе с заявкой отправим ваши ответы и рекомендации в Telegram специалисту FaktOps.', 'effect pilot'),
    '/': ('С какого процесса начать?', 'Найдём, где команда теряет время, и выберем один шаг для проверки.', 'start money'),
    '/materialy.html': ('Как применить это в вашей компании?', 'Возьмём один пример из вашей работы и определим первый шаг.', 'catalog pilot'),
    '/local-ai.html': ('Где разместить ИИ для вашей задачи?', 'Обсудим ограничения по данным и сравним локальный и облачный варианты.', 'safety money'),
    'start': ('Что автоматизировать первым?', 'Разберём путь одной заявки и найдём самое долгое ожидание.', 'effect choose'),
    'risk': ('Во что может обойтись ошибка агента?', 'Выберем одно действие, оценим последствия и решим, где нужна проверка человеком.', 'safety injection'),
    'safety': ('Какие права нужны вашему агенту?', 'Разберём один сценарий и определим, какие доступы можно убрать. Пароли и документы не нужны.', 'injection risk'),
    'injection': ('Что агенту разрешено делать с письмами?', 'Разберём, где входящий текст может повлиять на действия агента и что стоит ограничить.', 'safety risk'),
    'money': ('Проверим расчёт вместе?', 'Обсудим затраты и допущения, которые сильнее всего влияют на окупаемость. Цифры из калькулятора останутся у вас.', 'effect pilot'),
    'effect': ('Как понять, что пилот сработал?', 'Выберем показатель, исходный замер и условие остановки для вашего процесса.', 'money pilot'),
    'choose': ('Что уточнить до подписания договора?', 'Обсудим состав работ, регулярные расходы и критерии приёмки. Сам договор присылать не нужно.', 'effect pilot'),
    'pilot': ('Что проверим на вашем пилоте?', 'Определим границы задачи, нужные данные и критерий успеха. Стоимость самого пилота согласуем отдельно.', 'effect choose'),
    'catalog': ('Какое решение подойдёт вам?', 'Сопоставим вашу задачу со сценариями из каталога и выберем один для проверки.', 'start pilot'),
}


def review(source, route):
    if route == '/privacy.html':
        return source
    key = next((k for k, (slug, _) in READ.items() if route == f'/{slug}.html'), route)
    if route.startswith('/solutions/'):
        title = unescape(re.sub('<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', source, re.S)[1])).strip()
        heading, intro, links = 'Как это будет работать у вас?', f'Разберём сценарий «{title}» на вашем примере и выберем способ проверки.', 'effect pilot'
    else:
        heading, intro, links = OFFERS[key]
        title = heading
    cards = ''
    for item in links.split():
        slug, label = READ[item]
        anchor = '#pilot-plan' if item == 'pilot' else ''
        cards += f'<a href="/{slug}.html{anchor}">{label}<span aria-hidden="true">→</span></a>'
    block = f'''<!-- review:start -->
<div class="fo-next">
  <nav aria-label="Что дальше"><h2>Что дальше</h2><div>{cards}</div></nav>
  <section id="review" aria-labelledby="review-title">
    <div class="fo-offer">
      <strong>Бесплатный разбор · 20 минут</strong>
      <h2 id="review-title">{escape(heading)}</h2>
      <p>{escape(intro)}</p>
      <a href="https://t.me/Pavel_Architect" target="_blank" rel="noopener noreferrer">Написать в Telegram ↗</a>
    </div>
    <form class="ym-hide-content ym-disable-submit" action="/api/lead" method="post">
      <input type="hidden" name="scenario" value="Разбор 20 мин · {escape(title[:150])}">
      <input type="hidden" name="note" value="Страница: https://faktops.ru{route}">
      <input hidden name="website" autocomplete="off" tabindex="-1">
      <label>Телефон или Telegram<input required type="text" name="contact" maxlength="160" placeholder="+7 … или @username" autocapitalize="off" spellcheck="false"></label>
      <label class="fo-consent"><input required type="checkbox" name="consent" value="yes"><span>Согласен на обработку данных заявки для обратной связи и передачу уведомления через Telegram. <a href="/privacy.html" target="_blank" rel="noopener">Обработка данных</a></span></label>
      <button type="submit" disabled>Записаться на разбор</button>
      <p role="status" aria-live="polite">Свяжемся с вами, чтобы выбрать время созвона.</p>
      <noscript>Включите JavaScript или напишите в Telegram.</noscript>
    </form>
  </section>
</div>
<!-- review:end -->'''
    source = re.sub(r'<!-- review:start -->.*?<!-- review:end -->', '', source, flags=re.S)
    if route in ('/', '/pilot.html', '/local-ai.html'):
        source = re.sub(r'<section class="cta"[^>]*>.*?</section>', '', source, flags=re.S)
    if route == '/pilot.html' and 'id="pilot-request"' not in source:
        source = source.replace('</main>', '<div id="pilot-request"></div></main>')
    assert source.count('</main>') == 1
    if route == '/diagnostika.html':
        block = re.sub(r'  <nav .*?</nav>\n', '', block)
    return source.replace('</main>', block + '</main>')

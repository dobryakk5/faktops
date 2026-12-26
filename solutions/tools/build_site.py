"""Generate static public catalogue pages and sitemap from the approved solution register."""
from pathlib import Path
from html import escape
import json
from catalog import ROOT, load_catalog, export_catalog
from site_navigation import apply_navigation

SITE = ROOT.parent
OUT = SITE / 'public-solutions'
BASE = 'https://faktops.ru'
SCOPE = {'priority_pilot':'Приоритетный пилот','custom_pilot':'Индивидуальный проект','discovery':'Предпроектное исследование'}
def e(x): return escape(str(x), quote=True)
def url(c): return '/solutions/' + c['id'].replace('.','/') + '/'
def durl(d):return '/solutions/' + d['id'] + '/'
def items(values):return '<ul>'+''.join('<li>'+e(x)+'</li>' for x in values)+'</ul>'
def panel(title,body):return '<section class="detail-panel"><h2>'+e(title)+'</h2>'+body+'</section>'
def p(text):return '<p>'+e(text)+'</p>'
def dt(label,value):return '<dt>'+e(label)+'</dt><dd>'+e(value)+'</dd>'
def label(c):return '<span class="scope-label">'+e(SCOPE[c['delivery_scope']])+'</span>'
def cta(c):return '<button class="btn primary detail-cta" data-open data-scenario="'+e(c['name'])+'">Обсудить задачу <span class="arrow">↗</span></button>'
def main_intro(crumb,title,lead,extra=''):
    return '<main id="home"><section class="case-hero"><div class="wrap"><div class="crumb"><a href="/">Главная</a> / '+crumb+'</div><div class="catalog-intro"><h1>'+e(title)+'</h1><p class="lead">'+e(lead)+'</p>'+extra+'</div></div></section>'
def card(c,facets):
    search=' '.join([c['name'],c['problem'],c['approach'],facets['processes'][c['process']],*[facets['technologies'][t] for t in c['technology_tags']]])
    attrs={'domain':c['domain'],'process':c['process'],'industry':' '.join(c['industries']),'buyer':' '.join(c['buyers']),'goal':' '.join(c['goals']),'technology':' '.join(c['technology_tags']),'deployment':' '.join(c['deployment_options']),'scope':c['delivery_scope'],'search':search}
    return '<article class="use-card" id="'+e(c.get('legacy_anchor',c['id'].split('.')[1]))+'" data-catalog-card '+ ' '.join('data-'+k+'="'+e(v)+'"' for k,v in attrs.items())+'>'+label(c)+'<h3><a href="'+url(c)+'">'+e(c['name'])+'</a></h3>'+p(c['problem'])+'<a class="card-link" href="'+url(c)+'">Подробнее →</a></article>'
def options(values):
    return '<option value="">Все</option>'+''.join('<option value="'+e(k)+'">'+e(v['name'] if isinstance(v,dict) else v)+'</option>' for k,v in values.items())
def filter_panel(domains,facets,n):
    fields=[('domain','Направление',{d['id']:d['name'] for d in domains}),('process','Бизнес-процесс',facets['processes']),('industry','Отрасль',facets['industries']),('buyer','Заказчик внутри компании',facets['buyers']),('goal','Цель',facets['goals']),('technology','Технология',facets['technologies']),('deployment','Размещение',facets['deployment']),('scope','Формат проекта',SCOPE)]
    return '<section class="catalog-filter" data-catalog-filter><div class="facet-grid"><label>Поиск<input type="search" placeholder="Например, тендеры или CRM"></label>'+''.join('<label>'+e(title)+'<select name="'+name+'">'+options(values)+'</select></label>' for name,title,values in fields)+'</div><div class="filter-status"><span id="catalog-count" role="status" aria-live="polite">Показано: '+str(n)+' из '+str(n)+'</span><button type="button" class="catalog-reset" data-catalog-reset>Сбросить фильтры</button></div></section>'
def write(path,content):
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text(content,encoding='utf-8')
def build():
    data=export_catalog(load_catalog(),public=True)
    domains=data['domains']; facets=data['facets']; cards=[c for d in domains for c in d['solutions']]
    template=(ROOT/'templates/catalog-page.html').read_text()
    opts='<option value="">Не выбрано (необязательно)</option>'+''.join('<option>'+e(c['name'])+'</option>' for c in cards)+'<option>Другой процесс</option>'
    def page(title,desc,canonical,body):
        result=template
        for k,v in {'TITLE':e(title+' — FaktOps'),'DESCRIPTION':e(desc),'CANONICAL':e(BASE+canonical),'BODY':body,'OPTIONS':opts}.items():result=result.replace('{{'+k+'}}',v)
        return apply_navigation(result, canonical)
    lead='Выберите задачу по бизнес-процессу, отрасли или цели. Проверяем применимость на ваших данных и согласуем критерии успеха до внедрения.'
    intro_extra = (
        '<p class="catalog-note">Это каталог предлагаемых сценариев, а не список завершённых клиентских внедрений.</p>'
        '<p><a class="text-link" href="/bezopasnost-ii-agentov.html">Безопасность ИИ-агентов и правовая проверка</a></p>'
        '<p><a class="text-link" href="/avtomatizaciya-biznes-processov.html">Автоматизация бизнеса: с чего начать</a></p>'
        '<p><a class="text-link" href="/kak-vybrat-podryadchika-po-ii.html">Как выбрать подрядчика по внедрению ИИ</a></p>'
        '<p><a class="text-link" href="/kalkulyator-ii.html">Калькулятор стоимости и окупаемости ИИ</a></p>'
    )
    body=main_intro('Возможности','Каталог ИИ-решений для бизнеса',lead,intro_extra)
    safety = (ROOT / 'templates' / 'agent-safety.html').read_text(encoding='utf-8')
    body+='<div class="wrap">'+safety+'<div class="domain-links">'+''.join('<a href="'+durl(d)+'">'+e(d['name'])+'<small>'+str(len(d['solutions']))+' решений</small></a>' for d in domains)+'</div>'+filter_panel(domains,facets,len(cards))+'<p id="catalog-empty" hidden>Ничего не найдено. Измените фильтры или запрос.</p>'
    for d in domains:
        body+='<section class="catalog-section" data-catalog-domain><div class="catalog-heading"><h2>'+e(d['name'])+'</h2><a href="'+durl(d)+'">Все решения направления →</a></div><p>'+e(d['description'])+'</p><div class="catalog-grid">'+''.join(card(c,facets) for c in d['solutions'])+'</div></section>'
    body+='</div></main>'
    write(SITE/'use-cases.html',page('Каталог ИИ-решений',lead,'/use-cases.html',body))
    routes=[]
    for d in domains:
        body=main_intro('<a href="/use-cases.html">Возможности</a> / '+e(d['name']),d['name'],d['description'])
        body+='<section class="wrap catalog-section"><div class="catalog-grid">'+''.join(card(c,facets) for c in d['solutions'])+'</div><p class="catalog-note">Решения предлагаются для оценки применимости, пилота или индивидуальной разработки.</p><a href="/use-cases.html">← Весь каталог</a></section></main>'
        path=OUT/d['id']/'index.html';write(path,page(d['name'],d['description'],durl(d),body));routes.append(durl(d))
        for c in d['solutions']:
            slug=c['id'].split('.')[1]
            body=main_intro('<a href="/use-cases.html">Возможности</a> / <a href="'+durl(d)+'">'+e(d['name'])+'</a>',c['name'],c['problem'],label(c)+cta(c))
            body+='<div class="wrap catalog-section detail-grid"><div>'
            body+=panel('Как работает решение',p(c['approach'])+'<h3>Что получает компания</h3>'+items(c['deliverables'])+'<h3>Ожидаемая польза</h3>'+items(c['expected_benefits']))
            body+=panel('Что потребуется', '<dl>'+''.join(dt(facets['data_sources'][r['source']],r['requirement']) for r in c['data_requirements'])+'</dl>')
            body+=panel('Как проверяется результат',p(c['pilot']['method'])+'<h3>Метрики проверки</h3><dl>'+''.join(dt(facets['metrics'][m['id']],m['measurement']) for m in c['pilot']['metrics'])+'</dl>')
            body+=panel('Ограничения',items(c['limitations'])+p(c['deployment_note']))
            body+='</div><aside>'
            detail=dt('Бизнес-процесс',facets['processes'][c['process']])+dt('Отрасли',', '.join(facets['industries'][x]['name'] for x in c['industries']))+dt('Заказчик',', '.join(facets['buyers'][x] for x in c['buyers']))+dt('Цели',', '.join(facets['goals'][x] for x in c['goals']))+dt('Технологии',', '.join(facets['technologies'][x] for x in c['technology_tags']))+dt('Размещение',', '.join(facets['deployment'][x] for x in c['deployment_options']))
            body+=panel('Применимость','<dl>'+detail+'</dl>')
            body+=panel('Формат сотрудничества',label(c)+p(c['offer_note'])+p('Сроки, стоимость и состав интеграции определяются после оценки исходных данных.')+cta(c))
            body+='</aside></div><section class="wrap catalog-section"><h2>Другие решения направления</h2><div class="catalog-grid">'+''.join(card(x,facets) for x in d['solutions'] if x['id']!=c['id'])+'</div><p><a href="/use-cases.html">← Весь каталог</a></p></section></main>'
            write(OUT/d['id']/slug/'index.html',page(c['name'],c['problem'],url(c),body));routes.append(url(c))
    public_pages = [
        '/', '/use-cases.html', '/local-ai.html', '/pilot.html',
        '/avtomatizaciya-biznes-processov.html', '/kak-vybrat-podryadchika-po-ii.html',
        '/kalkulyator-ii.html', '/bezopasnost-ii-agentov.html', '/prompt-injection.html',
        '/materialy.html', '/ushcherb-ot-ii-avtomatizacii.html', '/effekt-ot-vnedreniya-ii.html', '/diagnostika.html', *routes,
    ]
    write(SITE/'sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+BASE+x+'</loc></url>\n' for x in public_pages)+'</urlset>\n')
    print(f'Generated {len(cards)} solution pages, {len(domains)} domain pages and catalogue.')
if __name__=='__main__':build()

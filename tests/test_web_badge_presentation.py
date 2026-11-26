"""Badge presentation through real assets and the existing loopback browser harness.

Run --browser with an existing Playwright/Chromium Python. The genuine response
is exported through the project Python and real API; novel controls are synthetic.
No live store requests, browser/server processes left running, or new dependencies.
"""

import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen

from test_web_overflow import synthetic_http

ROOT = Path(__file__).resolve().parents[1]
FALLBACK = 'Подробные условия не представлены. Уточните их в источнике.'
FEED = 'Цена снижена относительно прежней цены в каталоге.'
COMPARISON = ('Сравнение относится к выбранному варианту товара. '
              'Подробные условия — в источнике.')
LITERAL = '<img src=x onerror="window.badgeInjected=1"> Только для новых клиентов'
SOURCE = 'https://example.invalid/synthetic-evidence/' + 'long-path-' * 25


def genuine_response():
    from fastapi.testclient import TestClient

    from search import project_path
    from search.api import create_app
    from search.feed import parse_feed

    products = parse_feed(project_path('tests/fixtures/feed_sample.xml'))
    with TestClient(create_app(products=products)) as client:
        response = client.get('/search', params={'q': 'astra linux'})
        assert response.status_code == 200
        return response.json()


def novel_response():
    # Deliberately novel metadata: no implied discount, dates or saving amounts.
    cases = [
        ({'evidence_status': 'dated_snapshot',
          'conditions': {'title': 'SYNTHETIC акция', 'unexpected': {'discount': 99}}},
         'Условия акции — в источнике.'),
        ({'evidence_status': 'dated_comparison',
          'conditions': {'own_offer': {'price': 123}, 'competitor_offer': {'price': 456}}},
         COMPARISON),
        ({'conditions': LITERAL}, LITERAL),
        ({}, FALLBACK),
        ({'conditions': {'nested': [LITERAL, {'expires': '2099-12-31'}]}}, FALLBACK),
        ({'conditions': []}, FALLBACK),
        ({'conditions': None}, FALLBACK),
        ({'conditions': '   '}, FALLBACK),
        ({'evidence_status': 'feed', 'conditions': {'price': 99, 'oldprice': 12}}, FALLBACK),
        ({'evidence_status': 'feed', 'conditions': {'price': '12', 'oldprice': 99}}, FALLBACK),
        ({'conditions': {'price': 12, 'oldprice': 99}}, FALLBACK),
    ]
    cards, expected = [], []
    for index, (badge, explanation) in enumerate(cases):
        cards.append({
            'product_key': f'synthetic:badge-{index}', 'name': f'SYNTHETIC товар {index}',
            'section': 'SYNTHETIC проверка представления', 'selected_sku': 'verified',
            'variants': [
                {'sku': 'verified', 'name': 'Проверенный вариант', 'price': None},
                {'sku': 'other', 'name': 'Другой вариант', 'price': None},
            ],
            'badges': [{'label': 'SYNTHETIC доказательство', 'source': SOURCE,
                        'date': '2026-11-26', **badge}],
        })
        expected.append(explanation)
    return {'query': 'synthetic', 'results': cards, 'recommendations': []}, expected


def test_a1_genuine_feed_discount_passes_through_real_search_api():
    data = genuine_response()
    first = data['results'][0]
    assert first['product_key'] == 'group:121231'
    badge = first['badges'][0]
    assert badge['label'] == 'Акция' and badge['evidence_status'] == 'feed'
    assert badge['conditions']['sku'] == first['selected_sku']
    assert badge['conditions']['oldprice'] > badge['conditions']['price'] > 0
    assert badge['date'] and badge['source'] == first['url']


def test_a2_novel_controls_delivered_with_actual_assets():
    data, expected = novel_response()
    assert len(data['results']) == len(expected) == 11
    with patch('test_web_overflow.synthetic_response', return_value=data), synthetic_http() as url:
        with urlopen(url + '/search?q=synthetic') as response:
            assert json.load(response) == data
        with urlopen(url + '/app.js') as response:
            assert response.read() == (ROOT / 'web/app.js').read_bytes()


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    exported = subprocess.run(
        ['uv', 'run', '--offline', '--no-sync', 'python', str(Path(__file__)), '--export'],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    genuine = json.loads(exported.stdout)
    novel, expected = novel_response()
    observations = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for width in (1280, 360):
                for name, data in [('genuine', genuine), ('synthetic', novel)]:
                    with patch('test_web_overflow.synthetic_response', return_value=data):
                        with synthetic_http() as origin:
                            page = browser.new_page(viewport={'width': width, 'height': 800})
                            errors = []
                            page.on('pageerror',
                                    lambda error, found=errors: found.append(str(error)))
                            # External images/links are evidence only; never acquire them.
                            page.route('**/*', lambda route: route.continue_()
                                       if route.request.url.startswith(origin + '/')
                                       else route.abort())
                            try:
                                page.goto(origin)
                                page.locator('#query').fill(data['query'])
                                page.locator('#search-form button').click()
                                cards = page.locator('#results .card')
                                expect(cards).to_have_count(len(data['results']))
                                checks = ([(0, FEED)] if name == 'genuine'
                                          else list(enumerate(expected)))
                                for index, explanation in checks:
                                    card = cards.nth(index)
                                    badge = card.locator('.badge').first
                                    evidence = data['results'][index]['badges'][0]
                                    expect(badge).to_be_visible()
                                    expect(badge.locator('p')).to_have_text(explanation)
                                    text = badge.inner_text()
                                    assert evidence['label'] in text and evidence['date'] in text
                                    internal = ('{', '}', 'oldprice', 'conditions', 'own_offer')
                                    assert not any(key in text for key in internal)
                                    link = badge.locator('.evidence a')
                                    expect(link).to_have_attribute('href', evidence['source'])
                                    expect(link).to_have_attribute('target', '_blank')
                                    link.focus()
                                    expect(link).to_be_focused()
                                    box = link.bounding_box()
                                    assert box['x'] >= 0 and box['x'] + box['width'] <= width
                                    # Dispatch the real select change to exercise the SKU guard.
                                    select = card.locator('select')
                                    select.select_option('1')
                                    expect(select).to_have_value('1')
                                    expect(badge).to_be_hidden()
                                    select.select_option('0')
                                    expect(select).to_have_value('0')
                                    expect(badge).to_be_visible()
                                assert page.evaluate(
                                    'document.documentElement.scrollWidth') == width
                                assert page.evaluate('window.badgeInjected || null') is None
                                injected = '.badge img, .badge script, .badge [onerror]'
                                assert page.locator(injected).count() == 0
                                assert not errors, errors
                                observations.append({'viewport': width, 'case': name,
                                                     'badges_checked': len(checks)})
                            finally:
                                page.close()
        finally:
            browser.close()
            assert not browser.is_connected()
    print(json.dumps({'observations': observations,
                      'cleanup': 'browser and temporary HTTP servers closed'}))


if __name__ == '__main__':
    if '--export' in sys.argv:
        print(json.dumps(genuine_response()))
    elif '--browser' in sys.argv:
        browser_check()

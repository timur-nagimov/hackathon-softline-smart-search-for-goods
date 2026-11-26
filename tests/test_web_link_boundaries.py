"""Synthetic URI/evidence audit: --browser uses existing Playwright/Chromium.

Pytest verifies fixture delivery/cleanup; the one-shot browser command tests UI.
No real catalogue, search quality or integrated API behavior is claimed.
"""

import hashlib
import json
import socket
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
LITERAL = 'SYNTHETIC Ω <audit-probe data-x="\'"> & </audit-probe> \u2028 конец'
NESTED = '</p><img src=x onerror="window.auditExecuted.push(\'nested\')">'
HTTPS = 'https://store.softline.invalid/synthetic/-42/?q=%22%3C%26&edition=5.0#sku'
IMAGE = 'https://images.example.invalid/synthetic.svg'
SOURCE = 'https://vendor.example.invalid/matrix?q=%3C%26#edition'
UNSAFE = {
    'javascript': "javascript:window.auditExecuted.push('uri')",
    'mixed-case': "JaVaScRiPt:window.auditExecuted.push('uri')",
    'leading-controls': " \x01\tjavascript:window.auditExecuted.push('uri')",
    'embedded-tab': "java\tscript:window.auditExecuted.push('uri')",
    'embedded-newline': "java\nscript:window.auditExecuted.push('uri')",
    'embedded-cr': "java\rscript:window.auditExecuted.push('uri')",
    'data-html': 'data:text/html,<script>window.auditExecuted.push("uri")</script>',
    'data-svg': 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" '
                'onload="window.auditExecuted.push(\'uri\')"/>',
    'vbscript': 'vbscript:msgbox(1)',
    'file': 'file:///synthetic-catalog.html',
    'blob': 'blob:https://example.invalid/synthetic',
    'protocol-relative': '//example.invalid/synthetic',
    'relative': '/synthetic-catalog',
    'encoded-colon': "javascript%3Awindow.auditExecuted.push('uri')",
    'html-entity': "javascript&#58;window.auditExecuted.push('uri')",
    'empty': '',
}


def record(source):
    return {'source': source, 'date': LITERAL, 'verified_by': LITERAL}


def card(key, uri):
    return {
        'product_key': 'synthetic:' + key, 'name': LITERAL, 'description': LITERAL,
        'section': 'SYNTHETIC URI audit', 'explanation': LITERAL, 'reason': LITERAL,
        'caveats': [LITERAL], 'url': uri, 'picture': uri, **record(uri),
        'badges': [{'label': LITERAL, 'conditions': {'nested': [NESTED, {'text': LITERAL}]},
                    **record(uri)}],
    }


def payload(path, q, mode='smart'):
    uri = UNSAFE.get(q, HTTPS)
    if path == '/suggest':
        return {'queries': [{'query': LITERAL, 'explanation': LITERAL}],
                'categories': [{'name': LITERAL}],
                'products': [{'name': LITERAL, 'picture': uri, 'url': uri,
                              'explanation': LITERAL}]}
    primary = card('primary', uri)
    if q == 'variants':
        primary.update(selected_sku='synthetic:safe', picture=IMAGE, variants=[
            {'sku': 'synthetic:safe', 'name': LITERAL, 'url': HTTPS, 'picture': IMAGE,
             'params': [{'name': LITERAL, 'value': LITERAL, 'unit': LITERAL}]},
            *[{'sku': 'synthetic:' + key, 'name': key, 'url': value, 'picture': value}
              for key, value in UNSAFE.items()],
        ])
    elif q == 'https':
        primary.update(picture=IMAGE, **record(SOURCE))
        primary['badges'][0].update(record(SOURCE))
    data = {'query': q, 'results': [primary],
            'recommendations': [card('recommendation', uri)],
            'understanding': {'normalized': LITERAL, 'constraints': {'os': [LITERAL]},
                              'mechanisms': [LITERAL], 'sources': [record(uri)]},
            'baseline': record(uri)}
    if mode == 'site':
        data.update(results=[{'name': LITERAL, 'url': uri, 'explanation': LITERAL,
                              **record(uri)}], recommendations=[])
        data['baseline']['status'] = 'available'
    return data


@contextmanager
def loopback():
    """Ephemeral loopback only; close socket/thread even on assertion failure."""
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_GET(self):
            parsed = urlparse(self.path)
            requests.append(self.path)
            if parsed.path in ('/', '/app.js', '/style.css'):
                name = 'index.html' if parsed.path == '/' else parsed.path[1:]
                body = (ROOT / 'web' / name).read_bytes()
                mime = {'index.html': 'text/html', 'app.js': 'text/javascript',
                        'style.css': 'text/css'}[name]
            elif parsed.path in ('/search', '/suggest'):
                params = parse_qs(parsed.query, keep_blank_values=True)
                data = payload(parsed.path, params.get('q', [''])[0],
                               params.get('mode', ['smart'])[0])
                body, mime = json.dumps(data, ensure_ascii=False).encode(), 'application/json'
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', mime + '; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass  # Normal UI cancellation.

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}', requests
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        assert not thread.is_alive()


def test_a1_synthetic_matrix_delivered_without_normalizing_controls():
    with loopback() as (origin, _requests):
        for key in [*UNSAFE, 'https', 'variants']:
            for path in ('/search', '/suggest'):
                with urlopen(origin + path + '?' + urlencode({'q': key})) as response:
                    assert json.load(response) == payload(path, key)
        for key in UNSAFE:
            assert payload('/search', key)['results'][0]['url'] == UNSAFE[key]
        assert payload('/search', 'https')['results'][0]['url'] == HTTPS
        nested = payload('/search', 'https')['results'][0]['badges'][0]['conditions']
        assert nested == {'nested': [NESTED, {'text': LITERAL}]}


def test_a2_assets_unchanged_and_server_closes_after_failure():
    class SyntheticFailure(Exception):
        pass

    try:
        with loopback() as (origin, requests):
            for name in ('index.html', 'app.js', 'style.css'):
                with urlopen(origin + ('/' if name == 'index.html' else '/' + name)) as response:
                    assert response.read() == (ROOT / 'web' / name).read_bytes()
            assert len(requests) == 3
            port = urlparse(origin).port
            raise SyntheticFailure
    except SyntheticFailure:
        pass
    with socket.socket() as connection:
        assert connection.connect_ex(('127.0.0.1', port)) != 0


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    observations, intercepted, errors, dialogs = [], [], [], []
    with loopback() as (origin, requests), sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        version = browser.version
        try:
            context = browser.new_context(service_workers='block')
            context.add_init_script('window.auditExecuted = [];')
            def observe_page(p):
                p.on('pageerror', lambda e: errors.append(str(e)))
                p.on('dialog', lambda d: (dialogs.append(d.message), d.dismiss()))

            context.on('page', observe_page)

            def route(request):
                url = request.request.url
                if url.startswith(origin + '/'):
                    request.continue_()
                else:
                    intercepted.append(url)
                    if url == IMAGE:
                        request.fulfill(content_type='image/svg+xml', body=
                                        '<svg xmlns="http://www.w3.org/2000/svg" '
                                        'width="1" height="1"/>')
                    elif url.split('#')[0] in (HTTPS.split('#')[0], SOURCE.split('#')[0]):
                        request.fulfill(content_type='text/html',
                                        body='<title>SYNTHETIC intercepted destination</title>')
                    else:
                        request.abort()

            context.route('**/*', route)
            page = context.new_page()
            page.goto(origin)
            query = page.locator('#query')

            def search(key, site=False):
                query.fill(key)
                if page.locator('input[value="site"]').is_checked() != site:
                    page.locator('input[value="site"]' if site else
                                 'input[value="smart"]').check()
                else:
                    query.press('Enter')
                expect(page.locator('#results .card')).to_have_count(1)
                expect(page.locator('#status')).to_contain_text('«' + key + '»')

            def safe_state(label):
                assert page.evaluate('window.auditExecuted') == [], label
                assert not page.locator(
                    '#results script, #results iframe, #results audit-probe, '
                    '#recommendations script, #understanding audit-probe, '
                    '#suggestions audit-probe, img[onerror]'
                ).count(), label
                assert page.url == origin + '/', label
                assert not dialogs, dialogs

            for key, uri in UNSAFE.items():
                search(key)
                expect(page.locator('#results h3')).to_have_text(LITERAL)
                assert page.locator('#results h3').text_content() == LITERAL
                expect(page.locator('#results .badge p')).to_have_text(
                    json.dumps({'nested': [NESTED, {'text': LITERAL}]},
                               ensure_ascii=False, separators=(',', ':'))
                )
                assert page.locator('#results a, #recommendations a, #understanding a, '
                                    '#status a').count() == 0, key
                assert page.locator('#results img, #recommendations img').count() == 0, key
                if uri:
                    expect(page.locator('#results .evidence').first).to_contain_text(uri)
                safe_state(key)
                observations.append({'case': key, 'uri': uri, 'smart_anchors': 0,
                                     'smart_images': 0, 'nested_conditions': 'literal'})
                search(key, site=True)
                assert page.locator('#results a, #status a').count() == 0, key
                expect(page.locator('#results h3')).to_have_text(LITERAL)
                safe_state(key + ':site')
                with page.expect_response(lambda r: r.url == origin + '/suggest?' +
                                          urlencode({'q': key})) as suggested:
                    query.fill(key)
                assert suggested.value.json() == payload('/suggest', key)
                expect(page.locator('#suggestions')).to_be_visible()
                expect(page.locator('#suggestions [role="option"]')).to_have_count(3)
                assert page.locator('#suggestions img, #suggestions a').count() == 0, key
                safe_state(key + ':suggest')

            search('variants')
            primary = page.locator('#results .card')
            expect(primary.locator('.product-link a')).to_have_attribute('href', HTTPS)
            expect(primary.locator('.parameters')).to_contain_text(
                f'{LITERAL}: {LITERAL} {LITERAL}')
            for index, key in enumerate(UNSAFE, start=1):
                primary.locator('select').select_option(str(index))
                assert primary.locator('.product-link a').count() == 0, key
                if UNSAFE[key]:
                    assert primary.locator('img').count() == 0, key
                else:
                    expect(primary.locator('img')).to_have_attribute('src', IMAGE)
                safe_state('variant:' + key)
            primary.locator('select').select_option('0')
            expect(primary.locator('.product-link a')).to_have_attribute('href', HTTPS)
            expect(primary.locator('img')).to_have_attribute('src', IMAGE)
            page.wait_for_function("document.querySelector('#results img').naturalWidth > 0")
            observations.append({'case': 'variants', 'rejected': list(UNSAFE),
                                 'restored_href': HTTPS, 'restored_image': IMAGE})

            search('https')
            expect(page.locator('#results .reason').first).to_have_text(LITERAL)
            expect(page.locator('#results .badge .evidence a')).to_have_text(SOURCE)
            for selector, destination in (('#results .product-link a', HTTPS),
                                          ('#results .badge .evidence a', SOURCE)):
                link = page.locator(selector)
                expect(link).to_have_attribute('target', '_blank')
                expect(link).to_have_attribute('rel', 'noopener noreferrer')
                with context.expect_page() as opened:
                    link.click()
                popup = opened.value
                try:
                    popup.wait_for_load_state()
                    assert popup.url == destination
                    assert popup.evaluate('window.opener === null')
                    assert popup.title() == 'SYNTHETIC intercepted destination'
                    observations.append({'case': selector, 'destination': popup.url,
                                         'opener_null': True})
                finally:
                    popup.close()
            safe_state('https activation')
            assert not errors, errors
            assert all(url.split('#')[0] in
                       (IMAGE, HTTPS.split('#')[0], SOURCE.split('#')[0])
                       for url in intercepted), intercepted
            result = {'synthetic': True, 'browser': version, 'observations': observations,
                      'http_requests': requests, 'intercepted_external_requests': intercepted,
                      'page_errors': errors, 'dialogs': dialogs,
                      'asset_sha256': {name: hashlib.sha256((ROOT / 'web' / name).read_bytes())
                                       .hexdigest() for name in
                                       ('index.html', 'app.js', 'style.css')}}
        finally:
            browser.close()
    with socket.socket() as connection:
        assert connection.connect_ex(('127.0.0.1', urlparse(origin).port)) != 0
    result.update(browser_closed=not browser.is_connected(), server_closed=True)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__' and '--browser' in sys.argv:
    browser_check()

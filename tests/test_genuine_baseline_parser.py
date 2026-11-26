"""Genuine saved-source regressions and explicitly synthetic visibility controls."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.capture_baseline import parse_results  # noqa: E402


def result_html(name="Synthetic visible result"):
    return (
        '<div class="b-search__result"><div class="b-product-item">'
        '<a class="b-product-item__description js-ecommerce-link" href="/vendor/item/">'
        f"{name}</a></div></div>"
    )


def test_global_resources_and_privacy_mentions_are_not_challenges():
    html = (
        '<link rel="preconnect" href="https://smartcaptcha.yandexcloud.net">'
        '<script src="https://smartcaptcha.yandexcloud.net/captcha.js"></script>'
        + result_html("A &amp; B")
        + '<footer>Обработка данных сервисом SmartCaptcha</footer>'
    )
    assert parse_results(html.encode()) == (
        "ok",
        [{"name": "A & B", "url": "https://store.softline.ru/vendor/item/", "product_key": None}],
    )


def test_visible_challenge_wins_over_unrelated_product_chrome():
    for challenge in (
        '<div class="smart-captcha" data-sitekey="test"></div>',
        '<iframe src="https://smartcaptcha.yandexcloud.net/challenge"></iframe>',
        '<main>Подтвердите, что вы не робот</main>',
        '<form action="/captcha"><h1>Проверка безопасности</h1></form>',
    ):
        assert parse_results((result_html() + challenge).encode()) == ("unavailable_captcha", [])


def test_hidden_and_nonresult_contexts_cannot_supply_products():
    for wrapper in (
        '<div hidden>{}</div>',
        '<div aria-hidden="true">{}</div>',
        '<div style="display: none">{}</div>',
        '<div style="visibility:hidden">{}</div>',
        '<template>{}</template>',
        '<noscript>{}</noscript>',
        '<nav>{}</nav>',
        '<footer>{}</footer>',
        '<aside>{}</aside>',
        '<div role="navigation">{}</div>',
        '<div class="recommendation-widget">{}</div>',
    ):
        assert parse_results(wrapper.format(result_html()).encode()) == ("unavailable_parse", [])
    assert parse_results(
        b'<a class="b-product-item__description" href="/vendor/item/">Decoy</a>'
    ) == ("unavailable_parse", [])


def test_hidden_challenge_does_not_override_visible_results():
    for wrapper in ('<template>{}</template>', '<div hidden>{}</div>', '<script>{}</script>'):
        html = result_html() + wrapper.format('<div class="smart-captcha">SmartCaptcha</div>')
        assert parse_results(html.encode())[0] == "ok"


def test_order_entities_and_top_ten_survive_nested_visible_names():
    html = "".join(
        result_html(f"<span>Product {i}</span> &quot;Edition&quot;")
        for i in range(13)
    )
    status, rows = parse_results(html.encode())
    assert status == "ok"
    assert [row["name"] for row in rows] == [f'Product {i} "Edition"' for i in range(10)]


def test_privacy_prose_and_script_text_do_not_signal_a_challenge():
    html = (
        result_html()
        + '<div>На сайте используется SmartCaptcha для защиты форм.</div>'
        + '<script>const prompt = "Подтвердите, что вы не робот";</script>'
    )
    assert parse_results(html.encode())[0] == "ok"


def test_invalid_or_truncated_results_stay_unavailable():
    for html in (
        result_html().removesuffix('</a></div></div>'),
        result_html().removesuffix('</div>'),
        result_html().replace('/vendor/item/', 'javascript:alert(1)'),
        result_html().replace('/vendor/item/', 'https://example.org/item/'),
        '<main>Ничего не найдено</main>',
    ):
        assert parse_results(html.encode()) == ("unavailable_parse", [])

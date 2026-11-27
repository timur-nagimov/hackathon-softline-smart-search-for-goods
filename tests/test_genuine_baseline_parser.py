"""Genuine saved-source regressions and explicitly synthetic visibility controls."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.capture_baseline import Capture, SiteLimiter, parse_results  # noqa: E402


def test_attributed_genuine_anchor_and_global_privacy_fragments():
    fixture = Path(__file__).parent / "fixtures/site_parser_20261126/server-fragments.json"
    source = json.loads(fixture.read_text())
    assert source["raw_sha256"] == (
        "55bcefd9687d846b642508f98d9d8001e49a92540f5b5eb4fd4f7d7e26f4e8f5"
    )
    assert source["raw_bytes"] == 807390
    parts = {part["label"]: part["html"] for part in source["fragments"]}
    # Only wrapper/closing tags are synthetic. Fragments retain exact source text.
    html = (
        parts["query_results_container"] + parts["first_product_anchor"] + "</div>"
        + '<div><p><a href="/privacy/"' + parts["widget_context_2"]
    )
    assert parse_results(html.encode()) == (
        "ok",
        [{
            "name": "Альт СП 10",
            "url": "https://store.softline.ru/basealt/alt-sp-10/"
            "?search_request=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80&position=1",
            "product_key": None,
        }],
    )


def test_genuine_first_ten_order_and_urls():
    folder = Path(__file__).parent / "fixtures/site_parser_20261126"
    source = json.loads((folder / "server-fragments.json").read_text())
    container = source["fragments"][0]["html"]
    # Exact eleven anchors supplied in T1036 message #3343; closing wrapper synthetic.
    anchors = (folder / "server-first-eleven-anchors.html").read_text()
    status, rows = parse_results((container + anchors + "</div>").encode())
    assert status == "ok"
    expected = [
        ("Альт СП 10", "/basealt/alt-sp-10/"),
        ("РЕД Виртуализация", "/redsoft/red-virtualizatsiya/"),
        ("«Альт Домен»", "/basealt/alt-domen/"),
        ("Wondershare PDFelement", "/wondershare/wondershare-pdfelement/"),
        ("С-Терра Клиент", "/s-terra/s-terra-klient/"),
        ("Кибер Бэкап Расширенная редакция", "/cyberprotect/kiber-bekap-rasshirennaya/"),
        ("CryptExpert", "/cryptex/cryptexpert/"),
        ("Альт Сервер 11", "/basealt/alt-server-11/"),
        ("Websio SharePoint Document Preview", "/websio/websio-sharepoint-document-preview/"),
        ("ГосJava", "/lab50/gosjava/"),
    ]
    assert rows == [
        {
            "name": name,
            "url": f"https://store.softline.ru{path}"
            f"?search_request=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80&position={i}",
            "product_key": None,
        }
        for i, (name, path) in enumerate(expected, 1)
    ]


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


# Synthetic contexts exercise challenge visibility independently of product eligibility.
CHROME_CONTEXTS = (
    '<aside>{}</aside>',
    '<div role="banner">{}</div>',
    '<header>{}</header>',
    '<nav>{}</nav>',
    '<footer>{}</footer>',
    '<div role="navigation">{}</div>',
    '<div role="complementary">{}</div>',
    '<section class="account-widget">{}</section>',
)
INVISIBLE_METADATA = (
    '<input type="hidden" id="smartcaptcha-token" name="smart-token" value="">',
    '<input type="HIDDEN" class="g-recaptcha-response" value="synthetic">',
    '<link rel="preload" id="smartcaptcha-resource" '
    'href="https://smartcaptcha.yandexcloud.net/captcha.js" as="script">',
    '<meta id="hcaptcha-config" name="captcha" content="synthetic">',
    '<head><title>SmartCaptcha</title></head>',
)


@pytest.mark.parametrize("wrapper", CHROME_CONTEXTS)
@pytest.mark.parametrize("with_results", [False, True])
def test_visible_challenge_in_chrome_is_detected(wrapper, with_results):
    challenge = wrapper.format('<h1>Подтвердите, что вы <span>не робот</span></h1>')
    html = (result_html() if with_results else "") + challenge
    assert parse_results(html.encode()) == ("unavailable_captcha", [])


@pytest.mark.parametrize("wrapper", CHROME_CONTEXTS)
def test_standalone_captcha_marker_in_visible_chrome_is_detected(wrapper):
    assert parse_results((result_html() + wrapper.format("SmartCaptcha")).encode()) == (
        "unavailable_captcha", []
    )


@pytest.mark.parametrize("metadata", INVISIBLE_METADATA)
def test_nonvisible_token_and_resource_metadata_do_not_override_results(metadata):
    expected = parse_results(result_html().encode())
    assert parse_results((result_html() + metadata).encode()) == expected
    assert parse_results(metadata.encode()) == ("unavailable_parse", [])


def synthetic_capture(root, html):
    """Use the real capture/cache/stop path with an entirely offline transport."""
    calls = []

    def transport(url):
        calls.append(url)
        body = b"User-agent: *\nAllow: /\n" if url.endswith("robots.txt") else html.encode()
        return 200, body, {}

    limiter = SiteLimiter(root, clock=lambda: 100.0, sleep=lambda duration: None)
    return Capture(root, transport, lambda: "2026-11-27T12:00:00+00:00", limiter), calls


@pytest.mark.parametrize("wrapper", CHROME_CONTEXTS)
def test_visible_chrome_challenge_persists_capture_stop(tmp_path, wrapper):
    html = result_html() + wrapper.format('<h1>Подтвердите, что вы не робот</h1>')
    client, calls = synthetic_capture(tmp_path, html)
    first = client.get("probe-one")
    assert first["status"] == "unavailable_captcha" and first["results"] == []
    stop = tmp_path / "2026-11-27/site-stopped.json"
    assert json.loads(stop.read_text())["status"] == "unavailable_captcha"
    # A new Capture instance must observe the durable stop before transporting.
    second = Capture(
        tmp_path, lambda url: pytest.fail("Challenge must stop further requests"), client.now
    ).get("probe-two")
    assert second["status"] == "unavailable_stopped"
    assert second["stopped_by"]["source_url"] == first["source_url"]
    assert len([url for url in calls if "/search/" in url]) == 1


@pytest.mark.parametrize("metadata", INVISIBLE_METADATA)
def test_invisible_metadata_does_not_stop_capture_batch(tmp_path, metadata):
    client, calls = synthetic_capture(tmp_path, result_html() + metadata)
    first, second = client.get("probe-one"), client.get("probe-two")
    assert first["status"] == second["status"] == "ok"
    assert first["results"] == second["results"] == parse_results(result_html().encode())[1]
    assert len([url for url in calls if "/search/" in url]) == 2
    assert not (tmp_path / "2026-11-27/site-stopped.json").exists()

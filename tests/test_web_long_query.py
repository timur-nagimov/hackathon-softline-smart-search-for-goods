"""Execute the checkout's app.js in a small DOM with real offline API responses."""

import json
import shutil
import subprocess
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.models import Product


class Elements(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.elements = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.elements[attrs["id"]] = attrs


DOM_TEST = r"""
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));
class Element {
  constructor(attrs = {}) {
    this.attrs = {...attrs}; this.children = []; this.events = {};
    this.value = ''; this.textContent = ''; this.className = ''; this.dataset = {};
    this.hidden = Object.hasOwn(attrs, 'hidden');
    this.selectionStart = 0; this.selectionEnd = 0;
  }
  setAttribute(k, v) { this.attrs[k] = v; }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(k, fn) { (this.events[k] ||= []).push(fn); }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; this.textContent = ''; }
  get childElementCount() { return this.children.length; }
  querySelectorAll(selector) {
    assert.equal(selector, '.card');
    return this.children.flatMap(n => [ ...(n.className === 'card' ? [n] : []),
      ...n.querySelectorAll(selector)]);
  }
  setSelectionRange(start, end) { this.selectionStart = start; this.selectionEnd = end; }
  async fire(kind, properties = {}) {
    const event = {defaultPrevented: false,
      preventDefault() { this.defaultPrevented = true; }, ...properties};
    for (const fn of this.events[kind] || []) await fn(event);
    await new Promise(resolve => setImmediate(resolve));
    return event;
  }
}
const nodes = Object.fromEntries(Object.entries(data.elements).map(([id, attrs]) =>
  [id, new Element(attrs)]));
const input = nodes.query, status = nodes.status, notice = nodes['query-notice'];
global.document = {
  activeElement: input,
  getElementById: id => { assert.ok(nodes[id], id); return nodes[id]; },
  createElement: () => new Element(), createTextNode: text => new Element({text}),
  querySelector: () => ({value: 'smart'}), querySelectorAll: () => []
};
let timer = null;
global.setTimeout = fn => { timer = fn; return 1; };
global.clearTimeout = () => { timer = null; };
const calls = [];
global.fetch = async url => {
  const parsed = new URL(url, 'http://offline.test');
  const q = parsed.searchParams.get('q');
  calls.push([parsed.pathname, q]);
  const response = data.responses[parsed.pathname + ':' + q];
  assert.ok(response, 'Unexpected API request: ' + url);
  return {ok: response.status === 200, status: response.status,
    json: async () => response.body};
};
vm.runInThisContext(data.script);
const submit = () => nodes['search-form'].fire('submit');
const edit = async value => {
  input.value = value; input.setSelectionRange(value.length, value.length);
  await input.fire('input');
};
const announce = node => {
  assert.equal(node.attrs.role, 'status');
  assert.equal(node.attrs['aria-live'], 'polite');
  assert.equal(node.hidden, false);
};
(async () => {
  assert.equal(input.attrs.maxlength, '1000');
  assert.equal(input.attrs['aria-describedby'], 'query-notice');
  announce(notice); announce(status);
  if (data.scenario === 'paste') {
    input.value = data.before;
    input.setSelectionRange(...data.selection);
    const event = await input.fire('paste', {
      clipboardData: {getData: type => {
        assert.equal(type, 'text/plain'); return data.paste;
      }}
    });
    assert.equal(event.defaultPrevented, true);
    assert.equal(input.value, data.expected);
    assert.equal(notice.textContent, 'Запрос сокращён до 1000 символов');
    assert.equal(input.selectionStart, input.selectionEnd);
    assert.ok(input.selectionEnd <= input.value.length);
    await submit();
    assert.ok(nodes.results.querySelectorAll('.card').length >= 4, status.textContent);
    assert.equal(notice.textContent, 'Запрос сокращён до 1000 символов');
    assert.ok(!status.textContent.includes('422'));
    assert.deepEqual(calls, [['/search', data.expected]]);
  } else if (data.scenario === 'programmatic') {
    input.value = 'я'.repeat(1500);
    await submit();
    assert.equal(input.value, 'я'.repeat(1000));
    assert.ok(nodes.results.querySelectorAll('.card').length >= 4, status.textContent);
  } else {
    await edit(data.invalid);
    if (data.endpoint === '/suggest') { await timer(); } else { await submit(); }
    assert.match(status.textContent, /Не удалось обработать запрос/);
    assert.match(status.textContent, /1000 символов/);
    assert.match(status.textContent, /управляющие символы/);
    assert.ok(!status.textContent.includes('422'));
    assert.equal(status.className, 'error');
    await edit('сервер');
    await submit();
    assert.equal(status.className, '');
    assert.ok(!status.textContent.includes('Не удалось'));
    assert.ok(nodes.results.querySelectorAll('.card').length >= 4, status.textContent);
    assert.equal(notice.textContent, '');
    assert.deepEqual(calls, [[data.endpoint, data.invalid], ['/search', 'сервер']]);
  }
  assert.equal(document.activeElement, input);
  assert.equal(input.attrs['aria-expanded'], 'false');
  assert.equal(input.attrs['aria-activedescendant'], undefined);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""


@pytest.fixture(scope="module")
def api():
    # Synthetic catalogue, with real validation/ranking/serialization entry points.
    products = [Product(product_key=f"group:{i}", name=f"Сервер {i}") for i in range(4)]
    with TestClient(create_app(products=products)) as client:
        yield client


def run_dom(api, queries, **scenario):
    node = shutil.which("node")
    assert node is not None, (
        "Node.js is required to execute app.js DOM acceptance tests; install Node.js "
        "and put node on PATH before running scripts/check.sh."
    )
    responses = {}
    for endpoint, query in queries:
        response = api.get(endpoint, params={"q": query})
        responses[endpoint + ":" + query] = {
            "status": response.status_code, "body": response.json(),
        }
    result = subprocess.run(
        [node, "-e", DOM_TEST],
        input=json.dumps({
            "elements": Elements(project_path("web/index.html").read_text()).elements,
            "script": project_path("web/app.js").read_text(),
            "responses": responses, **scenario,
        }),
        text=True, capture_output=True, timeout=30, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(("before", "selection", "paste", "expected"), [
    ("", [0, 0], "я" * 1500, "я" * 1000),
    ("старый запрос", [0, 13], "я" * 1500, "я" * 1000),
    ("сервер", [3, 3], "я" * 1500, "сер" + "я" * 997),
    ("", [0, 0], "😀" * 1500, "😀" * 1000),
])
def test_a1_long_paste_is_announced_and_search_returns_results(
    api, before, selection, paste, expected,
):
    run_dom(api, [("/search", expected)], scenario="paste", before=before,
            selection=selection, paste=paste, expected=expected)


def test_a1_programmatic_input_is_bounded_before_submission(api):
    run_dom(api, [("/search", "я" * 1000)], scenario="programmatic")


@pytest.mark.parametrize("endpoint", ["/search", "/suggest"])
def test_a2_validation_error_is_announced_and_valid_search_clears_it(api, endpoint):
    invalid = "сервер\x01"
    assert api.get(endpoint, params={"q": invalid}).status_code == 422
    run_dom(api, [(endpoint, invalid), ("/search", "сервер")],
            scenario="validation", endpoint=endpoint, invalid=invalid)

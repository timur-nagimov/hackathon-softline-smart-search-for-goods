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
  focus() { global.document.activeElement = this; }
  blur() {
    if (global.document.activeElement === this) global.document.activeElement = null;
    this.fire('blur');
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
  assert.equal(input.attrs.maxlength, undefined);
  assert.equal(input.attrs['aria-describedby'], 'query-notice');
  announce(notice); announce(status);
  if (data.scenario === 'paste') {
    input.value = data.before;
    input.setSelectionRange(...data.selection);
    const card = new Element(); card.className = 'card';
    nodes.results.append(card); status.textContent = 'прежний статус'; notice.textContent = '';
    const event = await input.fire('paste', {
      clipboardData: {getData: type => {
        assert.equal(type, 'text/plain'); return data.paste;
      }}
    });
    assert.equal(event.defaultPrevented, data.intercepted);
    if (!event.defaultPrevented) { input.value = data.expected; await input.fire('input'); }
    assert.equal(input.value, data.expected);
    assert.equal(Array.from(input.value).length, data.length);
    assert.equal(notice.textContent, data.notice ? 'Запрос сокращён до 1000 символов' : '');
    assert.equal(input.selectionStart, input.selectionEnd);
    assert.ok(input.selectionEnd <= input.value.length);
    if (data.unchanged) {
      assert.equal(status.textContent, 'прежний статус');
      assert.equal(nodes.results.children.length, 1);
      assert.equal(timer, null);
    } else {
      assert.notEqual(status.textContent, 'прежний статус');
      assert.equal(nodes.results.children.length, 0);
      if (data.caret !== undefined) assert.equal(input.selectionStart, data.caret);
      await submit();
      assert.ok(nodes.results.querySelectorAll('.card').length >= 4, status.textContent);
      assert.equal(notice.textContent, data.notice ? 'Запрос сокращён до 1000 символов' : '');
      assert.ok(!status.textContent.includes('422'));
      assert.deepEqual(calls, [['/search', data.expected.trim()]]);
    }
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


def run_dom(api, queries, extra_script="", **scenario):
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
            "script": project_path("web/app.js").read_text() + "\n" + extra_script,
            "responses": responses, **scenario,
        }),
        text=True, capture_output=True, timeout=30, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(("before", "selection", "paste", "expected", "notice"), [
    ("", [0, 0], "я" * 1500, "я" * 1000, True),
    ("старый запрос", [0, 13], "я" * 1500, "я" * 1000, True),
    ("сервер", [3, 3], "я" * 1500, "сер" + "я" * 994 + "вер", True),
    ("начало |конец", [8, 8], "ж" * 1200, "начало |" + "ж" * 987 + "конец", True),
    ("", [0, 0], "😀" * 800 + "😀" * 700, "😀" * 1000, True),
    ("", [0, 0], "😀" * 800, "😀" * 800, False),
    ("", [0, 0], "Windows\nServer" + "x" * 1000, "Windows Server" + "x" * 986, True),
    ("", [0, 0], "Windows\r\nServer", "Windows Server", False),
    ("а" * 999, [999, 999], "x ", "а" * 999 + "x", False),
    ("а" * 998, [998, 998], "x  \n ", "а" * 998 + "x ", False),
])
def test_a1_long_paste_keeps_user_text_and_notifies_only_on_real_cuts(
    api, before, selection, paste, expected, notice,
):
    run_dom(api, [("/search", expected.strip())], scenario="paste", before=before,
            selection=selection, paste=paste, expected=expected, notice=notice,
            length=len(expected), intercepted=("\n" in paste or "\r" in paste
                         or selection[0] + len(paste) + len(before) - selection[1] > 1000))


def test_a1_paste_that_changes_nothing_is_silent(api):
    query = "а" * 1000
    run_dom(api, [], scenario="paste", before=query, selection=[1000, 1000], paste="x",
            expected=query, notice=False, length=1000, unchanged=True,
            intercepted=True)


def test_a2_focus_assertion_fails_when_code_blurs_the_input(api):
    query = "я" * 1000
    scenario = {"scenario": "paste", "before": "", "selection": [0, 0], "paste": query,
                "expected": query, "notice": False, "length": 1000, "intercepted": False}
    run_dom(api, [("/search", query)], **scenario)
    with pytest.raises(AssertionError):
        run_dom(api, [("/search", query)], **scenario,
                extra_script="input.addEventListener('paste', () => input.blur());")


def test_a1_programmatic_input_is_bounded_before_submission(api):
    run_dom(api, [("/search", "я" * 1000)], scenario="programmatic")


@pytest.mark.parametrize("endpoint", ["/search", "/suggest"])
def test_a2_validation_error_is_announced_and_valid_search_clears_it(api, endpoint):
    invalid = "сервер\x01"
    assert api.get(endpoint, params={"q": invalid}).status_code == 422
    run_dom(api, [(endpoint, invalid), ("/search", "сервер")],
            scenario="validation", endpoint=endpoint, invalid=invalid)

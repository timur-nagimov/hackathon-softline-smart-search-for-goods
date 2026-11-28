"""Exercise the shipped clarification form against the real, offline HTTP route."""

import json
import subprocess

import pytest
from fastapi.testclient import TestClient
from lxml import html

from search import project_path
from search.api import create_app
from search.feed import parse_feed

OFFICE = "нужна защита для офиса"
COMPUTERS = "нужна защита для компьютеров"
WINDOWS = "нужна защита для Windows"

# Node supplies the DOM APIs used by agent.js. Each clarification fetch is forwarded
# over stdin/stdout to TestClient, so the UI renders the result of its own request.
DOM = r"""
const assert = require('assert/strict');
const fs = require('fs');
const vm = require('vm');
const readline = require('readline');
const [script, scenario] = process.argv.slice(1);
const {query, values, action} = JSON.parse(scenario);

class Element {
  constructor(tag = 'div') {
    this.tag = tag;
    this.children = [];
    this.handlers = {};
    this.dataset = {};
    this.value = '';
    this.textContent = '';
  }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  get childElementCount() { return this.children.length; }
  setAttribute(name, value) { this[name] = String(value); }
  addEventListener(name, handler) { this.handlers[name] = handler; }
  querySelectorAll(tag) {
    return this.children.flatMap(child => [
      ...(child.tag === tag ? [child] : []), ...child.querySelectorAll(tag)
    ]);
  }
  checkValidity() {
    if (this.required && !this.value) return false;
    if (this.type !== 'number') return true;
    if (this.badInput) return false;
    if (!this.value) return true;
    const n = Number(this.value);
    return Number.isFinite(n) && n >= Number(this.min) &&
      (this.step !== '1' || Number.isInteger(n));
  }
}
const elements = new Map();
const get = id => {
  if (!elements.has(id)) elements.set(id, new Element());
  return elements.get(id);
};
const form = get('answers-form');
form.append(get('questions'), get('skip'));
const mode = new Element('input');
mode.value = 'task';
global.document = {
  getElementById: get, createElement: tag => new Element(tag),
  querySelector: () => mode, querySelectorAll: () => [mode]
};
global.FormData = class extends Map {
  constructor(form) {
    super(form.querySelectorAll('input').filter(i => i.name && !i.disabled)
      .map(i => [i.name, i.value]));
  }
};

const lines = readline.createInterface({input: process.stdin});
const replies = lines[Symbol.asyncIterator]();
let pending;
global.fetch = (url, options = {}) => {
  if (url === '/agent/profiles' || url === '/agent/stats') {
    return Promise.resolve({ok: true, json: async () => ({})});
  }
  console.log(JSON.stringify({url, method: options.method, body: JSON.parse(options.body)}));
  pending = replies.next().then(({value}) => ({ok: true, json: async () => JSON.parse(value)}));
  return pending;
};
async function act(callback) {
  pending = undefined;
  callback();
  await pending;
  await new Promise(resolve => setImmediate(resolve));
  assert.notEqual(get('status').dataset.error, 'true', get('status').textContent);
}
async function exercise() {
  vm.runInThisContext(fs.readFileSync(script, 'utf8'));
  mode.handlers.change();
  get('task').value = query;
  const event = {preventDefault() {}};
  await act(() => get('agent-form').handlers.submit(event));

  const inputs = form.querySelectorAll('input');
  assert.equal(get('questions-panel').hidden, false);
  for (const [name, value] of Object.entries(values)) {
    const field = inputs.find(input => input.name === name);
    assert.ok(field, 'Missing question: ' + name);
    const group = get('questions').children.find(group =>
      group.querySelectorAll('input').includes(field));
    const option = group.querySelectorAll('button').find(button => button.textContent === value);
    if (option) {
      option.handlers.click();
      continue;
    }
    if (value === null) {
      // Browsers expose unfinished number input (e.g. "1e") as "" plus badInput.
      field.value = '';
      field.badInput = true;
    } else {
      field.value = value;
    }
    field.handlers.input();
  }
  await act(() => {
    if (action === 'skip') get('skip').handlers.click();
    // Browsers dispatch submit only after checking the rendered controls.
    else if (inputs.every(input => input.checkValidity())) form.handlers.submit(event);
  });
  console.log(JSON.stringify({
    questions: inputs.map(input => input.name), hidden: get('questions-panel').hidden,
    cards: get('cards').childElementCount, constraints: JSON.parse(get('understood').textContent)
      .constraints
  }));
}
const watchdog = setTimeout(() => {
  console.error('Timed out waiting for clarification form: ' + scenario);
  process.exit(1);
}, 30000);
exercise().catch(error => {console.error(error); process.exitCode = 1;}).finally(() => {
  clearTimeout(watchdog);
  lines.close();
  process.stdin.destroy();
});
"""


@pytest.fixture(scope="module")
def client():
    with pytest.MonkeyPatch.context() as env:
        env.setenv("SEARCH_LLM_PROVIDER", "none")
        env.delenv("SEARCH_LLM_API_KEY", raising=False)
        products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
        with TestClient(create_app(products=products)) as client:
            page = html.fromstring(client.get("/agent").text)
            form = page.get_element_by_id("answers-form")
            assert "novalidate" not in form.attrib
            assert form.xpath('.//button[@type="submit" and not(@formnovalidate)]')
            assert form.xpath('.//button[@id="skip" and @type="button"]')
            yield client


def exercise(client, query, values, action="submit"):
    scenario = json.dumps({"query": query, "values": values, "action": action})
    requests, results = [], []
    state = None
    with subprocess.Popen(
        ["node", "-e", DOM, str(project_path("web/agent/agent.js")), scenario],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
    ) as node:
        try:
            for line in node.stdout:
                message = json.loads(line)
                if "url" not in message:
                    state = message
                    continue
                assert (message["method"], message["url"]) == ("POST", "/agent/clarify")
                requests.append(message["body"])
                response = client.post(message["url"], json=message["body"])
                assert response.status_code == 200, response.text
                results.append(response.json())
                node.stdin.write(json.dumps(results[-1]) + "\n")
                node.stdin.flush()
            assert node.wait(timeout=10) == 0
        finally:
            if node.poll() is None:
                node.kill()
    assert state is not None
    assert requests[0] == {"q": query, "profile": None}
    assert set(state["questions"]) == {q["id"] for q in results[0]["clarifying_questions"]}
    assert state["cards"] == len(results[-1]["cards"])
    assert state["constraints"] == results[-1]["trace"]["understood"]["constraints"]
    return requests[1:], results[-1], state


@pytest.mark.parametrize(
    ("query", "values", "action", "answers", "constraints"),
    [
        (OFFICE, {"os": "Astra Linux"}, "submit", {"os": "Astra Linux"},
         {"os": "Astra Linux", "users": None}),
        (OFFICE, {"users": "10"}, "submit", {"users": "10"}, {"users": 10, "os": None}),
        (COMPUTERS, {"devices": "31"}, "submit", {"devices": "31"},
         {"devices": 31, "os": None}),
        (WINDOWS, {"budget": "157000"}, "submit", {"budget": "157000"},
         {"budget_rub": 157000, "users": None, "os": "Windows"}),
        (OFFICE, {"os": "Astra Linux", "users": "10"}, "submit",
         {"os": "Astra Linux", "users": "10"}, {"os": "Astra Linux", "users": 10}),
        (OFFICE, {"os": "  ", "users": "19"}, "submit", {"users": "19"},
         {"os": None, "users": 19}),
        (OFFICE, {}, "submit", {}, {"os": None, "users": None}),
        (OFFICE, {}, "skip", {}, {"os": None, "users": None}),
    ],
    ids=["only-os", "only-users", "only-devices", "only-budget", "both", "spaces", "empty", "skip"],
)
def test_clarification_submission(client, query, values, action, answers, constraints):
    posts, result, state = exercise(client, query, values, action)
    assert len(state["questions"]) == 2
    assert posts == [{"q": query, "profile": None, "answers": answers}]
    assert result["clarifying_questions"] == []
    assert state["hidden"] and state["cards"] > 0
    for key, expected in constraints.items():
        assert state["constraints"][key] == expected


@pytest.mark.parametrize(
    "invalid", [None, "0", "-2", "2.5"], ids=["bad-input", "zero", "negative", "fraction"],
)
def test_invalid_number_blocks_even_with_valid_os(client, invalid):
    posts, _, state = exercise(client, OFFICE, {"os": "Astra Linux", "users": invalid})
    assert posts == []
    assert not state["hidden"]

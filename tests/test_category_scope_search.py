"""Category selection over HTTP and the rendered autocomplete controls."""

import json
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient
from test_suggest import synthetic
from test_web_long_query import DOM_TEST, Elements

from search import project_path
from search.api import create_app
from search.build import build_index

HOME_ID = "3775"
HOME_NAME = "Антивирусы для дома"
HOME_KEYS = {
    "group:4059", "group:193420", "group:196438",
    "group:341252", "group:341263", "group:341274",
}


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    root = tmp_path_factory.mktemp("category-scope")
    index = root / "index"
    build_index(project_path("tests/fixtures/feed_sample.xml"), index)
    with TestClient(create_app(index_dir=index, baseline_dir=root / "baseline")) as client:
        yield client


def test_home_antivirus_selection_filters_only_the_scoped_request(client):
    plain = client.get("/search", params={"q": HOME_NAME})
    assert plain.status_code == 200
    ordinary = plain.json()
    assert "category" not in ordinary
    assert any("650" in c["category_ids"] for c in ordinary["results"])

    response = client.get("/search", params={"q": HOME_NAME, "category": HOME_ID})
    assert response.status_code == 200
    scoped = response.json()
    assert scoped["query"] == HOME_NAME and scoped["category"] == HOME_ID
    cards = scoped["results"]
    assert cards and {card["product_key"] for card in cards} <= HOME_KEYS
    for card in cards:
        assert HOME_ID in card["category_ids"] and "650" not in card["category_ids"]
        assert card["selected_sku"] in {variant["sku"] for variant in card["variants"]}
    assert client.get("/search", params={"q": HOME_NAME}).content == plain.content


@pytest.mark.parametrize(
    ("name", "product_key", "leaf"),
    [
        ("Dr.Web Katana", "group:196438", HOME_ID),
        ("Kaspersky Small Office Security", "group:3761", "650"),
    ],
)
def test_antivirus_parent_contains_products_from_both_child_categories(
    client, name, product_key, leaf,
):
    response = client.get("/search", params={"q": name, "category": "652"})
    assert response.status_code == 200
    result = response.json()
    assert result["category"] == "652"
    assert any(c["product_key"] == product_key and leaf in c["category_ids"]
               for c in result["results"])


def test_unknown_category_is_a_validation_error(client):
    response = client.get("/search", params={"q": HOME_NAME, "category": "999999999"})
    assert response.status_code == 422


def test_virtual_server_category_and_distinct_same_named_branches(tmp_path):
    path = ["Оборудование", "Платформы"]
    rack = synthetic("rack", "Rack-сервер Synthetic", product_type="электроника",
                     category_ids=["201"], category_path=path)
    platform = synthetic("platform", "Серверная платформа Synthetic", product_type="электроника",
                         category_ids=["202"], category_path=path)
    parents = {"101": None, "102": None, "201": "101", "202": "102"}
    with TestClient(create_app(products=[rack, platform], category_parents=parents,
                               baseline_dir=tmp_path)) as http:
        suggestions = http.get("/suggest", params={"q": "серв"}).json()["categories"]
        virtual = next(s for s in suggestions if s["category_id"] == "category:servers")
        for category, query, expected in (
            (virtual["category_id"], virtual["name"], rack),
            ("101", rack.name, rack),
            ("102", platform.name, platform),
        ):
            response = http.get("/search", params={"q": query, "category": category})
            assert response.status_code == 200
            scoped = response.json()
            assert scoped["category"] == category
            assert [c["product_key"] for c in scoped["results"]] == [expected.product_key]


def _laptop_feed(path, name="Ноутбук Synthetic Review"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '<yml_catalog><shop><categories><category id="101">Электроника</category>'
        '<category id="201" parentId="101">Ноутбуки</category></categories><offers>'
        f'<offer id="SYN-LAPTOP-1" group_id="201" available="true"><name>{name}</name>'
        "<url>https://example.org/synthetic/laptop</url><categoryId>201</categoryId>"
        "<price>90000</price><vendor>Synthetic</vendor></offer></offers></shop></yml_catalog>",
        encoding="utf-8",
    )


def test_parent_scope_uses_verified_source_outside_the_index_directory(tmp_path):
    feed = tmp_path / "source" / "catalog.xml"
    _laptop_feed(feed)
    build_index(feed, tmp_path / "index")
    with TestClient(create_app(index_dir=tmp_path / "index", baseline_dir=tmp_path / "b")) as http:
        for category in ("201", "101"):
            response = http.get("/search", params={"q": "Ноутбук", "category": category})
            assert response.status_code == 200
            scoped = response.json()
            assert scoped["category"] == category
            assert [c["product_key"] for c in scoped["results"]] == ["group:201"]
        assert http.get("/search", params={"q": "Ноутбук", "category": "999"}).status_code == 422


def test_changed_source_does_not_supply_the_taxonomy(tmp_path):
    feed = tmp_path / "source" / "catalog.xml"
    _laptop_feed(feed)
    build_index(feed, tmp_path / "index")
    _laptop_feed(feed, name="Ноутбук Replaced Synthetic")
    with TestClient(create_app(index_dir=tmp_path / "index", baseline_dir=tmp_path / "b")) as http:
        assert http.app.state.category_parents == {}
        for category in ("101", "201"):
            assert http.get("/search", params={"q": "Ноутбук", "category": category}
                            ).status_code == 422


CATEGORY_DOM = DOM_TEST.split("const calls = [];")[0] + r"""
// The shared DOM implements the input, form and timer. Add support for the dynamically
// inserted chip and keyboard scrolling used by the real suggestion list.
Element.prototype.after = function (node) { nodes[node.id || node.attrs.id] = node; };
Element.prototype.scrollIntoView = function () {};
document.getElementById = id => nodes[id] || null;
document.createElement = tag => Object.assign(new Element(), {tagName: tag.toUpperCase()});
const label = data.category.name, scope = data.category.category_id;
const searches = [];
let sameLabelControls = false;
global.fetch = async url => {
  const {pathname, searchParams: p} = new URL(url, 'https://example.test');
  if (pathname === '/suggest') {
    assert.equal(p.get('q'), 'анти');
    if (!sameLabelControls) return {ok: true, json: async () => data.suggestions};
    // For the two control selections, use the category label in the other groups.
    return {ok: true, json: async () => ({
      queries: [{query: label}], categories: [data.category], products: [{name: label}],
    })};
  }
  assert.equal(pathname, '/search');
  searches.push(Object.fromEntries(p));
  return {ok: true, json: async () => p.has('category') ? data.scoped : data.plain};
};
vm.runInThisContext(data.script);
const edit = async text => { input.value = text; await input.fire('input'); };
const submit = () => nodes['search-form'].fire('submit');
const chip = () => document.getElementById('category-scope');
const visible = () => Boolean(chip() && !chip().hidden);
function checkResults(scoped) {
  const request = {q: label, mode: 'smart'};
  if (scoped) request.category = scope;
  assert.deepEqual(searches.at(-1), request);
  const cards = nodes.results.querySelectorAll('.card');
  assert.deepEqual(cards.map(c => c.dataset.productKey),
                   (scoped ? data.scoped : data.plain).results.map(c => c.product_key));
  assert.equal(visible(), scoped);
  if (scoped) {
    assert.equal(chip().tagName, 'BUTTON');
    assert.equal(chip().type, 'button');
    assert.ok(chip().textContent.includes(label));
    assert.equal(chip().attrs['aria-label'], `Снять фильтр категории «${label}»`);
  }
}
async function choose(groupName, keyboard = false) {
  await edit('анти');
  await timer();
  const groups = nodes.suggestions.children;
  const options = groups.flatMap(group => group.children.filter(n => n.attrs.role === 'option'));
  const group = groups.find(n => n.attrs['aria-label'] === groupName);
  const position = groupName === 'Категории'
    ? data.suggestions.categories.findIndex(row => row.category_id === scope) : 0;
  assert.ok(position >= 0);
  const option = group.children.filter(n => n.attrs.role === 'option')[position];
  const before = searches.length;
  if (keyboard) {
    for (let i = 0; i <= options.indexOf(option); i++) {
      await input.fire('keydown', {key:'ArrowDown'});
    }
    assert.equal(input.attrs['aria-activedescendant'], option.id);
    assert.equal((await input.fire('keydown', {key:'Enter'})).defaultPrevented, true);
  } else {
    await option.fire('click');
  }
  assert.equal(searches.length, before + 1);
  assert.equal(input.value, label);
}
(async () => {
  await edit(label); await submit(); checkResults(false);
  await choose('Категории'); checkResults(true);
  chip().focus();
  const before = searches.length;
  await chip().fire('click');
  assert.equal(searches.length, before + 1);
  assert.equal(document.activeElement, input);
  assert.equal(input.value, label);
  checkResults(false);

  await choose('Категории', true); checkResults(true);
  await edit(label + '!'); assert.equal(visible(), false);
  await edit(label); await submit(); checkResults(false);
  sameLabelControls = true;
  for (const other of ['Запросы', 'Продукты']) { await choose(other); checkResults(false); }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""


def test_category_suggestion_click_keyboard_clear_and_edit(client):
    node = shutil.which("node")
    assert node, "Node.js is required for the category search DOM regression"
    response = client.get("/suggest", params={"q": "анти"})
    assert response.status_code == 200
    suggestions = response.json()
    category = next(c for c in suggestions["categories"] if c["category_id"] == HOME_ID)
    assert category["name"] == HOME_NAME

    def compact_results(params):
        response = client.get("/search", params={"q": HOME_NAME, **params})
        assert response.status_code == 200
        body = response.json()
        return {
            "query": body["query"], "category": body.get("category"),
            "results": [{k: card[k] for k in ("product_key", "name")} for card in body["results"]],
            "recommendations": [],
        }

    plain = compact_results({})
    scoped = compact_results({"category": HOME_ID})
    assert plain["results"] != scoped["results"] and scoped["results"]
    html = project_path("web/index.html").read_text(encoding="utf-8")
    subprocess.run(
        [node, "-e", CATEGORY_DOM],
        input=json.dumps({
            "script": project_path("web/app.js").read_text(encoding="utf-8"),
            "elements": Elements(html).elements,
            "category": category, "scoped": scoped, "plain": plain,
            "suggestions": suggestions,
        }),
        text=True, check=True, timeout=20,
    )

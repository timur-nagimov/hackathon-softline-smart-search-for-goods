"""Agent page: Russian plurals for counted nouns and an honest empty result."""

import subprocess

from search import project_path

NODE_SCRIPT = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert/strict');
const script = process.argv[1];
class Element {
  constructor(tag='div') { this.tagName=tag; this.children=[]; this.events={};
    this.dataset={}; this.attributes={}; this.value=''; this.hidden=false; this._text=''; }
  set textContent(value) { this._text=String(value); this.children=[]; }
  get textContent() { return this._text + this.children.map(c=>c.textContent).join(''); }
  get childElementCount() { return this.children.length; }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this._text=''; this.children=nodes; }
  setAttribute(k,v) { this.attributes[k]=String(v); }
  addEventListener(k, fn) { this.events[k]=fn; }
  querySelectorAll() { return []; }
}
const ids = {}, get = id => ids[id] ||= new Element();
const mode = new Element('input'); mode.value='search';
let count = 0;
const trace = {fast_path:true, rounds:0, llm_calls:0, prompt_tokens:0, completion_tokens:0,
  cost_rub:0, cache_hits:0, latency_ms:1, understood:{}, tool_calls:[], rejected:[], notes:[]};
const result = () => ({cards:Array.from({length:count},(_,i)=>({role:'exact',
  title:'p'+i, url:'https://x.test/'+i})), bundle:[], clarifying_questions:[], trace});
global.document = {getElementById:get, createElement:tag=>new Element(tag),
  querySelector:()=>mode, querySelectorAll:()=>[]};
global.fetch = async url => ({ok:true, json:async()=>
  url.includes('/stats') ? {} : url.includes('/profiles') ? {} : result()});
global.FormData = class {};
vm.runInThisContext(fs.readFileSync(script,'utf8'));
const flush = () => new Promise(resolve=>setImmediate(resolve));
(async()=>{
  await flush();
  const expected = {1:'1 семейство',2:'2 семейства',4:'4 семейства',5:'5 семейств',
    11:'11 семейств',21:'21 семейство',22:'22 семейства'};
  for (const [n, text] of Object.entries(expected)) {
    count = Number(n);
    get('query').value='q'; get('agent-form').events.submit({preventDefault(){}}); await flush();
    assert(get('status').textContent.includes(text+'.'), get('status').textContent);
    assert(!get('result-note').textContent.includes('семейств:'));
  }
  count = 0;
  get('agent-form').events.submit({preventDefault(){}}); await flush();
  assert(get('status').textContent.includes('Ничего не нашли'), get('status').textContent);
  assert(!get('status').textContent.includes('готова'));
  assert(get('result-note').textContent.includes('Ничего не нашли'));
  assert.equal(get('cards').children.length, 0);
  console.log('ok');
})().catch(e=>{console.error(e);process.exitCode=1;});
"""


def test_agent_page_plurals_and_empty_result():
    completed = subprocess.run(
        ["node", "-e", NODE_SCRIPT, str(project_path("web/agent/agent.js"))],
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert completed.stdout.strip() == "ok"

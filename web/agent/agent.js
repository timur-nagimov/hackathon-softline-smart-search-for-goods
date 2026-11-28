"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const roles = {exact: "Точное", analog: "Аналог", upsell: "Допродажа"};
  const countFields = new Set(["users", "devices"]);
  const checkLabels = {match: "подтверждено", conflict: "конфликт", unknown: "нужно проверить"};
  const fields = {os: "ОС", users: "Пользователи", devices: "Устройства", budget_rub: "Бюджет", duration_months: "Срок, мес.", license_type: "Тип лицензии", edition: "Редакция", version: "Версия"};
  let current = null;
  let busy = false;
  let profiles = {};

  function node(tag, text, className) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = String(text);
    if (className) el.className = className;
    return el;
  }
  function number(value, cost = false) {
    if (value === null || value === undefined || !Number.isFinite(Number(value))) return "—";
    const n = Number(value) === 0 ? 0 : Number(value);
    if (n > 0 && n < (cost ? 0.01 : 0.1)) return n.toLocaleString("ru-RU", {notation: "scientific", maximumFractionDigits: 2});
    return n.toLocaleString("ru-RU", {minimumFractionDigits: cost && n !== 0 ? 2 : 0, maximumFractionDigits: cost ? 2 : 1});
  }
  function plural(n, one, few, many) {
    const abs = Math.abs(n), last = abs % 10, tens = abs % 100;
    if (tens >= 11 && tens <= 14) return many;
    if (last === 1) return one;
    return last >= 2 && last <= 4 ? few : many;
  }
  function countAnswer(raw) {
    const value = Number(raw);
    const parts = /^(\d*)(?:\.(\d*))?(?:e([+-]?\d+))?$/i.exec(raw);
    if (!parts || !Number.isSafeInteger(value) || value < 1) return null;
    // Number can round a fractional spelling to an integer. Check the original digits.
    const [, whole, fraction = "", exponent = "0"] = parts;
    const decimalPlaces = fraction.length - Number(exponent);
    if (decimalPlaces > 0 && /[1-9]/.test((whole + fraction).slice(-decimalPlaces))) return null;
    return String(value);
  }
  const families = n => `${n} ${plural(n, "семейство", "семейства", "семейств")}`;
  const emptyHint = "Ничего не нашли — уточните запрос, например «антивирус для 50 компьютеров» или «офисный пакет для Linux».";
  const rub = value => `${number(value, true)} ₽`;
  const ms = value => `${number(value)} мс`;
  function metrics(parent, pairs) {
    parent.replaceChildren(...pairs.map(([label, value]) => {
      const item = node("div", undefined, "metric");
      item.append(node("span", label), node("strong", value));
      return item;
    }));
  }
  function safeLink(text, value) {
    try {
      const url = new URL(value);
      if (!["http:", "https:"].includes(url.protocol)) throw new Error("protocol");
      const link = node("a", text);
      link.href = url.href;
      link.rel = "noopener noreferrer";
      return link;
    } catch (_) { return node("span", text); }
  }
  function card(data, kit = false) {
    const el = node("article", undefined, "card");
    el.append(node("span", roles[data.role] || data.role || "Комплект", `role ${data.role || ""}`));
    const title = node("h3");
    title.append(safeLink(data.title || data.name || data.product_key, data.url));
    el.append(title, node("p", data.price ? rub(Number(data.price)) : "Цена по запросу", "price"));
    el.append(node("p", `Выбранный SKU: ${data.selected_sku || "не выбран"}`, "sku"));
    for (const reason of data.reasons || []) el.append(node("p", reason));
    if (kit) {
      el.append(node("p", data.why_together || "Проверьте условия совместимости."));
      if (data.caveat) el.append(node("p", data.caveat, "hint"));
      if (data.applicability_limits) el.append(node("p", data.applicability_limits, "hint"));
      if (data.source) {
        const source = node("p", undefined, "hint");
        source.append(safeLink(`Источник связи · ${data.date || "дата не указана"}`, data.source));
        el.append(source);
      }
    }
    const checks = node("ul", undefined, "checks");
    for (const [key, value] of Object.entries(data.checks || {})) checks.append(node("li", `${fields[key] || key}: ${checkLabels[value] || value}`, value));
    if (!checks.childElementCount) checks.append(node("li", "Дополнительные условия не подтверждены."));
    el.append(checks);
    for (const badge of data.badges || []) el.append(node("span", typeof badge === "string" ? badge : badge.label || badge.text || badge.kind, "badge"));
    return el;
  }
  function renderResult(result) {
    $("result-panel").hidden = false;
    $("cards").replaceChildren(...result.cards.map(item => card(item)));
    $("result-note").textContent = !result.cards.length ? emptyHint : result.cards.length < 4 ? `Подходящих: ${families(result.cards.length)}. Объяснения и ограничения — в следе агента.` : "Четыре семейства с объяснением выбора. Условия выбранного варианта — в карточке.";
    $("bundle-panel").hidden = !result.bundle.length;
    $("bundle").replaceChildren(...result.bundle.map(item => card(item, true)));
    const t = result.trace;
    $("trace").hidden = false;
    metrics($("trace-metrics"), [["Быстрый путь", t.fast_path ? "Да" : "Нет"], ["Раунды", t.rounds], ["LLM: ответы", t.llm_calls], ["Токены вход / выход", `${number(t.prompt_tokens)} / ${number(t.completion_tokens)}`], ["Инкрементальная стоимость", rub(t.cost_rub)], ["Попадания в кэш", t.cache_hits], ["Задержка", ms(t.latency_ms)]]);
    $("understood").textContent = JSON.stringify(t.understood, null, 2);
    $("tools").replaceChildren(...t.tool_calls.map(call => node("li", `${call.tool} · ${ms(call.latency_ms)} · найдено ${call.result_count} · ${JSON.stringify(call.args)}`)));
    $("rejections").replaceChildren(...t.rejected.map(item => node("li", `${item.product_key}: ${item.reason} (${item.reason_code})`)));
    if (!t.rejected.length) $("rejections").append(node("li", "Отклонений не было."));
    $("notes").replaceChildren(...t.notes.map(note => node("li", note)));
  }
  function renderQuestions(questions) {
    const limited = questions.slice(0, 2);
    $("questions-panel").hidden = !limited.length;
    $("questions").replaceChildren(...limited.map(question => {
      const group = node("div", undefined, "question");
      const id = `answer-${question.id}`;
      const label = node("label", question.text);
      label.htmlFor = id;
      const input = node("input");
      input.id = id;
      input.name = question.id;
      const count = countFields.has(question.id);
      const numeric = count || question.id === "budget" || question.id === "budget_rub";
      input.type = numeric ? "number" : "text";
      if (numeric) { input.min = "1"; input.step = "1"; }
      else input.maxLength = 200;
      if (count) input.max = String(Number.MAX_SAFE_INTEGER);
      input.placeholder = numeric ? "Своё положительное число" : "Свой вариант";
      const options = node("div", undefined, "options");
      for (const option of question.options) {
        const text = question.id === "budget" || question.id === "budget_rub" ? `До ${number(option)} ₽` : option;
        const button = node("button", text);
        button.type = "button";
        button.setAttribute("aria-pressed", "false");
        button.addEventListener("click", () => {
          input.value = option;
          for (const other of options.children) other.setAttribute("aria-pressed", String(other === button));
        });
        options.append(button);
      }
      input.addEventListener("input", () => { for (const button of options.children) button.setAttribute("aria-pressed", String(button.textContent === input.value)); });
      group.append(label, options, input);
      return group;
    }));
  }
  async function json(url, options) {
    const response = await fetch(url, options);
    if (!response.ok) throw new Error(`Запрос не выполнен (${response.status}). Проверьте условия и повторите.`);
    return response.json();
  }
  async function refreshStats() {
    try {
      const s = await json("/agent/stats");
      $("stats-samples").textContent = `Запросов за всё время: ${s.requests}. Недавних наблюдений: ${s.retained_samples} из ${s.max_samples}; агентский путь: ${s.agent_retained_samples}.`;
      metrics($("stats-metrics"), [["Доля быстрого пути", s.fast_path_share === null ? "—" : `${number(s.fast_path_share * 100)} %`], ["Попадания в кэш", number(s.cache_hits)], ["Токены вход / выход", `${number(s.prompt_tokens)} / ${number(s.completion_tokens)}`], ["LLM: ответы", number(s.llm_calls)], ["Инкрементальная стоимость всего", rub(s.cost_rub_total)], ["Стоимость / запрос", rub(s.cost_rub_per_query)], ["p50 · недавние", ms(s.latency_p50_ms)], ["p95 · недавние", ms(s.latency_p95_ms)], ["p95 · агентский путь", ms(s.agent_latency_p95_ms)]]);
      $("stats-status").textContent = "Стоимость суммирует trace.cost_rub; кэш/replay не доказывает бесплатную работу live-модели. Тарифы задаются при запуске.";
    } catch (error) { $("stats-status").textContent = error.message; }
  }
  async function search(answers) {
    if (busy || !current) return;
    busy = true;
    $("submit").disabled = true;
    $("answers-form").querySelectorAll("button").forEach(button => { button.disabled = true; });
    $("agent-form").setAttribute("aria-busy", "true");
    $("status").textContent = "Подбираем и проверяем варианты…";
    $("status").dataset.error = "false";
    try {
      const result = current.mode === "task" ? await json("/agent/clarify", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({q: current.q, profile: current.profile, ...(answers !== undefined ? {answers} : {})})}) : await json(`/agent/search?${new URLSearchParams({q: current.q, ...(current.profile ? {profile: current.profile} : {})})}`);
      renderResult(result);
      renderQuestions(result.clarifying_questions);
      $("status").textContent = !result.cards.length ? emptyHint : result.clarifying_questions.length ? "Предварительная подборка готова. Уточните условия." : `Подборка готова: ${families(result.cards.length)}.`;
      await refreshStats();
    } catch (error) { $("status").textContent = error.message; $("status").dataset.error = "true"; }
    finally {
      busy = false;
      $("submit").disabled = false;
      $("answers-form").querySelectorAll("button").forEach(button => { button.disabled = false; });
      $("agent-form").setAttribute("aria-busy", "false");
    }
  }
  $("agent-form").addEventListener("submit", event => {
    event.preventDefault();
    if (busy) return;
    const mode = document.querySelector('input[name="mode"]:checked').value;
    const q = $(mode === "task" ? "task" : "query").value.trim();
    if (!q) { $("status").textContent = "Введите товар или опишите задачу."; return; }
    current = {q, mode, profile: $("profile").value || null};
    search();
  });
  document.querySelectorAll('input[name="mode"]').forEach(input => input.addEventListener("change", () => {
    $("task-mode").hidden = input.value !== "task";
    $("search-mode").hidden = input.value !== "search";
    $("questions-panel").hidden = true;
  }));
  $("answers-form").addEventListener("submit", event => {
    event.preventDefault();
    const answers = {};
    for (const [field, value] of new FormData($("answers-form"))) {
      const raw = value.trim();
      if (!raw) continue;
      const answer = countFields.has(field) ? countAnswer(raw) : raw;
      if (answer === null) {
        $("status").textContent = `Введите целое число ${field === "users" ? "пользователей" : "устройств"} от 1 до ${Number.MAX_SAFE_INTEGER}.`;
        return;
      }
      answers[field] = answer;
    }
    search(answers);
  });
  $("skip").addEventListener("click", () => search({}));
  $("profile").addEventListener("change", () => { $("profile-note").textContent = profiles[$("profile").value]?.description || "Профили — допущения для демонстрации, не история клиента."; });
  json("/agent/profiles").then(data => {
    profiles = data;
    for (const [id, profile] of Object.entries(data)) {
      const option = node("option", profile.label);
      option.value = id;
      $("profile").append(option);
    }
  }).catch(error => { $("profile-note").textContent = error.message; });
  refreshStats();
})();

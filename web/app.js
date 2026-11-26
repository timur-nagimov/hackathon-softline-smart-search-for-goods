/* Runtime data comes only from /search and /suggest. */
'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const input = $('query'), suggestions = $('suggestions'), status = $('status');
  let searchSerial = 0, suggestSerial = 0, searchController, suggestController, timer;
  let choices = [], active = -1;
  let composing = false, committedInput = null;
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const safeURL = value => {
    if (typeof value !== 'string') return null;
    try {
      const url = new URL(value);
      return ['https:', 'http:'].includes(url.protocol) ? url.href : null;
    } catch { return null; }
  };
  const price = (value, currency = 'RUR') => typeof value === 'number' && Number.isFinite(value) && value > 0
    ? `${new Intl.NumberFormat('ru-RU', {maximumFractionDigits: 2}).format(value)} ${['RUR', 'RUB'].includes(currency) ? '₽' : currency}`
    : 'Цена по запросу';
  function picture(value, name, small = false) {
    const missing = el('span', 'Нет фото', 'picture missing-picture');
    const url = safeURL(value);
    if (!url) return missing;
    const img = el('img', undefined, small ? '' : 'picture');
    img.src = url; img.alt = name || ''; img.loading = 'lazy'; img.referrerPolicy = 'no-referrer';
    img.addEventListener('error', () => img.replaceWith(missing), {once: true});
    return img;
  }
  function evidence(parent, record) {
    if (!record) return;
    const line = el('span', undefined, 'evidence');
    const source = record.source;
    if (source) {
      const url = safeURL(source);
      const label = url ? el('a', source) : el('span', source);
      if (url) { label.href = url; label.target = '_blank'; label.rel = 'noopener noreferrer'; }
      line.append(label);
    }
    if (record.date) line.append(document.createTextNode(`${source ? ' · ' : ''}${record.date}`));
    if (record.verified_by) line.append(document.createTextNode(` · ${record.verified_by}`));
    if (line.textContent) parent.append(line);
  }
  function badgeExplanation(badge) {
    const conditions = badge.conditions;
    if (typeof conditions === 'string' && conditions.trim()) return conditions;
    // Eligibility is verified by the API. Only interpret known evidence shapes;
    // never turn arbitrary commercial metadata into customer-facing claims.
    if (conditions && typeof conditions === 'object' && !Array.isArray(conditions)) {
      if (badge.evidence_status === 'feed'
          && typeof conditions.price === 'number' && Number.isFinite(conditions.price)
          && typeof conditions.oldprice === 'number' && Number.isFinite(conditions.oldprice)
          && conditions.oldprice > conditions.price && conditions.price > 0) {
        return 'Цена снижена относительно прежней цены в каталоге.';
      }
      if (badge.evidence_status === 'dated_comparison') {
        return 'Сравнение относится к выбранному варианту товара. Подробные условия — в источнике.';
      }
      if (badge.evidence_status === 'dated_snapshot') return 'Условия акции — в источнике.';
    }
    return 'Подробные условия не представлены. Уточните их в источнике.';
  }
  function closeSuggestions() {
    suggestions.hidden = true; choices = []; active = -1;
    input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant');
  }
  function cancelSuggestions() {
    clearTimeout(timer); ++suggestSerial; suggestController?.abort(); closeSuggestions();
  }
  function markChoice(index) {
    active = index;
    choices.forEach((choice, i) => choice.node.setAttribute('aria-selected', String(i === active)));
    if (choices[active]) {
      input.setAttribute('aria-activedescendant', choices[active].node.id);
      choices[active].node.scrollIntoView({block: 'nearest'});
    }
  }
  function choose(index) {
    if (!choices[index]) return;
    input.value = choices[index].query; runSearch();
  }
  async function suggest() {
    if (composing) return;
    const q = input.value.trim(), serial = ++suggestSerial;
    suggestController?.abort();
    if (!q) { closeSuggestions(); return; }
    suggestController = new AbortController();
    try {
      const response = await fetch(`/suggest?${new URLSearchParams({q})}`, {signal: suggestController.signal});
      if (!response.ok) throw new Error();
      const data = await response.json();
      if (composing || serial !== suggestSerial || q !== input.value.trim()) return;
      closeSuggestions(); suggestions.replaceChildren();
      for (const [key, title] of [['queries', 'Запросы'], ['categories', 'Категории'], ['products', 'Продукты']]) {
        const rows = Array.isArray(data[key]) ? data[key] : [];
        if (!rows.length) continue;
        const group = el('div'); group.setAttribute('role', 'group'); group.setAttribute('aria-label', title);
        const heading = el('div', title, 'suggest-group'); heading.setAttribute('role', 'presentation'); group.append(heading);
        rows.forEach(row => {
          const query = row.query || row.name;
          if (!query) return;
          const index = choices.length, node = el('div', undefined, 'suggest-option');
          node.id = `suggest-${serial}-${index}`; node.setAttribute('role', 'option'); node.setAttribute('aria-selected', 'false');
          if (key === 'products') node.append(picture(row.picture, '', true));
          const text = el('span', query);
          if (key === 'products') text.append(el('small', price(row.price)));
          if (row.explanation) text.append(el('small', row.explanation));
          node.append(text); node.addEventListener('mousedown', event => event.preventDefault());
          node.addEventListener('click', () => choose(index)); group.append(node); choices.push({node, query});
        });
        suggestions.append(group);
      }
      suggestions.hidden = choices.length === 0;
      input.setAttribute('aria-expanded', String(choices.length > 0));
    } catch (error) {
      if (error.name !== 'AbortError' && serial === suggestSerial) {
        closeSuggestions(); status.textContent = 'Подсказки недоступны. Введите запрос и нажмите «Найти».';
      }
    }
  }
  function card(product) {
    const node = el('article', undefined, 'card'); node.dataset.productKey = product.product_key;
    const top = el('div', undefined, 'product-top'), imageSlot = el('div');
    top.append(imageSlot, el('h3', product.name)); node.append(top);
    node.append(el('p', product.explanation || product.reason || '', 'reason'));
    if (product.reason && product.explanation && product.reason !== product.explanation) node.append(el('p', product.reason, 'reason'));
    if (product.caveats) node.append(el('p', Array.isArray(product.caveats) ? product.caveats.join('; ') : product.caveats, 'reason'));
    if (product.caveat) node.append(el('p', product.caveat, 'reason'));
    evidence(node, product);
    const badgeNodes = [], badgeSlot = el('div'), selectionBadges = el('div');
    node.append(badgeSlot, selectionBadges);
    function renderBadge(badge, target, currency) {
      const badgeNode = el('div', badge.label, 'badge');
      badgeNode.append(el('p', badgeExplanation(badge)));
      const c = badge.conditions;
      if (badge.evidence_status === 'feed' && c && Number.isFinite(c.price)
          && Number.isFinite(c.oldprice) && c.oldprice > c.price && c.price > 0) {
        badgeNode.append(el('span', `Прежняя цена: ${price(c.oldprice, currency)} · Экономия: ${price(c.oldprice - c.price, currency)}`, 'saving'));
      }
      evidence(badgeNode, badge); target.append(badgeNode); return badgeNode;
    }
    for (const badge of product.badges || []) {
      badgeNodes.push([renderBadge(badge, badgeSlot,
        (product.variants || []).find(v => v.sku === product.selected_sku)?.currency), badge]);
    }
    const variants = product.variants || [];
    const details = el('div', undefined, 'parameters'), amount = el('p', undefined, 'price');
    const linkSlot = el('div', undefined, 'product-link');
    const cardSearchSerial = searchSerial;
    let selectionSerial = 0, selectionController;
    async function refreshDiscount(variant, serial) {
      selectionController = new AbortController();
      try {
        const response = await fetch(`/variant-badges?${new URLSearchParams({product_key: product.product_key, sku: variant.sku})}`, {signal: selectionController.signal});
        if (!response.ok) return;
        const data = await response.json();
        if (serial !== selectionSerial || cardSearchSerial !== searchSerial || !node.isConnected
            || data.product_key !== product.product_key || data.sku !== variant.sku) return;
        for (const badge of data.badges || []) {
          const c = badge.conditions;
          if (badge.evidence_status !== 'feed' || badge.sku !== variant.sku
              || !badge.date || !safeURL(badge.source) || badge.source !== variant.url
              || !c || c.sku !== variant.sku || c.price !== variant.price
              || c.oldprice !== variant.oldprice || !(c.oldprice > c.price && c.price > 0)) continue;
          renderBadge(badge, selectionBadges, variant.currency);
        }
      } catch { /* Missing selection evidence leaves the badge absent. */ }
    }
    function selectVariant(variant) {
      const selected = variant || product;
      const serial = ++selectionSerial;
      selectionController?.abort(); selectionBadges.replaceChildren();
      // The API verified badges for its selected SKU. Do not carry those claims
      // onto a different licence without matching SKU evidence.
      badgeNodes.forEach(([badgeNode, badge]) => {
        const boundSku = badge.sku || badge.conditions?.sku || product.selected_sku;
        badgeNode.hidden = Boolean(variant && boundSku !== variant.sku)
          || (badge.evidence_status === 'feed' && (!badge.date || variant?.available === false));
      });
      if (variant && variant.sku !== product.selected_sku && variant.available
          && Number.isFinite(variant.price) && variant.price > 0) refreshDiscount(variant, serial);
      imageSlot.replaceChildren(picture(selected.picture || product.picture, product.name));
      amount.textContent = price(selected.price, selected.currency);
      details.textContent = (selected.params || []).map(p => `${p.name}: ${p.value}${p.unit ? ` ${p.unit}` : ''}`).join('\n');
      if (variant) details.append(document.createTextNode(`${details.textContent ? '\n' : ''}SKU: ${variant.sku} · ${variant.available ? 'В наличии' : 'Наличие уточняется'}`));
      const url = safeURL(selected.url);
      if (url) {
        const link = el('a', 'Открыть товар ↗'); link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; linkSlot.replaceChildren(link);
      } else linkSlot.replaceChildren(el('span', 'Ссылка на товар недоступна', 'unavailable'));
    }
    if (variants.length) {
      const label = el('label', 'Вариант лицензии / комплектации', 'variant-label'), select = el('select');
      select.setAttribute('aria-label', `${label.textContent}: ${product.name}`);
      variants.forEach((variant, index) => { const option = el('option', variant.name || variant.sku); option.value = String(index); select.append(option); });
      const selectedIndex = Math.max(0, variants.findIndex(v => v.sku === product.selected_sku));
      select.value = String(selectedIndex); select.addEventListener('change', () => selectVariant(variants[Number(select.value)]));
      label.append(select); node.append(label); selectVariant(variants[selectedIndex]);
    } else selectVariant(null);
    node.append(details, amount, linkSlot); return node;
  }
  function siteObservation(row) {
    const node = el('article', undefined, 'card site-observation');
    node.append(el('h3', row.name), el('p', 'Наблюдение сайта · не сопоставлено с каталогом', 'reason'));
    if (row.explanation) node.append(el('p', row.explanation, 'reason'));
    evidence(node, row);
    const url = safeURL(row.url);
    if (url) {
      const link = el('a', 'Открыть исходную страницу ↗', 'product-link');
      link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; node.append(link);
    }
    return node;
  }
  function renderCards(target, products, seen, site = false) {
    const groups = new Map();
    const observations = new Set();
    for (const product of products || []) {
      if (!product.product_key) {
        if (!site || !product.name) continue;
        const identity = JSON.stringify([product.name, product.url]);
        if (observations.has(identity)) continue;
        observations.add(identity);
      } else {
        if (seen.has(product.product_key)) continue;
        seen.add(product.product_key);
      }
      const section = product.section || (site ? 'Сохранённая выдача сайта' : 'Связанные решения');
      if (!groups.has(section)) groups.set(section, []);
      groups.get(section).push(product);
    }
    for (const [section, items] of groups) {
      const group = el('section', undefined, 'result-section'), cards = el('div', undefined, 'cards');
      group.append(el('h2', section), cards);
      items.forEach(product => cards.append(product.product_key ? card(product) : siteObservation(product)));
      target.append(group);
    }
  }
  const intents = {product: 'продукт', vendor: 'вендор', hardware_category: 'оборудование', software_category: 'категория ПО', task: 'задача', unknown: 'не определено'};
  const constraintLabels = {version: 'Версия', year: 'Год', edition: 'Редакция', os_edition: 'Редакция ОС', duration_months: 'Срок, мес.', users: 'Пользователи', devices: 'Устройства', os: 'ОС', license_type: 'Тип лицензии'};
  const mechanismLabels = {normalization: 'нормализация', alias: 'алиас', slang: 'жаргон', former_name: 'бывшее название', layout: 'раскладка', translit: 'транслитерация', morphology: 'морфология', typo: 'опечатка', exact: 'точное совпадение'};
  async function runSearch() {
    if (composing) return;
    cancelSuggestions();
    const serial = ++searchSerial, q = input.value.trim();
    searchController?.abort();
    $('results').replaceChildren(); $('recommendations').replaceChildren(); $('recommendations').hidden = true;
    $('understanding').replaceChildren(); $('understanding').hidden = true; status.className = '';
    if (!q) { status.textContent = 'Введите запрос для поиска.'; return; }
    const mode = document.querySelector('input[name="mode"]:checked').value;
    status.textContent = `Ищем «${q}»…`; searchController = new AbortController();
    try {
      const response = await fetch(`/search?${new URLSearchParams({q, mode})}`, {signal: searchController.signal});
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      if (serial !== searchSerial) return;
      const baseline = data.baseline;
      if (mode === 'site' && (!baseline || baseline.status !== 'available')) {
        status.textContent = `Выдача сайта недоступна: ${baseline?.reason || 'нет подтверждённого сохранённого снимка для этого запроса'}.`;
        evidence(status, baseline); return;
      }
      const seen = new Set(); renderCards($('results'), data.results, seen, mode === 'site');
      const count = $('results').querySelectorAll('.card').length;
      renderCards($('recommendations'), data.recommendations, seen);
      $('recommendations').hidden = !$('recommendations').childElementCount;
      status.textContent = mode === 'site'
        ? `«${data.query || q}» · Сохранённая выдача сайта: ${count} наблюдений`
        : count ? `«${data.query || q}» · ${count} продуктов` : 'Продукты не найдены. Попробуйте другое название или задачу.';
      if (baseline) evidence(status, baseline);
      if (data.understanding && mode === 'smart') {
        const u = data.understanding, box = $('understanding'); box.hidden = false;
        box.append(el('p', `Поняли запрос: ${u.normalized || q} · Намерение: ${intents[u.intent] || u.intent || 'не определено'}`));
        // Retrieval identity metadata is not a licence/SKU requirement.
        const constraints = Object.entries(u.constraints || {}).filter(([key]) => key !== 'unavailable_identity');
        if (constraints.length) box.append(el('p', `Ограничения: ${constraints.map(([k,v]) => `${constraintLabels[k] || k}: ${Array.isArray(v) ? v.join(', ') : v === 'renewal' ? 'продление' : v === 'new' ? 'новая' : v}`).join('; ')}`));
        if (u.mechanisms?.length) box.append(el('p', `Механизмы: ${u.mechanisms.map(value => mechanismLabels[value] || value).join(', ')}`));
        (u.sources || []).forEach(source => evidence(box, source));
      }
    } catch (error) {
      if (serial !== searchSerial || error.name === 'AbortError') return;
      status.className = 'error'; status.textContent = `Не удалось выполнить поиск (${error.message}). Попробуйте ещё раз.`;
    }
  }
  function queryEdited() {
    cancelSuggestions(); ++searchSerial; searchController?.abort();
    $('results').replaceChildren(); $('recommendations').hidden = true; $('understanding').hidden = true;
    status.className = '';
    status.textContent = input.value.trim() ? 'Нажмите «Найти» или выберите подсказку.' : 'Введите запрос для поиска.';
  }
  function scheduleSuggestions() {
    queryEdited();
    if (input.value.trim()) timer = setTimeout(suggest, 180);
  }
  input.addEventListener('compositionstart', () => {
    composing = true; committedInput = null;
    queryEdited();
  });
  input.addEventListener('compositionend', () => {
    composing = false; committedInput = input.value;
    scheduleSuggestions();
  });
  input.addEventListener('input', event => {
    if (composing || event.isComposing) { queryEdited(); return; }
    // Some browsers emit a final input after compositionend, others do not.
    // Keep the commit debounce/response even if that duplicate arrives late.
    if (input.value === committedInput) { committedInput = null; return; }
    committedInput = null;
    scheduleSuggestions();
  });
  input.addEventListener('keydown', event => {
    if (composing || event.isComposing || event.keyCode === 229) return;
    if (event.key === 'Escape') { event.preventDefault(); cancelSuggestions(); return; }
    if (!choices.length) return;
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      markChoice(active < 0 ? (event.key === 'ArrowDown' ? 0 : choices.length - 1)
        : (active + (event.key === 'ArrowDown' ? 1 : choices.length - 1)) % choices.length);
    } else if (event.key === 'Enter' && active >= 0) { event.preventDefault(); choose(active); }
  });
  input.addEventListener('blur', cancelSuggestions);
  $('search-form').addEventListener('submit', event => { event.preventDefault(); runSearch(); });
  document.querySelectorAll('input[name="mode"]').forEach(radio => radio.addEventListener('change', runSearch));
})();

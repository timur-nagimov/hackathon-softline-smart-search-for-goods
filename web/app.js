/* Product, suggestion and selected-SKU evidence comes from the API. */
'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const input = $('query'), suggestions = $('suggestions'), status = $('status');
  let searchSerial = 0, suggestSerial = 0, searchController, suggestController, timer;
  let choices = [], active = -1;
  let selectedCategory = null, categoryChip;
  let composing = false, committedInput = null;
  const queryLimit = 1000, queryNotice = $('query-notice');
  const validationMessage = 'Не удалось обработать запрос. Используйте не более 1000 символов и удалите управляющие символы.';
  const cutNotice = 'Запрос сокращён до 1000 символов';
  // Announce a cut only when something other than whitespace was removed.
  const announceCut = removed => { if (removed.join('').trim()) queryNotice.textContent = cutNotice; };
  function limitQuery() {
    const characters = Array.from(input.value);
    if (characters.length <= queryLimit) return;
    input.value = characters.slice(0, queryLimit).join('');
    announceCut(characters.slice(queryLimit));
  }
  function responseError(response) {
    const error = new Error(response.status === 422 ? validationMessage : `HTTP ${response.status}`);
    error.status = response.status;
    return error;
  }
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
  const absentNotes = new Set(['', '-', '–', '—', 'n/a', 'другое или отсутствует',
    'не определено', 'не определен', 'не определена', 'не указано']);
  function stockStatus(variant) {
    const raw = variant?.raw_fields?.attributes?.available;
    const source = typeof raw === 'string' ? raw.trim().toLowerCase() : '';
    if (source === 'true') return 'В наличии (по данным фида)';
    if (source === 'false') return 'Нет в наличии по данным фида';
    return 'Наличие уточняется';
  }
  function salesNotes(variant) {
    const source = variant?.raw_fields?.fields?.sales_notes;
    if (!Array.isArray(source)) return null;
    const notes = source.filter(note => typeof note === 'string' && !absentNotes.has(note.trim().toLowerCase()));
    if (!notes.length) return null;
    const block = el('div', undefined, 'sales-notes');
    const list = el('ul');
    for (const note of notes) list.append(el('li', note));
    block.append(el('strong', 'Условия продажи'), list);
    return block;
  }
  function addVariantOptions(select, variants) {
    const labelCounts = new Map();
    const options = variants.map((variant, index) => {
      const option = el('option', variant.name || variant.sku);
      // The native label collapses whitespace in the source name.
      if (!option.label) option.textContent = variant.sku;
      const label = option.label;
      labelCounts.set(label, (labelCounts.get(label) || 0) + 1);
      option.value = String(index);
      return option;
    });
    options.forEach((option, index) => {
      if (labelCounts.get(option.label) > 1) {
        option.prepend(document.createTextNode(`SKU ${variants[index].sku} · `));
      }
      select.append(option);
    });
  }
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
    const choice = choices[index];
    if (!choice) return;
    selectedCategory = choice.category;
    committedInput = null;
    input.value = choice.query; runSearch();
  }
  function showCategory(category) {
    if (category && !categoryChip) {
      categoryChip = el('button');
      categoryChip.id = 'category-scope';
      categoryChip.type = 'button';
      categoryChip.setAttribute('style', 'margin-top:8px;padding:4px 12px;border:1px solid var(--line);border-radius:1em;background:white');
      categoryChip.addEventListener('click', () => {
        selectedCategory = null;
        input.focus();
        runSearch();
      });
      $('search-form').after(categoryChip);
    }
    if (categoryChip) {
      categoryChip.hidden = !category;
      if (category) {
        categoryChip.textContent = `Категория: ${category.name} ×`;
        categoryChip.setAttribute('aria-label', `Снять фильтр категории «${category.name}»`);
      }
    }
  }
  async function suggest() {
    if (composing) return;
    limitQuery();
    const q = input.value.trim(), serial = ++suggestSerial;
    suggestController?.abort();
    if (!q) { closeSuggestions(); return; }
    suggestController = new AbortController();
    try {
      const response = await fetch(`/suggest?${new URLSearchParams({q})}`, {signal: suggestController.signal});
      if (!response.ok) throw responseError(response);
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
          const category = key === 'categories' && row.category_id
            ? {id: String(row.category_id), name: row.name, query} : null;
          node.addEventListener('click', () => choose(index)); group.append(node); choices.push({node, query, category});
        });
        suggestions.append(group);
      }
      suggestions.hidden = choices.length === 0;
      input.setAttribute('aria-expanded', String(choices.length > 0));
    } catch (error) {
      if (error.name !== 'AbortError' && serial === suggestSerial) {
        closeSuggestions();
        status.className = error.status === 422 ? 'error' : '';
        status.textContent = error.status === 422 ? validationMessage
          : 'Подсказки недоступны. Введите запрос и нажмите «Найти».';
      }
    }
  }
  function productMatchReason(product, search, originalReason) {
    // The fallback explains the product's identity, including absent names and
    // conflicting editions. It carries no selected-SKU suitability claim.
    if (product.relevant === false) return originalReason;
    const scores = product.score_components || {};
    if (scores.identity > 0) {
      const entity = (search.entities || []).find(row => row.product_key === product.product_key
        || (row.kind === 'category' && row.product_keys?.includes(product.product_key))
        || (row.kind === 'vendor' && row.vendor === product.vendor));
      if (entity?.kind === 'successor') return `«${product.name}» — преемник продукта «${entity.matched}». Проверьте редакцию и условия перехода.`;
      if (entity?.evidence_status === 'proposed') {
        const interpretation = `«${product.name}» — предложенная интерпретация запроса «${entity.matched}».`;
        return entity.scope ? `${interpretation} ${entity.scope}` : interpretation;
      }
      if (entity?.mechanism === 'former_name') return `Поиск учёл прежнее название «${entity.matched}» для товара «${product.name}».`;
      const source = (product.sources || []).find(row => row.to === product.product_key && row.from);
      if (source) return `В словаре «${source.from}» указывает на товар «${product.name}».`;
      if (scores.intent > 0) return `Товар «${product.name}» найден по запрошенной категории.`;
      return `Поиск связал запрос с товаром «${product.name}».`;
    }
    if (scores.full_text > 0) return `Товар «${product.name}» найден по тексту каталога.`;
    return `Товар «${product.name}» в результатах поиска.`;
  }
  function card(product, search) {
    const node = el('article', undefined, 'card'); node.dataset.productKey = product.product_key;
    const top = el('div', undefined, 'product-top'), imageSlot = el('div');
    top.append(imageSlot, el('h3', product.name)); node.append(top);
    const originalReason = product.explanation || product.reason || '';
    const reason = el('p', originalReason, 'reason');
    node.append(reason);
    const additionalReason = product.reason && product.reason !== originalReason
      ? el('p', product.reason, 'reason') : null;
    if (additionalReason) node.append(additionalReason);
    const requested = Object.entries(search?.constraints || {}).filter(([key]) => Object.hasOwn(constraintLabels, key));
    const checkConstraints = Boolean(search && (requested.length || Object.keys(product.constraint_status || {}).length));
    const selectionClaims = el('div');
    if (checkConstraints) {
      selectionClaims.setAttribute('aria-live', 'polite');
      node.append(selectionClaims);
    }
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
    const details = el('div', undefined, 'parameters'), priceBlock = el('div');
    const linkSlot = el('div', undefined, 'product-link');
    const cardSearchSerial = searchSerial;
    const canHaveDiscount = variant => variant.available === true && Number.isFinite(variant.price) && variant.price > 0;
    let selectionSerial = 0, selectionController;
    async function refreshSelection(variant, serial) {
      selectionController = new AbortController();
      try {
        const params = new URLSearchParams({product_key: product.product_key, sku: variant.sku});
        if (checkConstraints) {
          params.set('q', search.query);
          if (search.category) params.set('category', search.category);
        }
        const response = await fetch(`/variant-badges?${params}`, {signal: selectionController.signal});
        if (!response.ok) return;
        const data = await response.json();
        if (serial !== selectionSerial || cardSearchSerial !== searchSerial || !node.isConnected
            || data.product_key !== product.product_key || data.sku !== variant.sku
            || (checkConstraints && data.query !== undefined && data.query !== search.query)) return;
        if (checkConstraints && data.query === search.query) {
          for (const [key, value] of requested) {
            const verdict = data.constraint_status?.[key];
            if (typeof verdict !== 'string' || !Object.hasOwn(selectionLabels, verdict)) continue;
            const claim = el('p', `${constraintLabels[key]} «${constraintValue(value)}» — ${selectionLabels[verdict]}.`, 'reason sku-constraint');
            claim.dataset.constraint = key; claim.dataset.status = verdict;
            selectionClaims.append(claim);
          }
        }
        if (!canHaveDiscount(variant)) return;
        for (const badge of data.badges || []) {
          const c = badge.conditions;
          if (badge.evidence_status !== 'feed' || badge.sku !== variant.sku
              || !badge.date || !safeURL(badge.source) || badge.source !== variant.url
              || !c || c.sku !== variant.sku || c.price !== variant.price
              || c.oldprice !== variant.oldprice || !(c.oldprice > c.price && c.price > 0)) continue;
          renderBadge(badge, selectionBadges, variant.currency);
        }
      } catch { /* Unverified claims stay absent. */ }
    }
    function selectVariant(variant, explicit = false) {
      const selected = variant || product;
      const serial = ++selectionSerial;
      selectionController?.abort(); selectionBadges.replaceChildren(); selectionClaims.replaceChildren();
      const changed = Boolean(variant && variant.sku !== product.selected_sku);
      if (checkConstraints) {
        reason.textContent = changed ? productMatchReason(product, search, originalReason) : originalReason;
        if (additionalReason) additionalReason.hidden = changed;
      }
      // The API verified badges for its selected SKU. Do not carry those claims
      // onto a different licence without matching SKU evidence.
      badgeNodes.forEach(([badgeNode, badge]) => {
        const boundSku = badge.sku || badge.conditions?.sku || product.selected_sku;
        badgeNode.hidden = Boolean(variant && boundSku !== variant.sku)
          || (badge.evidence_status === 'feed' && (!badge.date || variant?.available === false));
      });
      if (explicit && changed && (checkConstraints || canHaveDiscount(variant))) refreshSelection(variant, serial);
      imageSlot.replaceChildren(picture(selected.picture || product.picture, product.name));
      priceBlock.replaceChildren(el('p', price(selected.price, selected.currency), 'price'));
      const notes = salesNotes(variant);
      if (notes) priceBlock.append(notes);
      details.textContent = (selected.params || []).map(p => `${p.name}: ${p.value}${p.unit ? ` ${p.unit}` : ''}`).join('\n');
      if (variant) details.append(document.createTextNode(`${details.textContent ? '\n' : ''}SKU: ${variant.sku} · ${stockStatus(variant)}`));
      const url = safeURL(selected.url);
      if (url) {
        const link = el('a', 'Открыть товар ↗'); link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; linkSlot.replaceChildren(link);
      } else linkSlot.replaceChildren(el('span', 'Ссылка на товар недоступна', 'unavailable'));
    }
    if (variants.length) {
      const label = el('label', 'Вариант лицензии / комплектации', 'variant-label'), select = el('select');
      select.setAttribute('aria-label', `${label.textContent}: ${product.name}`);
      addVariantOptions(select, variants);
      const selectedIndex = Math.max(0, variants.findIndex(v => v.sku === product.selected_sku));
      select.value = String(selectedIndex); select.addEventListener('change', () => selectVariant(variants[Number(select.value)], true));
      label.append(select); node.append(label); selectVariant(variants[selectedIndex]);
    } else selectVariant(null);
    node.append(details, priceBlock, linkSlot); return node;
  }
  function siteObservation(row) {
    const node = el('article', undefined, 'card site-observation');
    node.append(el('h3', row.name), el('p', 'Сохранённое наблюдение выдачи сайта', 'reason'));
    node.append(el('p', 'Цена, статус предложения, SKU, фото и наличие в снимке не представлены.', 'unavailable'));
    evidence(node, row);
    const url = safeURL(row.url);
    if (url) {
      const link = el('a', 'Открыть исходную страницу ↗', 'product-link');
      link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; node.append(link);
    } else node.append(el('span', 'Ссылка наблюдения недоступна', 'unavailable'));
    return node;
  }
  function renderCards(target, products, seen, site = false, search = null) {
    if (site) {
      // Preserve every ordered occurrence, including identical rows. A catalogue
      // family mapping supplies neither deduplication nor commercial evidence.
      const group = el('section', undefined, 'result-section'), cards = el('div', undefined, 'cards');
      group.append(el('h2', 'Сохранённая выдача сайта'), cards);
      for (const row of products || []) cards.append(siteObservation(row));
      if (cards.childElementCount) target.append(group);
      return;
    }
    const groups = new Map();
    for (const product of products || []) {
      if (!product.product_key || seen.has(product.product_key)) continue;
      seen.add(product.product_key);
      const section = product.section || 'Связанные решения';
      if (!groups.has(section)) groups.set(section, []);
      groups.get(section).push(product);
    }
    for (const [section, items] of groups) {
      const group = el('section', undefined, 'result-section'), cards = el('div', undefined, 'cards');
      group.append(el('h2', section), cards);
      items.forEach(product => cards.append(card(product, search)));
      target.append(group);
    }
  }
  const intents = {product: 'продукт', vendor: 'вендор', hardware_category: 'оборудование', software_category: 'категория ПО', task: 'задача', unknown: 'не определено'};
  const constraintLabels = {version: 'Версия', year: 'Год', edition: 'Редакция', os_edition: 'Редакция ОС', duration_months: 'Срок, мес.', users: 'Пользователи', devices: 'Устройства', os: 'ОС', license_type: 'Тип лицензии'};
  const selectionLabels = {match: 'выбранный вариант соответствует запросу', conflict: 'выбранный вариант не соответствует запросу', unknown: 'соответствие выбранного варианта не подтверждено'};
  const constraintValue = value => Array.isArray(value) ? value.join(', ') : value === 'renewal' ? 'продление' : value === 'new' ? 'новая' : value;
  const mechanismLabels = {normalization: 'нормализация', alias: 'алиас', slang: 'жаргон', former_name: 'бывшее название', layout: 'раскладка', translit: 'транслитерация', morphology: 'морфология', typo: 'опечатка', exact: 'точное совпадение'};
  async function runSearch() {
    if (composing) return;
    limitQuery();
    cancelSuggestions();
    const serial = ++searchSerial, q = input.value.trim();
    searchController?.abort();
    $('results').replaceChildren(); $('recommendations').replaceChildren(); $('recommendations').hidden = true;
    $('understanding').replaceChildren(); $('understanding').hidden = true; status.className = '';
    const mode = document.querySelector('input[name="mode"]:checked').value;
    if (selectedCategory && selectedCategory.query !== input.value) selectedCategory = null;
    const category = mode === 'smart' ? selectedCategory : null;
    showCategory(category);
    if (!q) { status.textContent = 'Введите запрос для поиска.'; return; }
    const params = new URLSearchParams({q, mode});
    if (category) params.set('category', category.id);
    status.textContent = `Ищем «${q}»…`; searchController = new AbortController();
    try {
      const response = await fetch(`/search?${params}`, {signal: searchController.signal});
      if (!response.ok) throw responseError(response);
      const data = await response.json();
      if (serial !== searchSerial) return;
      if (category && data.category !== category.id) throw new Error('Сервер не подтвердил выбранную категорию');
      const baseline = data.baseline;
      if (mode === 'site' && (!baseline || baseline.status !== 'available')) {
        status.textContent = `Выдача сайта недоступна: ${baseline?.reason || 'нет подтверждённого сохранённого снимка для этого запроса'}.`;
        evidence(status, baseline); return;
      }
      const seen = new Set();
      const cardSearch = mode === 'smart' ? {...data.understanding, query: q, category: category?.id} : null;
      renderCards($('results'), data.results, seen, mode === 'site', cardSearch);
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
        if (constraints.length) box.append(el('p', `Ограничения: ${constraints.map(([k,v]) => `${constraintLabels[k] || k}: ${constraintValue(v)}`).join('; ')}`));
        if (u.mechanisms?.length) box.append(el('p', `Механизмы: ${u.mechanisms.map(value => mechanismLabels[value] || value).join(', ')}`));
        (u.sources || []).forEach(source => evidence(box, source));
      }
    } catch (error) {
      if (serial !== searchSerial || error.name === 'AbortError') return;
      status.className = 'error';
      status.textContent = error.status === 422 ? validationMessage
        : `Не удалось выполнить поиск (${error.message}). Попробуйте ещё раз.`;
    }
  }
  function queryEdited() {
    selectedCategory = null; showCategory(null);
    cancelSuggestions(); ++searchSerial; searchController?.abort();
    $('results').replaceChildren(); $('recommendations').hidden = true; $('understanding').hidden = true;
    status.className = '';
    status.textContent = input.value.trim() ? 'Нажмите «Найти» или выберите подсказку.' : 'Введите запрос для поиска.';
  }
  function scheduleSuggestions() {
    queryNotice.textContent = '';
    limitQuery();
    queryEdited();
    if (input.value.trim()) timer = setTimeout(suggest, 180);
  }
  input.addEventListener('paste', event => {
    const raw = event.clipboardData?.getData('text/plain');
    if (raw === undefined || composing) return;
    const text = raw.replace(/\r\n|[\r\n\u2028\u2029]/g, ' ');
    const start = input.selectionStart ?? input.value.length;
    const end = input.selectionEnd ?? start;
    const head = input.value.slice(0, start), tail = input.value.slice(end);
    const pasted = Array.from(text);
    const room = Math.max(0, queryLimit - Array.from(head).length - Array.from(tail).length);
    if (text === raw && pasted.length <= room) return;
    // Cut only the pasted text; the user's own text around the caret stays.
    event.preventDefault();
    const kept = pasted.slice(0, room).join('');
    const value = head + kept + tail;
    if (value === input.value) return;
    input.value = value;
    committedInput = null;
    scheduleSuggestions();
    announceCut(pasted.slice(room));
    const caret = head.length + kept.length;
    input.setSelectionRange(caret, caret);
  });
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

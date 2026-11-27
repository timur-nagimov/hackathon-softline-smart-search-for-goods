## Merged interactions and uncovered findings

The inspected main is 56b558fe. Since the previous audit:

- T-1638 mounts the agent router: the actual demo now serves the agent page,
  profiles, search, clarification, trace and economics. This audit uses that
  entry point, without a live key or a QA-only router mount.
- T-1595 wires the genuine committed site captures into the API. The site toggle
  now works offline. This does not automatically supply the evaluator's separate
  default data/baseline cache; published before/after evidence remains incomplete.
- T-1244 improves family handling, but INFERIT platform/configuration repeats
  remain under T-1617/T-1618. The two synthetic profile systems remain separate
  under T-1586/T-1598; this audit creates no third profile system.
- T-1581 supplies useful full-feed firewall/VPN/category scopes; fixture membership
  and scope widening remain T-1678. T-1580 improves fallback intent on the fixture,
  but its explicit recipe negative regresses with the full catalogue (below).
- T-1673 plus T-1674 have the known deployment-context interaction: an absent
  Notion software request with a server condition can become a server purchase.
  T-1702 owns it; it is excluded from new DEFECT lines.
- T-1459 exposes agent-versus-rules evaluation and honest unsuitable/unknown
  counts. Task/kit suitability remains T-1675/T-1676/T-1688/T-1696/T-1697/T-1698.
  Existing tests/labels and published reports were not edited to improve scores.

Canonical check C: Ruff passed; **9,670 passed, four failed, three warnings in
626.60s**. All failures are unchanged Notion deployment tests already owned by
T-1702. The lead added T-1702 as this task's dependency and directed: finish and
commit the audit, declare blocked waiting for T-1702, then after resume merge main,
recheck affected rows/flows, run the full check and submit. No check is weakened.

The initial open board is stored in task-board-initial.txt; the final board is
task-board-final.txt in this audit folder. Covered defects are excluded:
version/compound terms/licence/selected-SKU proof T-1350/T-1357/T-1397/T-1408/
T-1415/T-1417/T-1434/T-1435/T-1578/T-1697; conjunction/disjunction T-1579/T-1684;
spellings T-1558; replacements T-1549; vendor-scoped hardware software-padding
T-1559; model grouping T-1617/T-1618; eligibility/base licence T-1681/T-1682/T-1688;
suggestions/category scope T-1564/T-1600/T-1620/T-1683; raw labels/exclusions
T-1233/T-1583; event integration/business unavailable page T-1221/T-1613/T-1660;
analytics wording T-1685; empty agent result/plurals T-1686; function words T-1687;
missing final pitch/replay/report refresh T-1155/T-1156/T-1157/T-1647/T-1699;
protection intent T-1641 and missing protection kit T-1675.

The hardware findings below concern wrong hardware roles among relevant cards,
not the software-padding/vendor cases of T-1559 or model collapse T-1617.
The recipe failure is on the served full catalogue after T-1580 merged; fixture
tests alone still pass. The signing discrepancy is main-page retrieval: the
agent already finds CSP/Rutoken, so it is not reported as a missing agent kit.

DEFECT: Electronic-signing task retrieval loses its purpose. On the full demo main page search «электронная подпись для ИП»: intent=unknown, zero relevant products and only unrelated «Популярное» HR/document products. /agent/search can find КриптоПро CSP 5.0 and Рутокен ЭЦП, proving a catalogue-backed answer exists, but the completed full agent walk also fills positions 3–4 with Labmedia «Электронный курс» and Sike «Гидравлические насосы». The earlier bounded HTTP probe returned only the two useful products. Evidence: full-072, full-agent-06 screenshots, full-observations.json own-12, full-agent-observations.json and agent-edge-probes.json. T-1678's listed scopes do not include electronic signing; T-1697's selected-SKU guards do not define its functional category.


DEFECT: A complete-server query with a CPU condition ranks CPU components as relevant. Build the full feed, run `bash scripts/demo.sh`, search «сервер с двумя процессорами» on the main page: top four are Ablecom CPU coolers ACL-S20070, ACL-S20080, ACL-S22130, ACL-S40260 in «По намерению», relevant:true; explanations say they are accessories, not complete servers, and no complete server leads. Evidence: full-069 screenshot and full-observations.json own-09.

DEFECT: A replacement laptop-battery request is turned into a purchase of complete notebooks. On the full demo main page search «запасной аккумулятор для ноутбука»: top four are complete Acer/Asus notebooks marked relevant:true in «По намерению», without a battery shortage or honest alternative explanation. Evidence: full-064 screenshot and full-observations.json own-04. T-1654 covers router expansion modules only.

DEFECT: The explicit no-answer example «рецепт торта» becomes a software task on the full agent. Open /agent, choose «Опишите задачу», submit «рецепт торта»: intent=task, OS/users questions, and «Кулинарные рецепты» at 4,270 ₽ as an analogue instead of honest no-answer/popular treatment. Skip works and still shows that product. Fixture runs classify it as nonsense. Evidence: full-agent task-4 screenshot, agent-edge-probes.json and diagnostics/recipe-skip-diagnostic.jpg. T-1580 is merged; no open task owns this full-feed regression.

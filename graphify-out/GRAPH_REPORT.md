# Graph Report - big-iron-quant-server  (2026-11-08)

## Corpus Check
- 3 files · ~1,592 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 21 nodes · 32 edges · 4 communities (2 shown, 2 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a50b8aa1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- app.py
- analyze_stock
- get_google_news
- CLAUDE.md

## God Nodes (most connected - your core abstractions)
1. `analyze_stock()` - 9 edges
2. `get_google_news()` - 3 edges
3. `get_real_ticker()` - 3 edges
4. `format_money()` - 3 edges
5. `get_wallstreet_reports()` - 3 edges
6. `health_check()` - 2 edges
7. `fmt()` - 2 edges
8. `graphify` - 1 edges

## Surprising Connections (you probably didn't know these)
- `analyze_stock()` --references--> `get`  [EXTRACTED]
  app.py →   _Bridges community 2 → community 1_
- `analyze_stock()` --calls--> `get_real_ticker()`  [EXTRACTED]
  app.py → app.py  _Bridges community 0 → community 1_

## Import Cycles
- None detected.

## Communities (4 total, 2 thin omitted)

### Community 1 - "analyze_stock"
Cohesion: 0.40
Nodes (3): analyze_stock(), fmt(), format_money()

### Community 2 - "get_google_news"
Cohesion: 0.40
Nodes (3): get_google_news(), get_wallstreet_reports(), health_check()

## Knowledge Gaps
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `analyze_stock()` connect `analyze_stock` to `app.py`, `get_google_news`?**
  _High betweenness centrality (0.103) - this node is a cross-community bridge._
- **Why does `get_wallstreet_reports()` connect `get_google_news` to `app.py`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Why does `health_check()` connect `get_google_news` to `app.py`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
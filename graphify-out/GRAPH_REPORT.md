# Graph Report - Screen  (2026-08-24)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 40 nodes · 105 edges · 8 communities
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8ffec12f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3

## God Nodes (most connected - your core abstractions)
1. `run_once()` - 14 edges
2. `render_coin_card()` - 13 edges
3. `render_card()` - 9 edges
4. `run_rotation()` - 9 edges
5. `run_album()` - 8 edges
6. `render_top10_card()` - 8 edges
7. `font()` - 7 edges
8. `render_album()` - 7 edges
9. `fetch_selected_coins()` - 7 edges
10. `CoinData` - 5 edges

## Surprising Connections (you probably didn't know these)
- `render_card()` --references--> `MarketData`  [EXTRACTED]
  btc_screen.py → btc_screen.py  _Bridges community 1 → community 0_
- `render_coin_card()` --references--> `CoinData`  [EXTRACTED]
  btc_screen.py → btc_screen.py  _Bridges community 3 → community 0_
- `font()` --calls--> `Path`  [EXTRACTED]
  btc_screen.py →   _Bridges community 0 → community 2_
- `fetch_market_data()` --calls--> `http_json()`  [EXTRACTED]
  btc_screen.py → btc_screen.py  _Bridges community 1 → community 3_
- `run_once()` --calls--> `fetch_market_data()`  [EXTRACTED]
  btc_screen.py → btc_screen.py  _Bridges community 1 → community 2_

## Import Cycles
- None detected.

## Communities (8 total, 0 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.29
Nodes (10): draw_center(), font(), hex_to_rgb(), money(), render_card(), render_coin_card(), scaled_points(), FreeTypeFont (+2 more)

### Community 1 - "Community 1"
Cohesion: 0.42
Nodes (8): clear_remote_images(), fetch_market_data(), get_url(), MarketData, run_album(), set_album_autoplay(), set_remote_image(), upload_file()

### Community 2 - "Community 2"
Cohesion: 0.47
Nodes (9): apply_config(), load_config(), main(), render_album(), run_once(), run_rotation(), selected_coin_ids(), Namespace (+1 more)

### Community 3 - "Community 3"
Cohesion: 0.43
Nodes (7): CoinData, compact_money(), fetch_selected_coins(), fetch_top_coins(), http_json(), render_top10_card(), datetime

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `font()` connect `Community 0` to `Community 1`, `Community 2`, `Community 3`?**
  _High betweenness centrality (0.089) - this node is a cross-community bridge._
- **Why does `render_coin_card()` connect `Community 0` to `Community 1`, `Community 2`, `Community 3`?**
  _High betweenness centrality (0.052) - this node is a cross-community bridge._
- **Why does `run_once()` connect `Community 2` to `Community 0`, `Community 1`, `Community 3`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._

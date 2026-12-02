# Plan: announcements feed (figures before retailers list them)

Date: 2026-12-02 · Status: Phase 1 in progress (feature/announcements-feed)

## Goal

Catch Hatsune Miku figures when they are **announced**, months before HLJ, Solaris, Nin-Nin-Game or Latendo
list them. Prize (crane-game) figures are the biggest gap. Example: SEGA's *FIGURIZMα -Hatsune Miku- daybreak*
was announced on 2026-12-01 for "next spring". None of the current sources will have it for months.

## Not X / Twitter

The announcement that prompted this was a post by `@seganewsnavi`, but scraping X is ruled out:

- X's terms forbid scraping without permission. The official API is paid, and its pricing keeps changing.
- Posts are behind a login and rendered by JavaScript, and bot blocking is aggressive. GitHub Actions IPs would
  be blocked, which means another home-PC task like the Latendo fetch, and a more fragile one.
- The useful content is in the image. The text gives a name and "next spring", with no price, JAN or date.

The same announcements reach the official sources below, which can be read with the stdlib.

## Sources checked (2026-12-02, `urllib` from the home connection)

| Source | URL | Result | Use |
|---|---|---|---|
| Crypton official Miku blog | `https://blog.piapro.net/feed` | WordPress RSS, 10 items (about 12 days), each with categories such as `フィギュア`, `グッズ`, `くじ`. `?paged=2` works for backfill. Covers GSC, FuRyu, Ensky and other makers. | **Phase 1** |
| Bandai Spirits prize (Banpresto) | `https://bsp-prize.jp/title/IP00003994/` (初音ミク title page) | Server-rendered HTML. Each card has the name, release text (`2026年8月27日（木）より順次登場予定`) and `/item/{id}/`. 15 items on page 1. There is no robots.txt. Monthly schedule at `/schedule/?d=YYYY-MM`. | **Phase 1** |
| SEGA Plaza (SEGA prize) | `https://segaplaza.jp/calendar/?type=prize` | Server-rendered, but **current month only** (20 items for Dec 2026, none Miku). Guessed month parameters are ignored. Search and news are rendered by JS (Nuxt; the page references `/calendar/_payload.json?...`). No feed, and no robots.txt. | Phase 2 (look into the payload JSON) |
| Taito prize | `https://www.taito.co.jp/prize` | Rendered by JS (template placeholders in the HTML). robots.txt sets `Crawl-delay: 20`. | Skip |
| FuRyu | `charahiroba.com` | DNS failure, so the correct domain is unknown. FuRyu items do appear on the Crypton blog. | Skip for now |
| Good Smile news | `https://www.goodsmile.com/en/news` | No feed. Mostly shipping notices. The GSC catalogue is already scraped (`gsc_scraper.py`). | Skip |
| MikuFan | `www.mikufan.com/feed/` | DNS failure, so the site appears to be gone. | Skip |

Notes:
- `blog.piapro.jp` serves a certificate for `blog.piapro.net`, so use the `.net` host.
- Reachability **from GitHub Actions has not been tested**. The first implementation step is a `workflow_dispatch`
  probe. If a source returns 403 there, it follows the Latendo pattern (fetched on the home PC, merged in CI) or is dropped.

## Design

**Keep it separate from the catalogue.** Announcements go into `public/news.json`, not `figures.json`. Announced
items have no price and no JAN, and their names change between the Japanese announcement and the English retail
listing. Merging them automatically would add duplicates and wrong rows to the catalogue.

`news.json` entry:

```json
{
  "id": "piapro:12345",
  "source": "piapro | bsp",
  "title": "グッドスマイルカンパニーより「ねんどろいど 初音ミク 気まぐれメルシィVer.」が登場！",
  "url": "https://blog.piapro.net/...",
  "announced": "2026-11-26",
  "release_text": "2026年8月27日（木）より順次登場予定",
  "release_month": "2026-08",
  "kind": "figure | prize | kuji",
  "matched_figure_id": null
}
```

- Only facts and a link out are stored. Promo images are not copied: they are often marked 監修中 (pending
  licensor approval) and belong to the rights holders. See the open decisions.
- `scraper/news_scraper.py` uses the stdlib only (`urllib`, `xml.etree`, `re`/`html.parser`) and has one function per source.
  - piapro: parse the RSS and keep items whose categories include `フィギュア`. Whether `くじ` items are kept is an open decision.
  - bsp: parse the cards on the Miku title page and keep figure types (reuse `hlj_scraper.classify` so plushies
    and goods are dropped, the same way they are for retailers).
  - Reuse `ninnin_scraper.robots_rules` / `robots_allows`, check robots.txt every run, keep a polite delay, and send
    the existing User-Agent.
- Merge by `id` (new entries are added and existing ones refreshed). Drop entries once `matched_figure_id` is set
  and the figure is in the catalogue, or when they are more than 12 months past their release month.
- CI: a new step in `daily_scrape.yml` after the vendor scrapers, with `continue-on-error: true` so a news failure
  never blocks the figure update. It commits `news.json` along with the other data.
- Frontend: a small "Announced" list (title, maker, release month, source link) in the Explore panel or as its own
  view. It uses the existing tokens and links out.

## Phases

1. **Probe**: a `workflow_dispatch` job that fetches the piapro feed and the BSP Miku page from Actions and logs
   the status codes. It does not commit anything.
2. **Phase 1**: `news_scraper.py` (piapro + bsp), fixture-based parsing tests in `test_scrapers.py` (an RSS
   sample and a BSP card sample), the CI step, and the "Announced" UI.
3. **Phase 2**: SEGA Plaza. Check whether `/calendar/_payload.json` (Nuxt) returns prize items with names and dates,
   and whether other months can be reached. Add it only if that can be done without a headless browser.
4. **Phase 3 (optional)**: suggest catalogue matches with a fuzzy name and maker match, for confirmation by hand only.
   Nothing is linked automatically.

## Open decisions (Julian)

Phase 1 went ahead with these defaults (2026-12-02); change any of them in review.

- [x] Images: **shown**, hotlinked from the source (Julian asked to see figure images). Nothing is copied.
- [x] くじ (lottery) and non-figure goods: **figures only** (blog `フィギュア` category; prize-site plush and goods skipped).
- [x] Bandai Spirits prize figures: **announcements feed only**, not added to the catalogue.
- [x] UI placement: a separate **"Announced" view** next to Grid / List / Calendar, plus a "Just announced" item in Explore.

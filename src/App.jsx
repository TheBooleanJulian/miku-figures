import { useState, useEffect, useMemo, useCallback, createContext, useContext } from "react";

/* ──────────────────────────────────────────────────────────────────────
   CONSTANTS
────────────────────────────────────────────────────────────────────── */

const FIGURES_JSON_URL = "./figures.json";
const META_JSON_URL    = "./meta.json";
const NEWS_JSON_URL    = "./news.json";
const RATES_JSON_URL   = "./rates.json";   // ECB daily rates, units per EUR (fx_rates.py)
const OFFERS_JSON_URL  = "./offers.json";  // other shops' prices for a figure (scraper/offers.py)
const UPDATES_JSON_URL = "./updates.json"; // figures each daily scrape added (scraper/updates.py)
const UPDATES_HASH     = "#new";           // link straight to the What's new view

// Currencies in the header picker. Prices are shown in the chosen one, converted
// from the vendor's currency when needed.
const CURRENCIES = {
  SGD: { prefix: "S$" },  USD: { prefix: "US$" }, JPY: { prefix: "¥", digits: 0 },
  EUR: { prefix: "€" },   GBP: { prefix: "£" },   AUD: { prefix: "A$" },
  CAD: { prefix: "C$" },  HKD: { prefix: "HK$" }, MYR: { prefix: "RM" },
  PHP: { prefix: "₱" },
};
const DEFAULT_CURRENCY = "SGD";
// Used until rates.json loads, or if it can't (approximate, Dec 2026).
const FALLBACK_RATES = { EUR: 1, SGD: 1.41, USD: 1.09, JPY: 174 };
// Announcement sources (news_scraper.py). `id` matches each entry's `source`.
const NEWS_SOURCES = {
  piapro: { name: "Crypton official blog", url: "https://blog.piapro.net/" },
  bsp:    { name: "Bandai Spirits prize",  url: "https://bsp-prize.jp/" },
};
const YEAR_MIN = 2007;
// Upper bound of the year filter; leaves room for announced pre-orders.
const YEAR_MAX = new Date().getFullYear() + 2;
const SCRAPE_WORKFLOW_URL = "https://github.com/TheBooleanJulian/miku-figures/actions/workflows/daily_scrape.yml";

// Retailers the daily scrape checks. `id` matches each row's `source`.
const VENDORS = [
  { id: "hlj",     name: "HobbyLink Japan", site: "hlj.com",          url: "https://www.hlj.com",           currency: "SGD", note: "Search listings, then product pages" },
  { id: "solaris", name: "Solaris Japan",   site: "solarisjapan.com", url: "https://solarisjapan.com",      currency: "USD", note: "Figures HLJ lacks; JAN duplicates skipped" },
  { id: "latendo", name: "Latendo",         site: "latendo.com",      url: "https://www.latendo.com/shop",  currency: "SGD", note: "Sitemap + product pages; name duplicates skipped" },
  { id: "ninnin",  name: "Nin-Nin-Game",    site: "nin-nin-game.com", url: "https://www.nin-nin-game.com/en/", currency: "USD", note: "Sitemap + product pages, incl. 2nd hand; JAN duplicates skipped" },
  { id: "gsc",     name: "Good Smile Company", site: "goodsmile.com", url: "https://www.goodsmile.com/en",  currency: "JPY", note: "Official catalogue; JAN duplicates skipped" },
  { id: "toycoin", name: "ToyCoin",         site: "toycoin.com.sg",   url: "https://toycoin.com.sg",        currency: "SGD", note: "Singapore shop, Vocaloid collection listing; prices on figures other sources have shown under Where to buy" },
  { id: "mfl",     name: "MyFigureList",    site: "myfigurelist.com", url: "https://myfigurelist.com",      currency: "JPY", note: "Figure database, lowest shop price; fills gaps, JAN duplicates skipped" },
];
const vendorOf = id => VENDORS.find(v => v.id === id);

const TYPE_ORDER = [
  "Scale", "Nendoroid", "Pop Up Parade", "Figma",
  "Prize", "Mini / Petite", "Plush / Soft", "Doll / BJD",
  "Bust", "Garage Kit", "Other",
];

const SORT_OPTIONS = [
  { value: "date-desc",  label: "Newest first" },
  { value: "date-asc",   label: "Oldest first" },
  { value: "name-asc",   label: "Name A → Z" },
  { value: "name-desc",  label: "Name Z → A" },
  { value: "maker-asc",  label: "Maker A → Z" },
  { value: "price-desc", label: "Price high → low" },
  { value: "price-asc",  label: "Price low → high" },
];

/* ──────────────────────────────────────────────────────────────────────
   SAMPLE FALLBACK DATA  (shown when figures.json can't be loaded)
────────────────────────────────────────────────────────────────────── */
const DEMO_FIGURES = Array.from({ length: 24 }, (_, i) => {
  const events = ["Snow Miku", "Racing Miku", "Sakura Miku", "Magical Mirai", "Symphony"];
  const makers = ["Good Smile Company", "Taito", "Max Factory", "Kotobukiya", "Alter", "FuRyu", "SEGA"];
  const year   = 2007 + (i * 7) % 19;
  const type   = TYPE_ORDER[i % TYPE_ORDER.length];
  const event  = i % 3 ? [events[i % events.length]] : [];
  const maker  = makers[i % makers.length];
  return {
    id: `demo-${i}`,
    name: `Hatsune Miku ${event[0] || ""} ${year} Ver.`.replace(/\s+/g, " "),
    manufacturer: maker,
    release_date: `${year}-${String((i % 12) + 1).padStart(2, "0")}`,
    year, type,
    scale: type === "Scale" ? `1/${[4, 6, 7, 8][i % 4]}` : null,
    price_sgd: type === "Prize" ? null : [55, 64, 130, 165, 198, 242][i % 6],
    image_url: null, events: event, illustrator: null,
    tags: [type, ...event, maker], source: VENDORS[i % VENDORS.length].id,
  };
});

/* ──────────────────────────────────────────────────────────────────────
   HELPERS
────────────────────────────────────────────────────────────────────── */

// The vendor's own price: SGD (HLJ, Latendo, ToyCoin), else USD (Solaris, Nin-Nin-Game),
// else JPY (Good Smile Company, MyFigureList). [amount, currency] or null.
function vendorPrice(f) {
  if (f.price_sgd) return [f.price_sgd, "SGD"];
  if (f.price_usd) return [f.price_usd, "USD"];
  if (f.price_jpy) return [f.price_jpy, "JPY"];
  return null;
}

// Other shops selling the same figure (offers.json, keyed by JAN or "id:<figure id>")
// become `f.offers`: the figure's own vendor price first, then theirs. Figures one
// shop sells are left as they are.
function attachOffers(figs, offers, rates) {
  return figs.map(f => {
    const extra = ((f.barcode && offers[f.barcode]) || offers[`id:${f.id}`] || [])
      .filter(o => o.source !== f.source && o.price > 0);
    if (!extra.length) return f;
    const vp = vendorPrice(f);
    const own = vp ? [{ source: f.source, price: vp[0], currency: vp[1], url: f.detail_url, status: f.status ?? null }] : [];
    const all = [...own, ...extra];
    return { ...f, offers: BLIND_BOX_RE.test(f.name) ? markSingleBoxes(all, rates) : all };
  });
}

// Blind boxes and trading figures are sold both one box at a time and as the whole
// set, sometimes under the same JAN (Good Smile lists ¥2,200 a box where ToyCoin sells
// the set of 6). Titles don't say which, so the price does: among such a figure's
// offers, one under SINGLE_BOX_RATIO of the others' median is marked `single` and left
// out of the lowest price. Other figures are never marked: a 3x gap there is a deal.
const BLIND_BOX_RE = /blind ?box|trading|surprise|gacha|capsule|packs?|pieces|figure collection|random/i;
const SINGLE_BOX_RATIO = 0.4;

function markSingleBoxes(offers, rates) {
  const sgd = offers.map(o => offerPrice(o, "SGD", rates));
  return offers.map((o, i) => {
    const others = sgd.filter((p, j) => j !== i && p != null).sort((a, b) => a - b);
    if (sgd[i] == null || !others.length) return o;
    const median = others[Math.floor(others.length / 2)];
    return sgd[i] < median * SINGLE_BOX_RATIO ? { ...o, single: true } : o;
  });
}

function offerPrice(o, cur, rates) {
  if (o.currency === cur) return o.price;
  if (!rates[o.currency] || !rates[cur]) return null;
  return o.price / rates[o.currency] * rates[cur];
}

// Offers someone can buy the whole item from: not sold out, not a single blind box.
// Falls back step by step so a figure always has a price.
function buyable(offers) {
  const sets = offers.filter(o => !o.single);
  const pool = sets.length ? sets : offers;
  const live = pool.filter(o => o.status !== "sold_out");
  return live.length ? live : pool;
}

// Price in `cur`: the lowest offer for a figure several shops sell; else the vendor's
// own figure when it has one in that currency, else the vendor price converted with
// `rates` (units per EUR).
function priceIn(f, cur, rates) {
  if (f.offers) {
    const ps = buyable(f.offers).map(o => offerPrice(o, cur, rates)).filter(p => p != null);
    return ps.length ? Math.min(...ps) : null;
  }
  const own = { SGD: f.price_sgd, USD: f.price_usd, JPY: f.price_jpy }[cur];
  if (own) return own;
  const vp = vendorPrice(f);
  if (!vp || !rates[vp[1]] || !rates[cur]) return null;
  return vp[0] / rates[vp[1]] * rates[cur];
}

function fmtMoney(n, cur) {
  if (n == null) return null;
  const c = CURRENCIES[cur] || {};
  const d = c.digits ?? 2;
  return (c.prefix || `${cur} `) +
    new Intl.NumberFormat("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }).format(n);
}

// Selected currency + rates, read by every component that shows a price.
const MoneyContext = createContext({ currency: DEFAULT_CURRENCY, rates: FALLBACK_RATES });
function useMoney() {
  const { currency, rates } = useContext(MoneyContext);
  return fig => fmtMoney(priceIn(fig, currency, rates), currency);
}

function sortFigures(list, mode, rates) {
  const sgd = f => priceIn(f, "SGD", rates);
  return [...list].sort((a, b) => {
    switch (mode) {
      case "date-desc":  return (b.release_date || "0").localeCompare(a.release_date || "0");
      case "date-asc":   return (a.release_date || "9").localeCompare(b.release_date || "9");
      case "name-asc":   return a.name.localeCompare(b.name);
      case "name-desc":  return b.name.localeCompare(a.name);
      case "maker-asc":  return (a.manufacturer || "").localeCompare(b.manufacturer || "");
      case "price-desc": return (sgd(b) || 0) - (sgd(a) || 0);
      case "price-asc":  return (sgd(a) || Infinity) - (sgd(b) || Infinity);
      default: return 0;
    }
  });
}

// "2026-11" for the current month; releases from this month on count as upcoming.
const THIS_MONTH = new Date().toISOString().slice(0, 7);
const isUpcoming = f => (f.release_date || "") >= THIS_MONTH;
const PRICE_PRESETS = [50, 100, 200, 500];

// "2026-12-07" -> "Sun, 7 Dec 2026" (scrape dates are Singapore dates)
function dayLabel(day) {
  return new Date(`${day}T12:00:00+08:00`).toLocaleDateString("en-SG",
    { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Singapore" });
}

// The Singapore date of an ISO timestamp, as YYYY-MM-DD
function sgDate(iso) {
  return new Date(iso).toLocaleDateString("en-CA", { timeZone: "Asia/Singapore" });
}

function monthLabel(ym) {
  if (!ym) return "Release date unknown";
  const [y, m] = ym.split("-").map(Number);
  return new Date(y, (m || 1) - 1, 1).toLocaleDateString("en-SG", { month: "long", year: "numeric" });
}

// Figures grouped by release month, newest month first (oldest first when `asc`),
// unknown dates last. Order within a month is kept.
function groupByMonth(list, asc) {
  const m = new Map();
  list.forEach(f => {
    const k = (f.release_date || "").slice(0, 7);
    if (!m.has(k)) m.set(k, []);
    m.get(k).push(f);
  });
  return [...m.entries()].sort(([a], [b]) => (!a) - (!b) || (asc ? a.localeCompare(b) : b.localeCompare(a)));
}

// Count values across figures, most common first.
function countBy(figures, pick) {
  const m = new Map();
  figures.forEach(f => [].concat(pick(f) || []).forEach(v => m.set(v, (m.get(v) || 0) + 1)));
  return [...m.entries()].sort((a, b) => b[1] - a[1] || String(a[0]).localeCompare(String(b[0])));
}

// Enter/Space activates a clickable non-button element.
const onActivate = fn => e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fn(); } };

/* ──────────────────────────────────────────────────────────────────────
   THEME
────────────────────────────────────────────────────────────────────── */

function currentTheme() {
  const set = document.documentElement.dataset.theme;
  if (set) return set;
  return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
}

function ThemeToggle() {
  const [theme, setTheme] = useState(currentTheme);
  const next = theme === "dark" ? "light" : "dark";
  const toggle = () => {
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("theme", next); } catch { /* private mode: choice lasts this visit */ }
    setTheme(next);
  };
  return (
    <button className="btn btn--ghost" onClick={toggle} aria-label={`Switch to ${next} theme`}>
      {next === "light" ? "Light" : "Dark"}
    </button>
  );
}

/* ──────────────────────────────────────────────────────────────────────
   SUB-COMPONENTS
────────────────────────────────────────────────────────────────────── */

function ImageIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="3" y="3" width="18" height="18" rx="2" /><circle cx="9" cy="9" r="2" /><path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21" />
    </svg>
  );
}

function Thumbnail({ src, name, fit = "cover" }) {
  const [err, setErr] = useState(false);
  if (!src || err) {
    return (
      <div className="thumb-empty">
        <ImageIcon />
        <span className="mono-sm">No image</span>
      </div>
    );
  }
  return (
    <img src={src} alt={name} loading="lazy" onError={() => setErr(true)}
      style={{ width: "100%", height: "100%", objectFit: fit }} />
  );
}

function FigureCard({ fig, onOpen }) {
  const money = useMoney();
  const open = () => onOpen(fig);
  return (
    <article className="card" tabIndex={0} role="button" aria-label={fig.name}
      onClick={open} onKeyDown={onActivate(open)}>
      <div className="card__img">
        <Thumbnail src={fig.image_url} name={fig.name} />
        <span className="badge badge--sm card__type">{fig.type}</span>
        <span className="mono-sm card__year">{fig.year || "—"}</span>
        {(fig.events?.length > 0 || fig.offers) && (
          <div className="card__events">
            {(fig.events || []).slice(0, 2).map(ev => <span key={ev}>{ev}</span>)}
            {fig.offers && <span className="card__shops">{fig.offers.length} shops</span>}
          </div>
        )}
      </div>
      <div className="card__body">
        <div className="card__name">{fig.name}</div>
        <div className="card__meta">
          <span className="card__maker">{fig.manufacturer || "—"}</span>
          <span className="mono-sm card__price" title={fig.offers ? `Lowest of ${fig.offers.length} shops` : undefined}>
            {money(fig) || "—"}
          </span>
        </div>
      </div>
    </article>
  );
}

// An announced figure: not at retailers yet, so the card links out to the announcement.
function AnnouncementCard({ item }) {
  const src = NEWS_SOURCES[item.source];
  return (
    <a className="card card--link" href={item.url} target="_blank" rel="noopener noreferrer">
      <div className="card__img card__img--square">
        <Thumbnail src={item.image_url} name={item.title} fit="contain" />
        <span className="badge badge--sm card__type">{item.kind === "prize" ? "Prize" : "Announced"}</span>
      </div>
      <div className="card__body">
        <div className="card__name card__name--long">{item.title}</div>
        <div className="mono-sm card__price">{item.release_month ? monthLabel(item.release_month) : "Release TBA"}</div>
        <div className="card__meta">
          <span className="card__maker">{src?.name || item.source} · {item.announced}</span>
        </div>
      </div>
    </a>
  );
}

function FigureRow({ fig, onOpen }) {
  const money = useMoney();
  const open = () => onOpen(fig);
  return (
    <div className="row" tabIndex={0} role="button" aria-label={fig.name}
      onClick={open} onKeyDown={onActivate(open)}>
      <div className="row__img"><Thumbnail src={fig.image_url} name={fig.name} /></div>
      <div className="row__main">
        <div className="row__name">{fig.name}</div>
        <div className="row__sub">
          {fig.manufacturer}{fig.illustrator ? ` · ${fig.illustrator}` : ""}
          {vendorOf(fig.source) ? ` · ${vendorOf(fig.source).name}` : ""}
        </div>
      </div>
      <span className="badge badge--sm">{fig.type}</span>
      <span className="mono-sm row__col row__year">{fig.year || "—"}</span>
      <span className="mono-sm row__col row__scale">{fig.scale || ""}</span>
      <span className="mono-sm row__col row__price" title={fig.offers ? `Lowest of ${fig.offers.length} shops` : undefined}>
        {fig.offers ? "from " : ""}{money(fig) || "—"}
      </span>
    </div>
  );
}

function DetailModal({ fig, onClose }) {
  useEffect(() => {
    const handler = e => e.key === "Escape" && onClose();
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  const vendor = vendorOf(fig.source);
  const { currency } = useContext(MoneyContext);
  const money = useMoney();
  // Converted prices also show what the vendor actually charges
  const vp = vendorPrice(fig);
  const converted = vp && vp[1] !== currency &&
    !{ SGD: fig.price_sgd, USD: fig.price_usd, JPY: fig.price_jpy }[currency];
  const price = fig.offers ? money(fig) && `from ${money(fig)}`
    : money(fig) && (converted ? `≈ ${money(fig)} (vendor: ${fmtMoney(vp[0], vp[1])})` : money(fig));
  const specs = [
    { label: "Manufacturer", value: fig.manufacturer },
    { label: "Release date", value: fig.release_date, mono: true },
    { label: "Type",         value: fig.type },
    { label: "Scale",        value: fig.scale, mono: true },
    { label: "Price",        value: price, mono: true },
    { label: "Illustrator",  value: fig.illustrator },
    { label: "Dimensions",   value: fig.dimensions, mono: true },
    { label: "Material",     value: fig.material },
    { label: "JAN code",     value: fig.barcode, mono: true },
    { label: "Vendor",       value: vendor?.name },
  ].filter(s => s.value);

  return (
    <div className="scrim" onClick={onClose}>
      <div className="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title"
        onClick={e => e.stopPropagation()}>
        <button className="btn btn--sm dialog__close" onClick={onClose} autoFocus>Close</button>

        {/* Portrait image panel; contained so the figure is never cropped */}
        <div className={`dialog__img${fig.image_url ? "" : " dialog__img--empty"}`}>
          <div className="dialog__img-inner">
            <Thumbnail src={fig.image_url} name={fig.name} fit="contain" />
          </div>
          <span className="badge">{fig.type}</span>
        </div>

        <div className="dialog__body">
          <h2 id="dialog-title" className="dialog__title">{fig.name}</h2>

          <div className="specs">
            {specs.map(s => (
              <div key={s.label} className="panel panel--raised">
                <div className="panel__title">{s.label}</div>
                <div className={`spec__value ${s.mono ? "mono" : ""}`}>{s.value}</div>
              </div>
            ))}
          </div>

          {fig.offers && <WhereToBuy offers={fig.offers} />}

          {fig.events?.length > 0 && (
            <div className="dialog__section">
              <div className="panel__title">Series / event</div>
              <div className="filter__chips">
                {fig.events.map(ev => <span key={ev} className="badge badge--cyan">{ev}</span>)}
              </div>
            </div>
          )}

          {fig.tags?.length > 0 && (
            <div className="dialog__section">
              <div className="panel__title">Tags</div>
              <div className="filter__chips">
                {[...new Set(fig.tags)].map(t => <span key={t} className="badge">{t}</span>)}
              </div>
            </div>
          )}

          {fig.description && <p className="dialog__desc">{fig.description}</p>}

          {fig.detail_url && (
            <a className="btn btn--primary dialog__link" href={fig.detail_url} target="_blank" rel="noopener noreferrer">
              View on {vendor?.name || "vendor"} ↗
            </a>
          )}
        </div>
      </div>
    </div>
  );
}

const STATUS_LABELS = { in_stock: "In stock", preorder: "Pre-order", sold_out: "Sold out" };

// Price comparison for a figure several shops sell: cheapest first, in the chosen currency.
function WhereToBuy({ offers }) {
  const { currency, rates } = useContext(MoneyContext);
  // Whole-item offers first, then single blind boxes; sold out last within each
  const rank = o => (o.single ? 2 : 0) + (o.status === "sold_out" ? 1 : 0);
  const priced = offers.map(o => ({ ...o, conv: offerPrice(o, currency, rates) }))
    .sort((a, b) => rank(a) - rank(b) || (a.conv ?? Infinity) - (b.conv ?? Infinity));
  const best = priced.find(o => !o.single && o.status !== "sold_out" && o.conv != null);
  return (
    <div className="dialog__section">
      <div className="panel__title">Where to buy</div>
      <table className="table offers">
        <tbody>
          {priced.map(o => (
            <tr key={o.source} className={o.status === "sold_out" || o.single ? "offers__out" : undefined}>
              <td>
                {vendorOf(o.source)?.name || o.source}
                {o === best && <span className="badge badge--sm badge--cyan offers__best">Lowest</span>}
              </td>
              <td className="num">
                {o.conv == null ? "—" : `${o.currency === currency ? "" : "≈ "}${fmtMoney(o.conv, currency)}`}
                {o.currency !== currency && <span className="offers__orig">{fmtMoney(o.price, o.currency)}</span>}
              </td>
              <td className="offers__status">{o.single ? "Single box" : STATUS_LABELS[o.status] || ""}</td>
              <td className="num">{o.url && <a href={o.url} target="_blank" rel="noopener noreferrer">Visit ↗</a>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="offers__note muted">
        Checked daily; prices exclude shipping.
        {offers.some(o => o.source === "mfl") && " MyFigureList shows the lowest price its shops list."}
        {offers.some(o => o.single) && " A single-box price is for one random blind box, not the full set, so it isn't counted as the lowest."}
      </p>
    </div>
  );
}

function FilterSection({ title, children, defaultOpen = true }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <section className="filter">
      <button className="filter__head label" onClick={() => setOpen(o => !o)} aria-expanded={open}>
        {title}
        <span aria-hidden="true">{open ? "−" : "+"}</span>
      </button>
      {open && children}
    </section>
  );
}

// Long lists show the biggest `limit` entries (plus anything selected) until expanded.
function ChipFilter({ entries, selected, onToggle, limit = Infinity }) {
  const [all, setAll] = useState(false);
  const shown = all ? entries : entries.filter(([v], i) => i < limit || selected.includes(v));
  return (
    <div className="filter__chips">
      {shown.map(([value, count]) => (
        <button key={value} className="chip" aria-pressed={selected.includes(value)} onClick={() => onToggle(value)}>
          {value}<span className="chip__count">{count}</span>
        </button>
      ))}
      {entries.length > limit && (
        <button className="chip chip--more" onClick={() => setAll(a => !a)}>
          {all ? "Show fewer" : `+${entries.length - shown.length} more`}
        </button>
      )}
    </div>
  );
}

// Footer: where the data comes from, collapsed so shoppers aren't greeted by a data table.
function VendorsPanel({ figures, meta }) {
  const counts = Object.fromEntries(countBy(figures, f => f.source));
  return (
    <details className="panel about">
      <summary className="about__summary">
        <span className="label">About this archive</span>
        <span className="muted">Collected daily from {VENDORS.length} shops and databases</span>
      </summary>
      <p className="about__text">
        Prices and links come from the shops below and are refreshed every morning.
        Click any figure to see where it's sold.
      </p>
      <table className="table vendors__table">
        <thead>
          <tr><th>Source</th><th className="num">Figures</th><th>Prices in</th><th className="vendors__note">Notes</th></tr>
        </thead>
        <tbody>
          {VENDORS.map(v => (
            <tr key={v.id}>
              <td className="vendors__name">
                <a href={v.url} target="_blank" rel="noopener noreferrer">{v.name}</a>
                <span>{v.site}</span>
              </td>
              <td className="num">{(counts[v.id] || 0).toLocaleString()}</td>
              <td>{v.currency}</td>
              <td className="vendors__note">{v.note}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="vendors__foot">
        Checked every day at <span className="mono-sm">03:00 SGT</span>
        {meta?.last_updated && <> · last run <span className="mono-sm">{new Date(meta.last_updated).toLocaleString("en-SG", { dateStyle: "medium", timeStyle: "short", hour12: false })}</span></>}
        {" · "}<a href={SCRAPE_WORKFLOW_URL} target="_blank" rel="noopener noreferrer">Update log ↗</a>
      </p>
    </details>
  );
}

// Browse shortcuts shown above the results while no filter is set: the biggest
// categories and themes with their counts, plus quick picks.
function Item({ label, count, onClick, sub }) {
  return (
    <li>
      <button className="explore__item" onClick={onClick}>
        <span className="explore__label">{label}{sub && <span className="explore__sub">{sub}</span>}</span>
        {count != null && <span className="chip__count">{count.toLocaleString()}</span>}
      </button>
    </li>
  );
}

function ExplorePanel({ types, themes, upcomingCount, announcedCount, latestNew, onType, onTheme, onPick, onHide }) {
  return (
    <section className="panel explore" aria-labelledby="explore-title">
      <h2 id="explore-title" className="panel__title">
        Explore
        <button className="btn btn--sm btn--ghost" onClick={onHide}>Hide</button>
      </h2>
      <div className="explore__cols">
        <div>
          <div className="label explore__head">By category</div>
          <ul>{types.map(([t, n]) => <Item key={t} label={t} count={n} onClick={() => onType(t)} />)}</ul>
        </div>
        <div>
          <div className="label explore__head">By theme</div>
          <ul>{themes.map(([t, n]) => <Item key={t} label={t} count={n} onClick={() => onTheme(t)} />)}</ul>
        </div>
        <div>
          <div className="label explore__head">Browse</div>
          <ul>
            {latestNew && (
              <Item label="Just added" sub={`Latest scrape, ${dayLabel(latestNew.date)}`} count={latestNew.figs.length} onClick={() => onPick("updates")} />
            )}
            {announcedCount > 0 && (
              <Item label="Just announced" sub="Not at retailers yet" count={announcedCount} onClick={() => onPick("announced")} />
            )}
            <Item label="Release calendar" sub="Upcoming, by month" count={upcomingCount} onClick={() => onPick("calendar")} />
            <Item label="Newest" sub="Latest releases first" onClick={() => onPick("newest")} />
            <Item label="Cheapest first" sub="Price low to high" onClick={() => onPick("cheapest")} />
            <Item label="Under S$50" sub="Prizes, minis, plushes" onClick={() => onPick("under50")} />
          </ul>
        </div>
      </div>
    </section>
  );
}

// What's new: the figures each daily scrape added, newest day first. Ids a later run
// dropped (goods the classifier now rejects) are left out. The latest days start open.
const UPDATES_OPEN_DAYS = 3;
const UPDATES_PAGE = 24;

function UpdatesView({ days, onOpen }) {
  const [shown, setShown] = useState(() =>
    Object.fromEntries(days.slice(0, UPDATES_OPEN_DAYS).map(d => [d.date, UPDATES_PAGE])));
  const total = days.reduce((n, d) => n + d.figs.length, 0);
  const toggle = date => setShown(s => ({ ...s, [date]: s[date] ? 0 : UPDATES_PAGE }));
  return (
    <>
      <div className="resultline">
        <span>
          <strong className="mono">{total.toLocaleString()}</strong> figures added over the
          last <span className="mono">{days.length}</span> scrape days. Filters don't apply here.
        </span>
      </div>
      <div className="calendar">
        {days.map(d => {
          const n = shown[d.date] || 0;
          const bySource = countBy(d.figs, f => f.source);
          return (
            <section key={d.date} className="calendar__month" aria-label={dayLabel(d.date)}>
              <h3 className="calendar__head">
                <button className="updates__toggle" aria-expanded={n > 0} onClick={() => toggle(d.date)}>
                  <span aria-hidden="true">{n > 0 ? "−" : "+"}</span>
                  <span>{dayLabel(d.date)}</span>
                  <span className="chip__count">{d.figs.length.toLocaleString()}</span>
                </button>
                <span className="updates__sources">
                  {bySource.map(([src, c]) => `${vendorOf(src)?.name || src} ${c}`).join(" · ")}
                </span>
              </h3>
              {n > 0 && (
                <>
                  <div className="grid">
                    {d.figs.slice(0, n).map(fig => <FigureCard key={fig.id} fig={fig} onOpen={onOpen} />)}
                  </div>
                  {d.figs.length > n && (
                    <button className="btn btn--sm updates__more"
                      onClick={() => setShown(s => ({ ...s, [d.date]: d.figs.length }))}>
                      Show all {d.figs.length.toLocaleString()}
                    </button>
                  )}
                </>
              )}
            </section>
          );
        })}
      </div>
    </>
  );
}

function readPref(key, fallback) {
  try { return localStorage.getItem(key) ?? fallback; } catch { return fallback; }
}
function writePref(key, value) {
  try { localStorage.setItem(key, value); } catch { /* storage blocked: keep in memory only */ }
}

/* ──────────────────────────────────────────────────────────────────────
   MAIN APP
────────────────────────────────────────────────────────────────────── */

export default function MikuFigureArchive() {
  const [figures, setFigures]     = useState([]);
  const [meta, setMeta]           = useState(null);
  const [news, setNews]           = useState([]);
  const [updates, setUpdates]     = useState([]);
  const [rates, setRates]         = useState(FALLBACK_RATES);
  const [currency, setCurrencyState] = useState(() => {
    const saved = readPref("currency", DEFAULT_CURRENCY);
    return CURRENCIES[saved] ? saved : DEFAULT_CURRENCY;
  });
  const [loading, setLoading]     = useState(true);
  const [usingDemo, setUsingDemo] = useState(false);

  // Filters
  const [search, setSearch]                 = useState("");
  const [typeFilter, setTypeFilter]         = useState("All");
  const [eventFilters, setEventFilters]     = useState([]);
  const [illustratorFilters, setIllFilters] = useState([]);
  const [makerFilter, setMakerFilter]       = useState("All");
  const [yearFrom, setYearFrom]             = useState(YEAR_MIN);
  const [yearTo, setYearTo]                 = useState(YEAR_MAX);
  const [priceMax, setPriceMax]             = useState("");
  const [upcoming, setUpcoming]             = useState(false);
  const [sortBy, setSortBy]                 = useState("date-desc");
  const [viewMode, setViewMode]             = useState(() => window.location.hash === UPDATES_HASH ? "updates" : "grid");
  const [exploreOpen, setExploreOpen]       = useState(() => readPref("explore", "open") === "open");
  const [selected, setSelected]             = useState(null);
  const [filtersOpen, setFiltersOpen]       = useState(false);   // narrow screens only

  /* ── Load data ── */
  useEffect(() => {
    async function load() {
      try {
        const [figRes, metaRes, newsRes, ratesRes, offersRes, updatesRes] = await Promise.all([
          fetch(FIGURES_JSON_URL),
          fetch(META_JSON_URL).catch(() => null),
          fetch(NEWS_JSON_URL).catch(() => null),
          fetch(RATES_JSON_URL).catch(() => null),
          fetch(OFFERS_JSON_URL).catch(() => null),
          fetch(UPDATES_JSON_URL).catch(() => null),
        ]);
        const loaded = ratesRes?.ok ? (await ratesRes.json().catch(() => null))?.rates : null;
        if (loaded?.SGD && loaded?.USD && loaded?.JPY) setRates(loaded);
        if (!figRes.ok) throw new Error("figures.json not found");
        const offers = offersRes?.ok ? (await offersRes.json().catch(() => null)) || {} : {};
        setFigures(attachOffers(await figRes.json(), offers, loaded?.SGD ? loaded : FALLBACK_RATES));
        if (metaRes?.ok) setMeta(await metaRes.json());
        if (newsRes?.ok) setNews((await newsRes.json().catch(() => null))?.items || []);
        if (updatesRes?.ok) {
          const log = await updatesRes.json().catch(() => null);
          if (Array.isArray(log)) setUpdates(log);
        }
      } catch {
        // Fall back to demo data so the UI is always usable
        setFigures(DEMO_FIGURES);
        setUsingDemo(true);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  /* ── Filter options, built from the data ── */
  const allMakers  = useMemo(() => ["All", ...[...new Set(figures.map(f => f.manufacturer).filter(Boolean))].sort()], [figures]);
  const typeCounts = useMemo(() => Object.fromEntries(countBy(figures, f => f.type)), [figures]);
  const eventList  = useMemo(() => countBy(figures, f => f.events), [figures]);
  const illList    = useMemo(() => countBy(figures, f => f.illustrator), [figures]);
  const upcomingCount = useMemo(() => figures.filter(isUpcoming).length, [figures]);

  /* ── Filtered + sorted list ── */
  const filtered = useMemo(() => {
    let list = figures;
    const q = search.trim().toLowerCase();
    if (q) list = list.filter(f =>
      f.name.toLowerCase().includes(q) ||
      (f.manufacturer || "").toLowerCase().includes(q) ||
      f.tags?.some(t => t.toLowerCase().includes(q))
    );
    if (typeFilter !== "All") list = list.filter(f => f.type === typeFilter);
    if (makerFilter !== "All") list = list.filter(f => f.manufacturer === makerFilter);
    if (eventFilters.length)  list = list.filter(f => eventFilters.some(ev => f.events?.includes(ev)));
    if (illustratorFilters.length) list = list.filter(f => illustratorFilters.includes(f.illustrator));
    list = list.filter(f => !f.year || (f.year >= yearFrom && f.year <= yearTo));   // unknown year: never hide
    if (upcoming) list = list.filter(isUpcoming);
    if (priceMax !== "") {
      const max = parseInt(priceMax);
      list = list.filter(f => { const p = priceIn(f, "SGD", rates); return !p || p <= max; });
    }
    return sortFigures(list, sortBy, rates);
  }, [figures, search, typeFilter, makerFilter, eventFilters, illustratorFilters, yearFrom, yearTo, upcoming, priceMax, sortBy, rates]);

  const setCurrency = useCallback(cur => { setCurrencyState(cur); writePref("currency", cur); }, []);
  const money = useMemo(() => ({ currency, rates }), [currency, rates]);

  const months = useMemo(() => viewMode === "calendar" ? groupByMonth(filtered, sortBy === "date-asc") : [],
    [viewMode, filtered, sortBy]);

  const toggleEvent = useCallback(ev => setEventFilters(p => p.includes(ev) ? p.filter(x => x !== ev) : [...p, ev]), []);
  const toggleIll   = useCallback(il => setIllFilters(p => p.includes(il) ? p.filter(x => x !== il) : [...p, il]), []);

  const clearAll = useCallback(() => {
    setSearch(""); setTypeFilter("All"); setEventFilters([]); setIllFilters([]);
    setMakerFilter("All"); setYearFrom(YEAR_MIN); setYearTo(YEAR_MAX); setPriceMax(""); setUpcoming(false);
  }, []);

  const hasFilters = search || typeFilter !== "All" || eventFilters.length || illustratorFilters.length ||
    makerFilter !== "All" || yearFrom > YEAR_MIN || yearTo < YEAR_MAX || priceMax !== "" || upcoming;

  // Update log entries resolved to today's rows. A figure dropped and re-added later is
  // shown on its latest day only; days whose figures are all gone are dropped.
  const updateDays = useMemo(() => {
    const byId = new Map(figures.map(f => [f.id, f]));
    const seen = new Set();
    return [...updates].sort((a, b) => b.date.localeCompare(a.date))
      .map(e => ({ date: e.date, figs: e.added.filter(id => !seen.has(id) && seen.add(id)).map(id => byId.get(id)).filter(Boolean) }))
      .filter(d => d.figs.length);
  }, [figures, updates]);
  // The latest day's additions, when that day is the latest run's (for the header)
  const latestNew = updateDays[0] && meta?.last_updated && updateDays[0].date === sgDate(meta.last_updated)
    ? updateDays[0] : null;

  // Keep #new in the address bar while What's new is open, so the view can be linked
  useEffect(() => {
    const url = window.location.pathname + window.location.search;
    if (viewMode === "updates" && window.location.hash !== UPDATES_HASH) history.replaceState(null, "", url + UPDATES_HASH);
    if (viewMode !== "updates" && window.location.hash === UPDATES_HASH) history.replaceState(null, "", url);
  }, [viewMode]);
  useEffect(() => {
    const onHash = () => window.location.hash === UPDATES_HASH && setViewMode("updates");
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const setExplore = useCallback(open => { setExploreOpen(open); writePref("explore", open ? "open" : "hidden"); }, []);
  const explorePick = useCallback(pick => {
    if (pick === "calendar") { setUpcoming(true); setSortBy("date-asc"); setViewMode("calendar"); }
    if (pick === "announced") setViewMode("announced");
    if (pick === "updates")   setViewMode("updates");
    if (pick === "newest")   setSortBy("date-desc");
    if (pick === "cheapest") setSortBy("price-asc");
    if (pick === "under50")  { setPriceMax("50"); setSortBy("price-asc"); }
  }, []);
  const exploreTypes  = useMemo(() => TYPE_ORDER.filter(t => typeCounts[t]).map(t => [t, typeCounts[t]])
    .sort((a, b) => b[1] - a[1]).slice(0, 6), [typeCounts]);
  const exploreThemes = useMemo(() => eventList.slice(0, 6), [eventList]);

  /* ── LOADING STATE ── */
  if (loading) return (
    <div className="loading" role="status">
      <div className="loading__track"><div className="loading__fill signal" /></div>
      <div>Loading figure archive</div>
    </div>
  );

  /* ── MAIN RENDER ── */
  return (
    <MoneyContext.Provider value={money}>
      {/* ── HEADER ── */}
      <header className="app-head">
        <div className="app-head__inner">
          <div className="app-head__top">
            <div className="brand">
              <img src="/logo.png?v=2" alt="" className="brand__logo" />
              <div>
                <h1 className="brand__title">Miku Figures</h1>
                <div className="brand__sub">
                  {figures.length.toLocaleString()} Hatsune Miku figures, plushes and prizes
                  {meta?.last_updated && <> · {updateDays.length > 0 ? (
                    <a className="brand__link" href={UPDATES_HASH} onClick={e => { e.preventDefault(); setViewMode("updates"); }}>
                      updated {new Date(meta.last_updated).toLocaleDateString("en-SG", { dateStyle: "medium" })}
                      {latestNew && <>, <strong>{latestNew.figs.length} new</strong></>}
                    </a>
                  ) : <>updated {new Date(meta.last_updated).toLocaleDateString("en-SG", { dateStyle: "medium" })}</>}</>}
                </div>
              </div>
            </div>
            <div className="app-head__actions">
              <select className="input input--mono app-head__currency" value={currency}
                onChange={e => setCurrency(e.target.value)} aria-label="Currency"
                title="Prices are converted from each vendor's currency at the ECB daily rate">
                {Object.keys(CURRENCIES).filter(c => rates[c]).map(c => <option key={c} value={c}>{c}</option>)}
              </select>
              <ThemeToggle />
            </div>
          </div>

          {usingDemo && (
            <div className="alert alert--warning" role="status">
              <span className="alert__icon" aria-hidden="true">!</span>
              <div>
                <div className="alert__title">Showing sample figures</div>
                <div className="alert__body">The figure list couldn't be loaded. Try refreshing in a minute.</div>
              </div>
            </div>
          )}
        </div>
        <div className="hairline signal" />
      </header>

      {/* ── BODY ── */}
      <div className="layout">

        {/* ── SIDEBAR ── */}
        <aside id="filters" className={`sidebar${filtersOpen ? " sidebar--open" : ""}`} aria-label="Filters">
          {hasFilters && (
            <div className="filter">
              <button className="btn btn--sm" style={{ width: "100%" }} onClick={clearAll}>Clear filters</button>
            </div>
          )}

          <FilterSection title="Type">
            <div className="typelist">
              {["All", ...TYPE_ORDER].map(t => {
                const count = t === "All" ? figures.length : (typeCounts[t] || 0);
                return count > 0 ? (
                  <button key={t} aria-pressed={typeFilter === t} onClick={() => setTypeFilter(t)}>
                    <span>{t}</span><span className="chip__count">{count}</span>
                  </button>
                ) : null;
              })}
            </div>
          </FilterSection>

          {eventList.length > 0 && (
            <FilterSection title="Theme">
              <ChipFilter entries={eventList} selected={eventFilters} onToggle={toggleEvent} limit={10} />
            </FilterSection>
          )}

          <FilterSection title="Price">
            <div className="filter__chips">
              {PRICE_PRESETS.map(p => (
                <button key={p} className="chip" aria-pressed={priceMax === String(p)}
                  onClick={() => setPriceMax(priceMax === String(p) ? "" : String(p))}>Under S${p}</button>
              ))}
            </div>
          </FilterSection>

          <FilterSection title="Release">
            <div className="filter__chips">
              <button className="chip" aria-pressed={upcoming} onClick={() => setUpcoming(u => !u)}>
                Upcoming<span className="chip__count">{upcomingCount}</span>
              </button>
            </div>
            <div className="filter__range filter__extra">
              <input className="input input--mono" type="number" value={yearFrom} min={YEAR_MIN} max={yearTo}
                onChange={e => setYearFrom(+e.target.value)} aria-label="From year" />
              <span className="muted">to</span>
              <input className="input input--mono" type="number" value={yearTo} min={yearFrom} max={YEAR_MAX}
                onChange={e => setYearTo(+e.target.value)} aria-label="To year" />
            </div>
          </FilterSection>

          <FilterSection title="Maker">
            <select className="input" value={makerFilter} onChange={e => setMakerFilter(e.target.value)} aria-label="Maker">
              {allMakers.map(m => <option key={m} value={m}>{m === "All" ? "Any maker" : m}</option>)}
            </select>
          </FilterSection>

          {illList.length > 0 && (
            <FilterSection title="Artist" defaultOpen={illustratorFilters.length > 0}>
              <ChipFilter entries={illList} selected={illustratorFilters} onToggle={toggleIll} limit={8} />
            </FilterSection>
          )}
        </aside>

        {/* ── MAIN CONTENT ── */}
        <main className="content">
          <div className="toolbar">
            <div className="toolbar__search">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-hidden="true">
                <circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" />
              </svg>
              <input className="input input--lg" placeholder="Search figures, makers, tags" value={search}
                onChange={e => setSearch(e.target.value)} aria-label="Search" />
            </div>
            <button className="btn toolbar__filters" aria-expanded={filtersOpen} aria-controls="filters"
              onClick={() => setFiltersOpen(o => !o)}>
              {filtersOpen ? "Hide filters" : "Filters"}
            </button>
            <select className="input" value={sortBy} onChange={e => setSortBy(e.target.value)} aria-label="Sort">
              {SORT_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
            <div className="segmented" role="group" aria-label="View">
              {[["grid", "Grid"], ["list", "List"], ["calendar", "Calendar"], ...(news.length ? [["announced", "Announced"]] : []),
                ...(updateDays.length ? [["updates", "What's new"]] : [])]
                .map(([mode, label]) => (
                  <button key={mode} className="btn" aria-pressed={viewMode === mode} onClick={() => setViewMode(mode)}>{label}</button>
                ))}
            </div>
          </div>

          {viewMode === "updates" && updateDays.length ? (
            <UpdatesView days={updateDays} onOpen={setSelected} />
          ) : viewMode === "announced" ? (
            <>
              <div className="resultline">
                <span>
                  <strong className="mono">{news.length}</strong> upcoming figures announced but not at retailers yet,
                  from {Object.values(NEWS_SOURCES).map((s, i) => (
                    <span key={s.url}>{i ? " and " : ""}<a href={s.url} target="_blank" rel="noopener noreferrer">{s.name}</a></span>
                  ))}. Filters don't apply here.
                </span>
              </div>
              <div className="grid">
                {news.map(item => <AnnouncementCard key={item.id} item={item} />)}
              </div>
            </>
          ) : <>
          {!hasFilters && (exploreOpen ? (
            <ExplorePanel types={exploreTypes} themes={exploreThemes} upcomingCount={upcomingCount} announcedCount={news.length}
              latestNew={latestNew}
              onType={setTypeFilter} onTheme={toggleEvent} onPick={explorePick} onHide={() => setExplore(false)} />
          ) : (
            <button className="btn btn--sm btn--ghost explore__show" onClick={() => setExplore(true)}>Show explore</button>
          ))}

          <div className="resultline">
            <span><strong className="mono">{filtered.length}</strong> of <span className="mono">{figures.length}</span> figures</span>
            {upcoming && (
              <button className="chip" aria-pressed="true" onClick={() => setUpcoming(false)}>Upcoming ×</button>
            )}
            {eventFilters.map(tag => (
              <button key={tag} className="chip" aria-pressed="true" onClick={() => toggleEvent(tag)}>{tag} ×</button>
            ))}
            {illustratorFilters.map(tag => (
              <button key={tag} className="chip" aria-pressed="true" onClick={() => toggleIll(tag)}>{tag} ×</button>
            ))}
          </div>

          {filtered.length === 0 ? (
            <div className="empty">
              <div className="empty__title">No figures found</div>
              <div>Try fewer filters.</div>
            </div>
          ) : viewMode === "grid" ? (
            <div className="grid">
              {filtered.map(fig => <FigureCard key={fig.id} fig={fig} onOpen={setSelected} />)}
            </div>
          ) : viewMode === "calendar" ? (
            <div className="calendar">
              {months.map(([ym, figs]) => (
                <section key={ym || "unknown"} className="calendar__month" aria-label={monthLabel(ym)}>
                  <h3 className="calendar__head">
                    <span>{monthLabel(ym)}</span>
                    <span className="chip__count">{figs.length}</span>
                  </h3>
                  <div className="grid">
                    {figs.map(fig => <FigureCard key={fig.id} fig={fig} onOpen={setSelected} />)}
                  </div>
                </section>
              ))}
            </div>
          ) : (
            <div className="list">
              {filtered.map(fig => <FigureRow key={fig.id} fig={fig} onOpen={setSelected} />)}
            </div>
          )}
          </>}
        </main>
      </div>

      <footer className="app-foot">
        <VendorsPanel figures={figures} meta={meta} />
      </footer>

      {selected &&<DetailModal fig={selected} onClose={() => setSelected(null)} />}
    </MoneyContext.Provider>
  );
}

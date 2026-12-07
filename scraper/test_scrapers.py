"""Offline checks for the tagging, Latendo matching/parsing and Nin-Nin-Game rules.

Run from the scraper folder:  python -m unittest test_scrapers
"""

import unittest

import hlj_scraper as h
import latendo_scraper as L
import ninnin_scraper as N
import gsc_scraper as G
import mfl_scraper as M
import news_scraper as NS
import fx_rates as FX
import offers as O
import toycoin_scraper as TC
import solaris_scraper as SJ
import updates as U


def key(name, scale=None, typ=None):
    return L.match_key({"name": name, "scale": scale, "type": typ or h.classify(name, None)})


class Classifier(unittest.TestCase):
    NOT_MIKU = [
        "Hatsune Miku Series: Kagamine Rin Fuwapuchi Dodeka Jumbo Plush Toy",
        "Hatsune Miku Series Chibigurumi D: Luka",
        "1/7 Hatsune Miku -Project DIVA- F 2nd: Megurine Luka: Temptation Ver. PVC",
        "1/7 Hatsune Miku -Project DIVA- F 2nd: Kagamine Len Stylish Energy L Ver. PVC",
        "1/6 Hatsune Miku GT Project: Super Sonico Racing Ver. 2016 PVC",
        "Kagamine Len HappyKuji HappyKuji Hatsune Miku 2013 Summer ver. Nendoroid #341",
        "Asahina Mikuru 1/4 Bunny Ver.",
        "Shiino Mikuro 1/6 Nurse Ver.",
        "Love Live SNOW MIKU 2016 Stuffed Rin Hoshizora",
        "Nendoroid 2911 Hatsune Miku: Colorful Stage! Kohane Azusawa",
        "POP UP PARADE Kanade Yoisaki (HATSUNE MIKU: COLORFUL STAGE!)",
        "Hatsune Miku - Kaito Mochipiko Plush (3 designs available)",
        "Hatsune Miku BiCute Bunnies Figure Megurin Luka",
        "Hatsune Miku Face Hugging Pillow",
        "Hatsune Miku Relax Life Plush Eye Mask",
        "Hatsune Miku Squinty Eyes Plush Card Binder",
        "5th Hatsune Miku × GS Illustration Contest: KAITO (Chinese Style Ver.) - G.S.Collection (Limited + Bonus)",
        "Hatsune Miku: Sparkling Clear Card & Gum Vol.2 (18 Pack Box)",
        "Hatsune Miku GT Project 1/43: Good Smile Hatsune Miku AMG 2019 (Reissue)",
        "Vocaloid Hatsune Miku Itasha BMW Z4 2011 1/43 Racing 2011 Sepang Champion Ver.",
        "Hatsune Miku x Hokusai: Folding Fan - 36 Views of Mount Fuji Series (Fine Wind Clear Morning)",
        "Hatsune Miku x Koshu Inden: Kiss Lock Purse - Future",
        "The Broken SEKAI and the Miku Who Can't Sing: Lying Down Plush - Mafuyu Asahina",
        "Look Up: Hatsune Miku - Megurine Luka & KAITO (Limited + Bonus)",
        "Hatsune Miku: KAITO - Snow Miku 2026 Ver. Snowman Plush Mascot",
        "Hatsune Miku : Magical Mirai 2023 - Official Album (Limited Edition)",
        "Tamagotchi: Piapro Characters - Hatsune Miku (Cyber Miku Ver.)",
        "Hatsune Miku x CuteRody Pullback Cars - Luke Magurine Peach",
        "Mikudayo- Coin Bank",
        "2026 Nendoroid Miku Calender",                       # ToyCoin's spelling
        # MyFigureList names: another Vocaloid's section, Miku only in the lottery/franchise
        "Piapro Characters - Kagamine Rin - Furyu Kuji - Furyu Kuji Hatsune Miku Citrus Miku (B Prize) - Noodle Stopper Figure",
        "Piapro Characters - Kagamine Len - Furyu Kuji - Furyu Kuji Hatsune Miku Noodle Stopper Figure (C Prize) - Noodle Stopper Figure",
        "Vocaloid - Hachune Miku - Kagamine Len - HappyKuji - HappyKuji Hatsune Miku 2013 Summer ver. - Nendoroid (#341) - Family Mart 2013 ver.",
        "Aku no Monogatari - Hatsune Miku and Future Stars: Project Mirai - Kagamine Rin - Nendoroid (Unofficial) - Aku no Musume",
        "Mask Hook: Racing Miku 2022 Ver. 003",
        # "miku" inside another character's name
        "Shiranagi Mikumo - Tamago Girls Collection - PkW.K1 Kübelwagen Type 82 (Early Model) - 1/24",
        "Shiranagi Mikumo - Egg Girls Collection (No.47) - 1/12 - Swimming Costume",
        "Mikumo Guynemer Nendoroid Co-de",
        "Mikuma Kantai Collection -Kan Colle- \"Ceylon Tea Party\" SQ",
        "2nd Grade Class F Exhibitionism Club Suzu Mikuma - 1/3.5",
        "Creator's Collection - Mikura Miu - 1/4",
        "Nikukan Girl - Nikkan Shoujo Mikuri Mama - 1/6",
        "Kamikuse-chan - 1/6 - Roman Ver.",
        # Insight's original character, not the Vocaloid
        "Ura Koi Bunny Girl - Hatsujou Usagi Miku - 1/4",
        "Ura Koi Bunny Girl - Hatsujou Usagi Miku - 1/6",
    ]
    MIKU = [
        # MyFigureList duos keep their own Miku section
        "Vocaloid - Hatsune Miku - Yowane Haku - Hatsune Miku and Yowane Haku Change",
        "Vocaloid - Hatsune Miku - Kagamine Rin - SD, Himitsuna Kankei",
        "Look Up: Hatsune Miku - Hatsune Miku & MEIKO (Limited + Bonus)",
        # Mikumo is an illustrator's brand on genuine Miku figures: the second "Miku" counts
        "Mikumo #04 Romeo & Cinderella Miku Hatsune",
        "Mikumo Miku Hatsune Imagination Scene Figure #06 Yume Miru Kotori",
        "Hatsune Miku Miku No Hi Daikanshasai Hatsune Miku Live Party 2012 Mikupa",
        "Hatsune Miku: Chibi Sitting Plush Mascot - Mikuppy Ramune (SD Ver.) (Limited Edition)",
        "Piapro Characters Trading Minifigure Series MEIKO & Miku Hatsune",
        "Love Live SNOW MIKU 2016 Stuffed SNOW MIKU 2016",
        "1/7 HATSUNE MIKU: COLORFUL STAGE! Hatsune Miku: Rose Cage Ver.",
        "Nendoroid 2089 Project SEKAI Colorful Stage! feat. Hatsune Miku Hatsune Miku: Street SEKAI Ver.",
        "Nendoroid 2904 Colorful Stage! The Movie: A Miku Who Can't Sing Hatsune Miku: Unshuttered Sekai Ver.",
        "1/7 Hatsune Miku GT Project: Racing Miku 2025 Ver.",
        "Nendoroid Mikudayo",
        "Hatsune Miku Play Plush Hatsune Miku",
        "Hatsune Miku MIKU WITH YOU 2018 Ver.",
        "Hatsune Miku x Cinnamoroll Chibi Figure",
        "MC-22 Hatsune Miku x Cinnamoroll: Fluffy M Size 3E Hatsune Miku (Scarf)",
        "Hatsune Miku Sweet Intertwining Magnetic Lay Down Plush Hatsune Miku",
        "The Broken SEKAI and the Miku Who Can't Sing: Lying Down Plush - Hatsune Miku in a World with No One",
        "Look Up: Hatsune Miku - Hatsune Miku & MEIKO (Limited + Bonus)",
        "Nendoroid 3145: Hatsune Miku - Katsushika Hokusai Collaboration Ver.",
        "Snow Miku: Fuwa Kororin M Size G - Snow Miku (2016 Ver.)",
    ]

    def test_other_characters_dropped(self):
        for name in self.NOT_MIKU:
            self.assertIsNone(h.classify(name, None), name)

    def test_miku_kept(self):
        for name in self.MIKU:
            self.assertIsNotNone(h.classify(name, None), name)


class SavedData(unittest.TestCase):
    """Guard on the committed catalogue: every saved row must pass today's classifier.
    A scrape drops rejected rows itself, so this only fails when someone hand-edits
    figures.json or a classifier change is committed without re-running the scrape."""

    def test_every_saved_row_passes_classifier(self):
        path = h.FIGURES_FILE
        if not path.exists():
            self.skipTest("no figures.json")
        import json
        bad = [f"{f.get('source')} {f.get('id')} {f.get('name')}"
               for f in json.loads(path.read_text(encoding="utf-8"))
               if h.classify(f.get("name", ""), f.get("manufacturer")) is None]
        self.assertEqual(bad, [], "saved rows the classifier rejects")


class Tagging(unittest.TestCase):
    def test_illustrator_word_bounded(self):
        self.assertIsNone(h.extract_illustrator("Hatsune Miku Wonderland Figure Cinderella"))
        self.assertIsNone(h.extract_illustrator("Nendoroid Hatsune Miku: Cantarella Ver."))
        self.assertEqual(h.extract_illustrator("Hatsune Miku Luminasta 16th Anniversary KEI Ver."), "KEI")
        self.assertEqual(h.extract_illustrator("1/4 PRISMA WING Hatsune Miku Art by neco Statue"), "neco")

    def test_events(self):
        self.assertIn("Sakura Miku", h.extract_events("POP UP PARADE Sakura Miku: Hanami Outfit Ver."))
        self.assertIn("Project SEKAI", h.extract_events("Nendoroid Hatsune Miku (Colorful Stage! The Movie)"))

    def test_retag_dedupes_tags(self):
        row = {"name": "Snow Miku 2024 Nendoroid", "type": "Nendoroid",
               "manufacturer": "Good Smile Company", "series": None,
               "tags": ["Nendoroid", "Snow Miku", "Snow Miku", "Good Smile Company"]}
        h.retag(row)
        self.assertEqual(row["tags"], ["Nendoroid", "Snow Miku", "Good Smile Company"])


class Matching(unittest.TestCase):
    def same(self, a, b):
        return L.same_figure(a, b)

    def test_same_product_across_retailers(self):
        self.assertTrue(self.same(key("Character Vocal Series 01 Hatsune Miku feat. Yoneyama Mai"),
                                  key("1/7 Hatsune Miku feat. Yoneyama Mai (Character Vocal Series 01: Hatsune Miku)", "1/7")))
        self.assertTrue(self.same(key("Nendoroid 1309 Character Vocal Series 01 Hatsune Miku V4X (Re-issue)"),
                                  key("Nendoroid Hatsune Miku V4X (Rerelease)")))
        self.assertTrue(self.same(key("Hatsune Miku GT Project Racing Miku 2025Ver."),
                                  key("1/7 Hatsune Miku GT Project: Racing Miku 2025 Ver.", "1/7")))

    def test_variants_and_series_differ(self):
        self.assertFalse(self.same(key("MC-06 Hatsune Miku x Cinnamoroll Potekoro Mascot (M Size) A Hatsune Miku"),
                                   key("Hatsune Miku x Cinnamoroll: MC-06 Potekoro Mascot Msize B: Hatsune Miku")))
        self.assertFalse(self.same(key("Blind Box Racing Miku All Stars Figure Collection Vol. 2"),
                                   key("Hatsune Miku Blind Box Series: Snow Miku All Stars Figure Collection Vol. 2")))
        self.assertFalse(self.same(key("Racing Miku 2023 Ver."), key("Racing Miku 2024 Ver.")))

    def test_catalogue_number_and_form_decide(self):
        self.assertFalse(self.same(
            key("Nendoroid 2193 Project SEKAI Colorful Stage! feat. Hatsune Miku - Hatsune Miku School SEKAI Ver."),
            key("Nendoroid 2089 Project SEKAI Colorful Stage! feat. Hatsune Miku - Hatsune Miku Street SEKAI Ver.")))
        self.assertTrue(self.same(
            key("Nendoroid 2193 Project SEKAI Colorful Stage! feat. Hatsune Miku - Hatsune Miku School SEKAI Ver."),
            key("Hatsune Miku Nendoroid #2193 School SEKAI Ver.")))
        self.assertFalse(self.same(
            key("Nendoroid Doll SEGA feat. HATSUNE MIKU Project Hatsune Miku: Infinity Ver."),
            key("Nendoroid Doll Outfit Set SEGA feat. HATSUNE MIKU Project Hatsune Miku: Infinity Ver.")))

    def test_product_lines_differ(self):
        self.assertFalse(self.same(key("Character Vocal Series 01 Hatsune Miku Happy 16th Birthday Ver.", typ="Other"),
                                   key("Nendoroid Hatsune Miku: Happy 16th Birthday Ver. (Rerelease)")))


PAGE = """
<meta property="og:title" content="(PO) Character Vocal Series 01 Hatsune Miku: Music &amp; Fire Works Ver."/>
<meta property="og:image" content="https://www.latendo.com/web/image/product.template/454351/image_1024"/>
<p class="mb-1">Series: <span>Hatsune Miku</span></p>
<p class="mb-1">Brand: <span>Good Smile Company</span></p>
<p class="mb-1">Category: <span>Complete Figure</span></p>
<p class="mb-1">Size: <span>1/7 (230mm)</span></p>
<p class="mb-1">Release Date: <span>2027-09-30</span></p>
<span itemprop="price" style="display:none;">273.6</span>
<span itemprop="priceCurrency" style="display:none;">SGD</span>
"""


class LatendoPage(unittest.TestCase):
    def test_parse_figure(self):
        row = L.parse_product(PAGE, "po-character-vocal-series-01-hatsune-miku-music-fire-works-ver-454351")
        self.assertEqual(row["id"], "LT454351")
        self.assertEqual(row["name"], "Character Vocal Series 01 Hatsune Miku: Music & Fire Works Ver.")
        self.assertEqual((row["type"], row["scale"], row["dimensions"]), ("Scale", "1/7", "230mm"))
        self.assertEqual((row["release_date"], row["year"], row["price_sgd"]), ("2027-09", 2027, 273.6))

    def test_goods_and_other_franchises_skipped(self):
        self.assertIsNone(L.parse_product(PAGE.replace("Complete Figure", "Accessories"), "x-miku-1"))
        other = PAGE.replace("Series: <span>Hatsune Miku", "Series: <span>The Idolmaster") \
                    .replace("Character Vocal Series 01 Hatsune Miku", "Miku Maekawa")
        self.assertIsNone(L.parse_product(other, "x-miku-1"))

    def test_slug_prefilter(self):
        self.assertIsNone(h.classify(L.slug_name("po-hatsune-miku-plushie-reusable-bag-182204"), None))
        self.assertIsNotNone(h.classify(L.slug_name("nendoroid-1777-hatsune-miku-maneki-miku-ver-346915"), None))


ROBOTS = """
User-agent: *
Content-Signal: ai-train=no, search=yes, ai-input=yes
Disallow: /*?p=
Disallow: /*manufacturers*
Disallow: /*search_query=
Disallow: /*n=
Disallow: /*controller=search
Allow: *.js*
Sitemap: https://www.nin-nin-game.com/1_index_sitemap.xml
"""

# Trimmed from real product pages (2026-11-17)
NG_PAGE = """
<script type="application/ld+json">
    {
        "@context": "https://schema.org/",
        "@type": "Product",
        "name": "Nendoroid 3145: Hatsune Miku - Katsushika Hokusai Collaboration Ver. [Good Smile Company]",
        "image": ["https://media1.nin-nin-game.com/838178-large_default/nendoroid-3145.jpg"],
        "sku": "4570232593367",
        "gtin13": "4570232593367",
        "brand": {"@type": "Brand", "name": "Good Smile Company"},
        "offers": {"@type": "Offer", "priceCurrency": "USD", "price": "48.24"}
    }
</script>
<div class="rte product-page-tab" id="idTab1"><div class="product-page-attributes"><div class="product-page-attributes-item"><span>Brand/Manufacturer:</span> <a href="#">Good Smile Company</a></div><div class="product-page-attributes-item feature-item"> <span class="feature-title">Series:</span> <a href="#">Hatsune Miku</a></div></div><p><span style="font-size: 10pt;"><strong>Japanese Original Edition,&nbsp;<strong><strong>Nendoroid Figure</strong></strong></strong></span></p><div class="b-text-group"><p><span dir="auto">From the "<strong>Katsushika Hokusai x Hatsune Miku</strong>" project comes a <strong>Nendoroid</strong> of <strong>Hatsune Miku</strong> featuring a collaboration design by illustrator Rella! Includes:</span></p><p>・Interchangeable face parts.<br />・Optional parts include a "brush" and more.</p></div><p><strong><span style="font-size: 10pt;"><span style="text-decoration-line: underline;">Details</span>:</span></strong></p><p><span style="font-size: 10pt;"><strong>Maker:&nbsp;</strong>Good Smile Company</span><br /><span style="font-size: 10pt;"><strong>Material:&nbsp;</strong>PVC, ABS</span><br /><span style="font-size: 10pt;"><strong>Size</strong>: ~ (H) 10.0 cm</span><br /><span style="font-size: 10pt;"><strong>Release Date:&nbsp;</strong>2027/04</span></p><div id="product_reference"> <strong>Reference: </strong> <span class="editable">4570232593367</span></div>
"""

NG_USED = """
<script type="application/ld+json">
 { "@context": "https://schema.org/", "@type": "Product", "name": "Premium Chokonose Figure - Hatsune Miku x Cinnamoroll (Osumashi Ver.) (2nd Hand) [SEGA]", "image": [ "https://media2.nin-nin-game.com/484793-large_default/x.jpg" ], "gtin13": "4582733434322", "brand": { "@type": "Brand", "name": "Sega" }, "offers": { "@type": "Offer", "priceCurrency": "USD", "price": "25.18" } }
</script>
<div class="rte product-page-tab" id="idTab1"><div class="product-page-attributes"><div class="product-page-attributes-item"><span>Brand/Manufacturer:</span> <a href="#">Sega</a></div><div class="product-page-attributes-item feature-item"> <span class="feature-title">Series:</span> <a href="#" style="margin-right: 6px;">Hatsune Miku</a> <a href="#">Vocaloid</a></div></div><p><span style="color: #000000; font-size: 10pt;"><strong>Japanese Original Edition, 2nd hand SEGA Prize Figure</strong></span></p><p>This delightful <strong>Chokonose figure</strong> features the beloved <strong>Hatsune Miku</strong> holding the adorable <strong>Cinnamoroll</strong> in her arms.</p><p><span style="text-decoration: underline; color: #000000; font-size: 10pt;"><strong>Details:</strong></span></p><p><span style="color: #000000; font-size: 10pt;"><strong>Maker:&nbsp;</strong>SEGA</span><br /><span style="color: #000000; font-size: 10pt;"><strong>Material:&nbsp;</strong>PVC / ABS</span><br /><span style="color: #000000; font-size: 10pt;"><strong>Size:&nbsp;</strong>~ 14 cm<strong><br /></strong><strong>Release Date:&nbsp;</strong>2024/11</span></p><div id="product_reference"> <strong>Reference: </strong> <span class="editable">4582733434322</span></div>
"""


class NinNinGame(unittest.TestCase):
    def test_robots_wildcards(self):
        rules = N.robots_rules(ROBOTS)
        base = "https://www.nin-nin-game.com"
        self.assertFalse(N.robots_allows(base + "/en/search?search_query=hatsune+miku", rules))
        self.assertFalse(N.robots_allows(base + "/en/nendoroid?p=2", rules))
        self.assertTrue(N.robots_allows(base + "/en/nendoroid/259088-nendoroid-3145-hatsune-miku-.html", rules))
        self.assertTrue(N.robots_allows(base + "/1_en_0_sitemap.xml", rules))

    def test_parse_new_figure(self):
        row = N.parse_product(NG_PAGE, "nendoroid", "259088", "nendoroid-3145-hatsune-miku")
        self.assertEqual(row["id"], "NG259088")
        self.assertEqual(row["name"], "Nendoroid 3145: Hatsune Miku - Katsushika Hokusai Collaboration Ver.")
        self.assertEqual((row["type"], row["manufacturer"], row["series"]),
                         ("Nendoroid", "Good Smile Company", "Hatsune Miku"))
        self.assertEqual((row["barcode"], row["price_usd"]), ("4570232593367", 48.24))
        self.assertEqual((row["release_date"], row["year"]), ("2027-04", 2027))
        self.assertEqual((row["dimensions"], row["material"]), ("(H) 10.0 cm", "PVC, ABS"))
        self.assertIn("Katsushika Hokusai", row["description"])
        self.assertNotIn("Japanese Original Edition", row["description"])
        self.assertFalse(N.is_used(row))

    def test_parse_second_hand_prize(self):
        row = N.parse_product(NG_USED, "hatsune-miku", "156114",
                              "premium-chokonose-figure-hatsune-miku-x-cinnamoroll-osumashi-ver-2nd-hand-sega-")
        self.assertEqual(row["name"], "Premium Chokonose Figure - Hatsune Miku x Cinnamoroll (Osumashi Ver.)")
        self.assertEqual((row["type"], row["release_date"], row["dimensions"]), ("Prize", "2024-11", "14 cm"))
        self.assertEqual(row["series"], "Hatsune Miku, Vocaloid")
        self.assertTrue(N.is_used(row))

    def test_other_franchise_skipped(self):
        other = NG_USED.replace('6px;">Hatsune Miku</a> <a href="#">Vocaloid', '6px;">The Quintessential Quintuplets') \
                       .replace("Hatsune Miku x Cinnamoroll", "Miku Nakano")
        self.assertIsNone(N.parse_product(other, "the-quintessential-quintuplets", "1", "miku-nakano"))

    def test_url_prefilter(self):
        self.assertFalse(N.wanted("acrylic-stands", "hatsune-miku-x-rascal-2026-hatsune-miku-acrylic-stand-caravan-"))
        self.assertFalse(N.wanted("hatsune-miku", "hatsune-miku-face-towel-racing-miku-2025-caravan-"))
        self.assertFalse(N.wanted("other-goods", "hatsune-miku-spring-miku-full-graphic-t-shirt-white-xl-goods-"))
        self.assertFalse(N.wanted("plamatea", "hatsune-miku-plamatea-plastic-model-good-smile-company-"))
        self.assertFalse(N.wanted("the-quintessential-quintuplets",
                                  "luminasta-the-quintessential-quintuplets-miku-nakano-2nd-hand-sega-"))
        self.assertTrue(N.wanted("nendoroid", "nendoroid-3145-hatsune-miku-katsushika-hokusai-collaboration-ver-good-smile-company-"))
        self.assertTrue(N.wanted("hatsune-miku", "vocaloid-series-hatsune-miku-miku-hatsune-mebae-ver-max-factory-en"))


# Trimmed from goodsmile.com/en/product/2903 (2026-11-20)
GS_PAGE = """
<script type="application/ld+json">
{ "@context": "https://schema.org", "@type": "Product", "productID": "2903",
  "name": "Rerelease [Nendoroid Hatsune Miku: &quot;Harvest Moon&quot; Ver.]", "brand": "Good Smile Company",
  "category": "Nendoroid", "image": "/gsc-webrevo-sdk-storage-prd/product/image/2903/x.jpg" }
</script>
<dl>
<dt class="b-outline-table__term"> <h3 class="c-title c-title--level6">Series</h3> </dt>
<dd class="b-outline-table__desc"> <p class="c-text-body">Character Vocal Series 01: Hatsune Miku</p> </dd>
<dt class="b-outline-table__term"> <h3 class="c-title c-title--level6">Specifications</h3> </dt>
<dd class="b-outline-table__desc"> <p class="c-text-body">Painted ABS&amp;PVC non-scale articulated figure with stand included. Approximately 100mm in height.</p> </dd>
<dt class="b-outline-table__term"> <h3 class="c-title c-title--level6">Related Information</h3> </dt>
<dd class="b-outline-table__desc"> <p class="c-text-body">[Available: 11/2015][Rerelease:10/2024]</p> </dd>
</dl>
<script>
let variants = [{"id":310,"label":"Rerelease","name":"Nendoroid Hatsune Miku: Harvest Moon Ver.","price":"\\uffe57,500","releaseDate":"2024-10-01T15:00:00.000000Z","type":"resale","work":"Character Vocal Series 01: Hatsune Miku","spec":"Painted ABS\\u0026PVC non-scale articulated figure with stand included. Approximately 100mm in height.","manufacturer":"Good Smile Company","categories":["Nendoroid"],"parentProductCode":"2903R1","jan":"4580590199996","retailPriceInTax":7500},{"id":5128,"label":"","name":"Nendoroid Hatsune Miku: Harvest Moon Ver.","releaseDate":"2015-11-30T15:00:00.000000Z","type":"normal","work":"Character Vocal Series 01: Hatsune Miku","spec":"Painted ABS\\u0026PVC non-scale articulated figure with stand included. Approximately 100mm in height.","manufacturer":"Good Smile Company","categories":["Nendoroid"],"parentProductCode":2903,"jan":"4580416940627","retailPriceInTax":4630}]; let variantSelect = null;
</script>
"""


# Trimmed from goodsmile.com/en/product/872 (discontinued: no variants, no release date)
GS_OLD = """
<script>dataLayer.push({"event":"view_item","ecommerce":{"currency":"JPY","items":[{"item_id":"872","item_name":"Racing Miku 2010","item_brand":"GOODSMILE RACING","price":8172,"item_category":"Figure","item_category2":"Scale Figure","item_category3":"1\\/8th Scale"}],"value":8172}});</script>
<script type="application/ld+json">
{ "@context": "https://schema.org", "@type": "Product", "productID": "872", "name": "Racing Miku 2010",
  "image": "/gsc-webrevo-sdk-storage-prd/product/image/product/20101129/3030/12142/large/cb6b.jpg",
  "gtin": "4560392859113" }
</script>
<dt class="b-outline-table__term"> <h3 class="c-title c-title--level6">Series</h3> </dt>
<dd class="b-outline-table__desc"> <p class="c-text-body">Racing Miku</p> </dd>
<dt class="b-outline-table__term"> <h3 class="c-title c-title--level6">Specifications</h3> </dt>
<dd class="b-outline-table__desc"> <p class="c-text-body">Painted PVC 1/8th figure, approximately 200mm in height (including stand)</p> </dd>
<script>let variantItems = []; let variantSelectElement = document.querySelector("select");</script>
"""


def _mfl_page(product, character=("Miku Hatsune", "13/Miku-Hatsune"), title="Vocaloid - Hatsune Miku – Taito | MyFigureList"):
    import json as _j
    crumbs = [{"@type": "ListItem", "position": 1, "name": "Home", "item": "https://myfigurelist.com/"},
              {"@type": "ListItem", "position": 2, "name": "VOCALOID", "item": "https://myfigurelist.com/series/35/VOCALOID"}]
    if character:
        crumbs.append({"@type": "ListItem", "position": 3, "name": character[0],
                       "item": "https://myfigurelist.com/character/" + character[1]})
    crumbs.append({"@type": "ListItem", "position": len(crumbs) + 1, "name": "x", "item": "https://myfigurelist.com/figure/1/x"})
    blocks = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs}]
    if product:
        blocks.insert(0, dict({"@context": "https://schema.org", "@type": "Product"}, **product))
    scripts = "".join(f'<script type="application/ld+json">{_j.dumps(b)}</script>' for b in blocks)
    return (f'<html><head><title>{title}</title>'
            '<meta property="og:image" content="https://cdn.myfigurelist.com/figure-images/og.jpg">'
            f'{scripts}</head><body></body></html>')


MFL_PRODUCT = {
    "name": "Character Vocal Series 01. Hatsune Miku Love is War ver. (Regular Edition) 1/8 Complete Figure",
    "url": "https://myfigurelist.com/figure/7065/Character-Vocal-Series-01-Hatsune-Miku-Love-is-War",
    "image": ["https://cdn.myfigurelist.com/figure-images/a.jpg", "https://cdn.myfigurelist.com/figure-images/b.jpg"],
    "description": "From the popular song 'Love is War,' comes a stunning figure.",
    "brand": {"@type": "Brand", "name": "Good Smile Company"},
    "sku": "7065", "productID": "mfl:7065", "category": "Scale Figure", "material": ["PVC"],
    "height": {"@type": "QuantitativeValue", "value": 28, "unitCode": "CMT"},
    "additionalProperty": [{"@type": "PropertyValue", "name": "Sculptor", "value": "Sakurako Iwanaga"},
                           {"@type": "PropertyValue", "name": "Scale", "value": "1/8"}],
    "gtin13": "4582191965673", "releaseDate": "2012-01-01",
    "offers": {"@type": "AggregateOffer", "lowPrice": 6700, "highPrice": 24538, "priceCurrency": "JPY", "offerCount": 5,
               "offers": [{"@type": "Offer", "price": 7543, "priceCurrency": "JPY"}]},
}


class GoodSmile(unittest.TestCase):
    def test_parse_discontinued_product(self):
        row = G.parse_product(GS_OLD, "872")
        self.assertEqual((row["name"], row["manufacturer"], row["series"]), ("Racing Miku 2010", "GOODSMILE RACING", "Racing Miku"))
        self.assertEqual((row["type"], row["scale"], row["dimensions"]), ("Scale", "1/8", "200mm"))
        self.assertEqual((row["barcode"], row["price_jpy"], row["release_date"]), ("4560392859113", 8172, None))
        self.assertIsNone(G.parse_product(GS_OLD.replace('"item_category2":"Scale Figure"', '"item_category2":"Cycle Wear"'), "872"))

    def test_parse_product(self):
        row = G.parse_product(GS_PAGE, "2903")
        self.assertEqual((row["id"], row["name"]), ("GS2903", "Nendoroid Hatsune Miku: Harvest Moon Ver."))
        self.assertEqual((row["type"], row["manufacturer"], row["series"]),
                         ("Nendoroid", "Good Smile Company", "Character Vocal Series 01: Hatsune Miku"))
        self.assertEqual((row["release_date"], row["year"], row["price_jpy"]), ("2015-11", 2015, 4630))
        self.assertEqual(row["barcode"], "4580416940627")
        self.assertEqual(set(row["jans"]), {"4580416940627", "4580590199996"})
        self.assertEqual((row["dimensions"], row["material"]), ("100mm", "ABS&PVC"))
        self.assertEqual(row["image_url"], "https://www.goodsmile.com/gsc-webrevo-sdk-storage-prd/product/image/2903/x.jpg")
        self.assertEqual(row["description"], "")

    def test_rerelease_jan_counts_as_duplicate(self):
        row = G.parse_product(GS_PAGE, "2903")
        others = N.Others([{"name": "Nendoroid Harvest Moon (Rerelease)", "barcode": "4580590199996",
                            "scale": None, "type": "Nendoroid"}])
        self.assertTrue(G.duplicate(row, others))
        self.assertFalse(G.duplicate(row, N.Others([])))

    def test_goods_and_kits_skipped(self):
        self.assertIsNone(G.parse_product(GS_PAGE.replace('"categories":["Nendoroid"]', '"categories":["Goods"]'), "2903"))
        self.assertIsNone(G.parse_product(GS_PAGE.replace("Nendoroid Hatsune Miku: Harvest Moon Ver.",
                                                          "PLAMATEA Hatsune Miku"), "2903"))


class MyFigureList(unittest.TestCase):
    def test_parse_figure(self):
        row = M.parse_product(_mfl_page(MFL_PRODUCT), "7065")
        self.assertEqual((row["id"], row["source"], row["manufacturer"]), ("MF7065", "mfl", "Good Smile Company"))
        self.assertEqual((row["type"], row["scale"], row["dimensions"], row["material"]), ("Scale", "1/8", "28cm", "PVC"))
        self.assertEqual((row["barcode"], row["price_jpy"], row["release_date"], row["year"]),
                         ("4582191965673", 6700, "2012-01", 2012))
        self.assertEqual((row["series"], row["image_url"]), ("VOCALOID", "https://cdn.myfigurelist.com/figure-images/a.jpg"))
        self.assertEqual(row["detail_url"], MFL_PRODUCT["url"])
        self.assertEqual(row["description"], "")

    def test_page_without_product_block(self):
        row = M.parse_product(_mfl_page(None, title="Vocaloid - Hatsune Miku - Noodle Stopper Figure – FuRyu | MyFigureList"), "120620")
        self.assertEqual((row["name"], row["manufacturer"], row["type"]),
                         ("Vocaloid - Hatsune Miku - Noodle Stopper Figure", "FuRyu", "Prize"))
        self.assertEqual((row["barcode"], row["price_jpy"], row["release_date"]), (None, None, None))
        self.assertEqual(row["image_url"], "https://cdn.myfigurelist.com/figure-images/og.jpg")

    def test_other_characters_skipped(self):
        sekai = dict(MFL_PRODUCT, name="Project Sekai: Colorful Stage! feat. Hatsune Miku - Tenma Tsukasa - SPM Figure")
        self.assertIsNone(M.parse_product(_mfl_page(sekai, character=("Tsukasa Tenma", "12343/Tsukasa-Tenma")), "1"))
        self.assertIsNone(M.parse_product(_mfl_page(dict(MFL_PRODUCT, name="Miku Swimsuit Ver. 1/7"),
                                                    character=("Miku Nakano", "99/Miku-Nakano")), "2"))
        # A wrong breadcrumb doesn't reject a name that clearly is Miku
        petite = dict(MFL_PRODUCT, name="Nendoroid Petite - Racing Miku Set 2011 Ver.")
        self.assertIsNotNone(M.parse_product(_mfl_page(petite, character=("Rin Kagamine", "7/Rin-Kagamine")), "5"))
        collab = dict(MFL_PRODUCT, name="Character Vocal Series 01 Hatsune Miku Snow Miku x Kuromi 1/7 Complete Figure")
        self.assertIsNotNone(M.parse_product(_mfl_page(collab, character=("Kuromi", "8/Kuromi")), "6"))
        # Another character in Miku's outfit
        sonico = dict(MFL_PRODUCT, name="SoniComi (Super Sonico) - Sonico - Hatsune Miku Costume ver")
        self.assertIsNone(M.parse_product(_mfl_page(sonico, character=("Sonico", "9/Sonico")), "7"))

    def test_goods_rejected(self):
        for name in ["Vocaloid - Hatsune Miku - USB",
                     "Kidou Senshi Gundam Seed Freedom - Piapro Characters - ZGMF/A-262B Strike Freedom Gundam Type II - Hatsune Miku"]:
            self.assertIsNone(M.parse_product(_mfl_page(dict(MFL_PRODUCT, name=name)), "9"), name)

    def test_maker_missing_from_title(self):
        row = M.parse_product(_mfl_page(None, title="Vocaloid - Hatsune Miku - 1/8 - Ver.4 | MyFigureList"), "8")
        self.assertEqual((row["name"], row["manufacturer"]), ("Vocaloid - Hatsune Miku - 1/8 - Ver.4", None))
        self.assertIsNotNone(M.parse_product(_mfl_page(dict(MFL_PRODUCT, name="Snow Miku 2026 Nendoroid"),
                                                       character=("Snow Miku", "50/Snow-Miku")), "3"))
        self.assertIsNotNone(M.parse_product(_mfl_page(MFL_PRODUCT, character=None), "4"))

    def test_slug_prefilter(self):
        self.assertTrue(M.wanted("Vocaloid-Hatsune-Miku-Nendoroid-1538-Symphony-5th-Anniversary-Ver"))
        self.assertFalse(M.wanted("Project-Sekai-Colorful-Stage!-feat-Hatsune-Miku-Tenma-Tsukasa-DesktopDecorate-Collections"))
        self.assertFalse(M.wanted("The-Quintessential-Quintuplets-SS-Miku-Nakano-Date-Style-Ver-1-6-Complete-Figure"))
        self.assertFalse(M.wanted("Suzumiya-Haruhi-no-Yuuutsu-Asahina-Mikuru"))

    def test_rerelease_jan_counts_as_duplicate(self):
        row = M.parse_product(_mfl_page(MFL_PRODUCT), "7065")
        others = M.OtherRows([{"name": "Nendoroid Harvest Moon", "barcode": "1111111111111",
                               "jans": ["1111111111111", "4582191965673"], "scale": None, "type": "Nendoroid"}])
        self.assertTrue(M.duplicate(row, others))
        self.assertFalse(M.duplicate(row, M.OtherRows([])))


PIAPRO_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<item><title>グッドスマイルカンパニーより「ねんどろいど 初音ミク 気まぐれメルシィVer.」が登場！</title>
 <link>https://blog.piapro.net/2026/11/as2611261.html</link><guid isPermaLink="false">https://blog.piapro.net/?p=101</guid>
 <pubDate>Thu, 26 Nov 2026 03:00:00 +0000</pubDate><category>グッズ</category><category>フィギュア</category>
 <content:encoded><![CDATA[<img src="https://s.w.org/images/core/emoji/x.png"><img src="https://blog.piapro.net/wp-content/a.jpg">
 <p>発売時期：2027年6月予定</p>]]></content:encoded></item>
<item><title>グッドスマイルカンパニーより「G.S.Collection KAITO チャイナスタイルVer.」が登場！</title>
 <link>https://blog.piapro.net/2026/10/k.html</link><guid>https://blog.piapro.net/?p=102</guid>
 <pubDate>Tue, 13 Oct 2026 03:00:00 +0000</pubDate><category>フィギュア</category>
 <content:encoded><![CDATA[<p>初音ミクシリーズより KAITO が登場。2027年9月頃発売</p>]]></content:encoded></item>
<item><title>グッドスマイルカンパニーより『モニタリング』のねんどろいどが登場！</title>
 <link>https://blog.piapro.net/2026/08/m.html</link><guid>https://blog.piapro.net/?p=103</guid>
 <pubDate>Wed, 19 Aug 2026 03:00:00 +0000</pubDate><category>フィギュア</category>
 <content:encoded><![CDATA[<p>ねんどろいど 初音ミク モニタリングVer. 2027年1月予定</p>]]></content:encoded></item>
<item><title>「フリューくじ 初音ミク」発売！</title>
 <link>https://blog.piapro.net/2026/11/f.html</link><guid>https://blog.piapro.net/?p=104</guid>
 <pubDate>Fri, 20 Nov 2026 03:00:00 +0000</pubDate><category>くじ</category>
 <content:encoded><![CDATA[<p>2026年11月28日発売</p>]]></content:encoded></item>
</channel></rss>"""

BSP_PAGE = """<div class="products_list">
<div class="products_item"><a href="/item/2784576/">
  <figure class="products_img"><img src="/files_thumbnail/item/2027.04/2784576_a.jpg/250w_250h.jpg" alt="" loading="lazy"></figure>
<p class="products_name">初音ミク BANPRESTO EVOLVE Classical tuning フィギュア</p>
<p class="products_date">2027年4月27日（木）<br />より順次登場予定</p></a></div>
<div class="products_item"><a href="/item/2839445/">
  <figure class="products_img"><img src="/files_thumbnail/item/2027.04/2839445_b.jpg/250w_250h.jpg" alt="" loading="lazy"></figure>
<p class="products_name">初音ミク ちびぐるみ～HATSUNE MIKU COLLECTION～vol.1</p>
<p class="products_date">2027年4月<br />登場予定</p></a></div>
</div>"""


class Announcements(unittest.TestCase):
    import datetime as dt
    TODAY = dt.date(2026, 12, 2)

    def test_piapro_keeps_miku_figure_posts_only(self):
        items = NS.parse_piapro_feed(PIAPRO_FEED)
        self.assertEqual([e["id"] for e in items], ["piapro:101", "piapro:103"])  # not KAITO, not くじ
        first = items[0]
        self.assertEqual(first["release_month"], "2027-06")
        self.assertEqual(first["announced"], "2026-11-26")
        self.assertEqual(first["maker"], "グッドスマイルカンパニー")
        self.assertEqual(first["image_url"], "https://blog.piapro.net/wp-content/a.jpg")  # emoji skipped

    def test_bsp_skips_plush_and_builds_urls(self):
        items = NS.parse_bsp_cards(BSP_PAGE, self.TODAY)
        self.assertEqual(len(items), 1)
        e = items[0]
        self.assertEqual(e["id"], "bsp:2784576")
        self.assertEqual(e["url"], "https://bsp-prize.jp/item/2784576/")
        self.assertEqual(e["release_month"], "2027-04")
        self.assertEqual(e["release_text"], "2027年4月27日（木）より順次登場予定")
        self.assertTrue(e["image_url"].endswith("/500w_500h.jpg"))

    def test_release_parsing(self):
        self.assertEqual(NS.find_release("価格：1万円 発売時期：2027年11月頃 ご予約"), "2027年11月頃")
        self.assertEqual(NS.find_release("2028年1月頃発売予定"), "2028年1月頃")
        self.assertEqual(NS.release_month("2027年02月頃"), "2027-02")
        self.assertIsNone(NS.release_month(None))

    def test_merge_keeps_first_seen_and_drops_released(self):
        base = {"source": "bsp", "title": "t", "url": "u", "maker": None, "release_text": None,
                "image_url": None, "kind": "prize", "matched_figure_id": None}
        saved = [{**base, "id": "a", "announced": "2026-10-01", "release_month": "2027-03"},
                 {**base, "id": "old", "announced": "2026-01-01", "release_month": "2026-11"},
                 {**base, "id": "undated", "announced": "2026-03-01", "release_month": None}]
        fresh = [{**base, "id": "a", "announced": "2026-12-02", "release_month": "2027-03"},
                 {**base, "id": "new", "announced": "2026-12-02", "release_month": None}]
        out = NS.merge(saved, fresh, self.TODAY)
        self.assertEqual([e["id"] for e in out], ["new", "a"])   # released + stale undated dropped
        self.assertEqual(out[1]["announced"], "2026-10-01")


class ExchangeRates(unittest.TestCase):
    ECB = """<?xml version="1.0" encoding="UTF-8"?>
<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01" xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">
<Cube><Cube time='2026-12-01'><Cube currency='USD' rate='1.0907'/><Cube currency='JPY' rate='174.37'/>
<Cube currency='SGD' rate='1.4085'/></Cube></Cube></gesmes:Envelope>"""

    def test_parse(self):
        d = FX.parse_ecb(self.ECB)
        self.assertEqual(d["date"], "2026-12-01")
        self.assertEqual(d["rates"], {"EUR": 1.0, "USD": 1.0907, "JPY": 174.37, "SGD": 1.4085})

    def test_missing_vendor_currency_rejected(self):
        with self.assertRaises(ValueError):
            FX.parse_ecb(self.ECB.replace("<Cube currency='SGD' rate='1.4085'/>", ""))


def _tc(pid, title, sku="", price="92.00", vendor="Good Smile Company", ptype="Nendoroid",
        tags=("All Products",), available=True):
    return {"id": pid, "title": title, "handle": f"h{pid}", "vendor": vendor, "product_type": ptype,
            "tags": list(tags), "body_html": "<p>Product Size: Height: 10cm</p>", "images": [{"src": "x.jpg"}],
            "variants": [{"price": price, "sku": sku, "barcode": None, "available": available}]}


class ToyCoin(unittest.TestCase):
    def test_row(self):
        r = TC.to_row(_tc(1, "Nendoroid Hatsune Miku GLOOMY Ver.", "4570232599277", tags=["_preorder"]))
        self.assertEqual((r["id"], r["type"], r["price_sgd"], r["barcode"], r["status"], r["source"]),
                         ("TC1", "Nendoroid", 92.0, "4570232599277", "preorder", "toycoin"))
        self.assertEqual(TC.to_row(_tc(2, "Hatsune Miku: Land of the Eternal by Good Smile Company",
                                       ptype="PVC Figure"))["name"], "Hatsune Miku: Land of the Eternal")

    def test_skips_used_goods_and_other_vocaloids(self):
        for title in ("[PRE-OWNED] Nendoroid Hatsune Miku Happy 16th Birthday Ver.",
                      "TENITOL Hatsune Miku UWA Huge Fluffy Cute Face Bag [mini]",
                      "Nendoroid Kagamine Rin"):
            self.assertIsNone(TC.to_row(_tc(3, title)), title)

    def test_status(self):
        self.assertEqual(TC.status_of(_tc(4, "x", available=False, tags=["_preorder"])), "sold_out")
        self.assertEqual(TC.status_of(_tc(4, "x")), "in_stock")
        self.assertIsNone(TC.status_of({"variants": [{"price": "1"}]}))

    def test_merge_rows_and_offers(self):
        hlj = {"id": "H1", "source": "hlj", "name": "Nendoroid Hatsune Miku NT", "type": "Nendoroid",
               "scale": None, "barcode": "4570232590748"}
        lat = {"id": "LT9", "source": "latendo", "name": "Nendoroid Hatsune Miku: Magical Mirai 2017 Ver.",
               "type": "Nendoroid", "scale": None, "barcode": None}
        old = {**TC.to_row(_tc(7, "Nendoroid Hatsune Miku Unshuttered SEKAI Ver.", "4580828666474")), "price_sgd": 70.0}
        products = [
            _tc(5, "Nendoroid Hatsune Miku NT", "4570232590748", price="75.00"),          # HLJ's: offer
            _tc(6, "Nendoroid Hatsune Miku Magical Mirai 2017 Ver.", price="95.00"),      # Latendo's, by name
            _tc(7, "Nendoroid Hatsune Miku Unshuttered SEKAI Ver.", "4580828666474", price="80.00"),
            _tc(8, "Nendoroid Hatsune Miku GLOOMY Ver.", "4570232599277"),                # new row
        ]
        rows, offers, new = TC.merge([hlj, lat, old], products)
        self.assertEqual(set(offers), {"4570232590748", "id:LT9"})
        self.assertEqual(offers["4570232590748"]["price"], 75.0)
        mine = {f["handle"]: f for f in rows if f["source"] == "toycoin"}
        self.assertEqual(set(mine), {"h7", "h8"})
        self.assertEqual(mine["h7"]["price_sgd"], 80.0)              # price refreshed
        self.assertEqual(new, 1)

    def test_listing_gone_and_taken_over_drops_row(self):
        row = TC.to_row(_tc(9, "Nendoroid Hatsune Miku GLOOMY Ver.", "4570232599277"))
        hlj = {"id": "H2", "source": "hlj", "name": row["name"], "type": "Nendoroid", "scale": None,
               "barcode": "4570232599277"}
        rows, _, _ = TC.merge([hlj, row], [])
        self.assertEqual([f["id"] for f in rows], ["H2"])
        rows, _, _ = TC.merge([row], [])                             # unlisted, but nobody else has it
        self.assertEqual([f["id"] for f in rows], ["TC9"])


class Offers(unittest.TestCase):
    def test_replace_and_add(self):
        a = O.offer("toycoin", 75.0, "SGD", "u1", "in_stock")
        b = O.offer("solaris", 50.0, "USD", "u2")
        data = O.replace_source({"111": [b], "222": [{**a, "price": 1.0}]}, "toycoin", {"111": a})
        self.assertEqual(sorted(o["source"] for o in data["111"]), ["solaris", "toycoin"])
        self.assertNotIn("222", data)                                # ToyCoin dropped it
        O.add(data, "111", {**b, "price": 45.0})
        self.assertEqual([o["price"] for o in data["111"] if o["source"] == "solaris"], [45.0])
        self.assertIsNone(O.offer("x", None, "SGD", "u"))
        self.assertEqual(O.key_for({"id": "LT1", "barcode": None}), "id:LT1")


    def test_due_order_and_refresh(self):
        from datetime import date
        today = date(2026, 12, 20)
        checks = {"a": ["2026-12-01", "offer", "111"],    # stale offer: refresh
                  "b": ["2026-12-15", "offer", "222"],    # fresh offer: wait
                  "c": ["2026-11-01", "goods", None],     # goods: final
                  "d": ["2026-11-20", "error", None],     # error: retry, older than "a"
                  "e": ["2026-11-01", "used", None]}      # second-hand: final
        self.assertEqual(O.due(checks, ["a", "b", "c", "d", "e", "x", "y"], today), ["x", "y", "d", "a"])

    def test_record_check_moves_and_drops_offers(self):
        data, checks = {}, {}
        fig = {"id": "H1", "barcode": "111"}
        O.record_check(checks, data, "solaris", "h", "new", fig, O.offer("solaris", 50.0, "USD", "u"))
        self.assertEqual((checks["h"][1:], [o["price"] for o in data["111"]]), (["offer", "111"], [50.0]))
        O.record_check(checks, data, "solaris", "h", "goods")     # no longer a duplicate: offer goes
        self.assertEqual((checks["h"][1:], data), (["goods", None], {}))

class UpdateLog(unittest.TestCase):
    from datetime import datetime as _dt, timezone as _tz

    def test_added_ignores_figures_changing_hands(self):
        before = [{"id": "TC1", "name": "Nendoroid Hatsune Miku NT", "barcode": "4570232590748"},
                  {"id": "LT1", "name": "Snow Miku Plush", "barcode": None}]
        after = [{"id": "H1", "name": "Nendoroid Hatsune Miku NT (HLJ)", "barcode": "4570232590748"},  # same JAN
                 {"id": "NG1", "name": "snow miku  plush", "barcode": None},                          # same name
                 {"id": "LT1", "name": "Snow Miku Plush", "barcode": None},
                 {"id": "TC2", "name": "Nendoroid Hatsune Miku GLOOMY Ver.", "barcode": "4570232599277"}]
        self.assertEqual(U.added(before, after), ["TC2"])

    def test_record_merges_same_sgt_day_newest_first(self):
        t = lambda s: self._dt.fromisoformat(s)
        log = U.record([], t("2026-12-05T19:00:00+00:00"), ["A"])          # 03:00 SGT on 6 Dec
        log = U.record(log, t("2026-12-06T10:00:00+00:00"), ["A", "B"])    # 18:00 SGT, same day
        log = U.record(log, t("2026-12-06T19:00:00+00:00"), [])            # nothing new: no entry
        log = U.record(log, t("2026-12-06T19:00:00+00:00"), ["C"])
        self.assertEqual([(e["date"], e["added"]) for e in log],
                         [("2026-12-07", ["C"]), ("2026-12-06", ["A", "B"])])


class SolarisRecheck(unittest.TestCase):
    def test_only_miku_handles_worth_a_fetch(self):
        self.assertTrue(SJ.worth_checking("character-vocal-series-01-hatsune-miku-symphony-2019-ver-1-8-complete-figure"))
        self.assertFalse(SJ.worth_checking("akira-kaneda-shoutarou-project-bm-1-6-medicom-toy"))
        self.assertFalse(SJ.worth_checking("hatsune-miku-acrylic-stand-snow-miku"))


if __name__ == "__main__":
    unittest.main()

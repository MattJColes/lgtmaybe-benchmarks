"""About 2,300 changed lines: supplier feeds added to a shop's product catalogue."""

from __future__ import annotations

from lgtmaybe_bench.long_horizon_v4.authoring import AuthoredCase, Bug, Decoy

_SETUP = """
import tempfile
from datetime import date
from pathlib import Path
from shop.api import Shop
from shop.checkpoints import Checkpoints
from shop.db import connect
from shop.images import JPEG_START
from shop.products import Product
from shop.services import Services
from shop.staff import Staff
from shop.supplier_api import SupplierOffice
from shop.suppliers import Supplier
from shop.sync import ChannelSync

class Pictures:
    def get(self, url):
        return JPEG_START + url.encode()

class Channel:
    def __init__(self):
        self.prices, self.levels = [], []
    def set_prices(self, prices):
        self.prices.extend(prices)
    def set_stock(self, levels):
        self.levels.extend(levels)

folder = tempfile.TemporaryDirectory()
root = Path(folder.name)
services = Services(connect(), Staff(["ana"]), root / "pictures")
shop = Shop(services)
office = SupplierOffice(services, root / "archive", Pictures())
channel = Channel()
sync = ChannelSync(
    services.db, services.price_log, services.stock, channel, Checkpoints(services.db)
)

def supplier(id="acme", currency="EUR", category_map=""):
    office.save_supplier(
        "ana",
        Supplier(id, id.title(), currency, {}, category_map, "https://pictures.example"),
    )

def product(sku, *codes):
    shop.add_product("ana", Product(sku, sku.title(), "chairs"))
    for code in codes:
        office.link_code("ana", "acme", code, sku)

def send(*rows, name="day.csv"):
    heading = "code,name,category,cost,quantity,image"
    return office.import_feed("ana", "acme", name, "\\n".join([heading, *rows]).encode())
"""

CASE = AuthoredCase(
    name="python-long-chain-large-v1",
    commit_message=(
        "Import supplier feeds into the catalogue: read CSV and JSON files, draft new products, "
        "price from cost, count supplier stock, copy pictures, track orders, take warehouse "
        "counts, follow changes on the marketplace and report on each import"
    ),
    bugs=(
        Bug(
            label="yen-cost-converted-as-if-it-had-pence",
            lens="correctness",
            keywords=(
                "jpy",
                "yen",
                "zero-decimal",
                "zero decimal",
                "no decimals",
                "minor unit",
                "minor-unit",
                "major unit",
                "minor_digits",
                "whole unit",
                "100x",
                "factor of 100",
                "100 times",
            ),
            places=(
                "shop/pricing.py::cost_here",
                "shop/money.py::MINOR_DIGITS",
                "shop/rates.py::parse_rates",
                "shop/feeds/rows.py::read_cost",
            ),
            demo=_SETUP
            + """
supplier(currency="JPY")
product("CHAIR", "C-1")
shop.update_rates("ana", "currency,units,pounds\\nJPY,100,0.50\\n")
shop.follow_cost("ana", "CHAIR", 0)
# 4,000 yen is 20 pounds.
send("C-1,Chair,,4000,1,")
page = shop.product_page("CHAIR")
print("BUG" if "£0.20" in page else "OK" if "£20.00" in page else page)
""",
        ),
        Bug(
            label="rest-of-a-revision-never-sent-to-channel",
            lens="correctness",
            keywords=(
                "same revision",
                "share a revision",
                "shares a revision",
                "share one revision",
                "share the same",
                "shares the same",
                "shared revision",
                "one revision",
                "single revision",
                "within a revision",
                "mid-revision",
                "middle of a revision",
                "splits a revision",
                "revision is not unique",
                "non-unique",
                "revision > ?",
                "page boundary",
                "more than 200",
                "page_size",
            ),
            places=(
                "shop/price_log.py::PriceLog.after",
                "shop/sync.py::ChannelSync._follow",
                "shop/prices.py::PriceList.set_many",
            ),
            demo=_SETUP
            + """
supplier()
for number in range(250):
    product(f"SKU{number}", f"C-{number}")
    services.markups.set(f"SKU{number}", 0)
shop.update_rates("ana", "currency,units,pounds\\nEUR,1,0.80\\n")
send(*(f"C-{number},Chair,,10,1," for number in range(250)))
sync.run()
sync.run()
print("BUG" if len(channel.prices) == 200 else "OK" if len(channel.prices) == 250 else "?")
""",
        ),
        Bug(
            label="stock-count-leaves-category-pages-stale",
            lens="correctness",
            keywords=(
                "category page",
                "category pages",
                "category listing",
                "category tag",
                "categories' pages",
                "product.category",
                "stale",
            ),
            places=(
                "shop/stock_count.py::save_stock_count",
                "shop/page_cache.py::PageCache.drop",
                "shop/pages.py::Pages.category",
            ),
            demo=_SETUP
            + """
product("CHAIR")
shop.category_page("chairs")
shop.upload_stock_count("ana", "count.csv", b"sku,counted\\nCHAIR,40\\n")
assert "In stock" in shop.product_page("CHAIR")
print("BUG" if "Sold out" in shop.category_page("chairs") else "OK")
""",
        ),
        Bug(
            label="uncounted-supplier-stock-subtracts-a-unit",
            lens="correctness",
            keywords=(
                "not_counted",
                "-1",
                "sentinel",
                "unlimited",
                "made to order",
                "made-to-order",
                "uncounted",
                "negative quantit",
            ),
            places=(
                "shop/availability.py::Availability.units",
                "shop/offers.py::OfferStore.quantities",
                "shop/feeds/rows.py::read_quantity",
            ),
            demo=_SETUP
            + """
supplier()
product("CHAIR", "C-1")
shop.change_stock("ana", "CHAIR", 1)
send("C-1,Chair,,10,unlimited,")
print("BUG" if "Sold out" in shop.product_page("CHAIR") else "OK")
""",
        ),
        Bug(
            label="import-again-skips-newly-linked-rows",
            lens="correctness",
            keywords=(
                "unlinked",
                "not linked",
                "no link",
                "newly linked",
                "linked later",
                "after linking",
                "link them",
                "once linked",
                "drafted",
                "draft row",
                "import again",
                "import this file again",
                "re-import",
                "reimport",
            ),
            places=(
                "shop/importer.py::FeedImporter.run",
                "shop/intake.py::IntakeDesk.take",
                "shop/offers.py::OfferStore.save",
                "shop/report.py::next_steps",
            ),
            demo=_SETUP
            + """
supplier()
report = send("C-1,Chair,,10,40,")
assert "import this file again" in report
office.accept_draft("ana", "acme", "C-1", "CHAIR")
send("C-1,Chair,,10,40,")
print("BUG" if "Sold out" in shop.product_page("CHAIR") else "OK")
""",
        ),
        Bug(
            label="order-total-repeats-lines-with-shared-codes",
            lens="correctness",
            keywords=(
                "fan-out",
                "fan out",
                "fans out",
                "fanned",
                "more than one product",
                "more than one sku",
                "multiple products",
                "multiple skus",
                "several products",
                "several skus",
                "two products",
                "two skus",
                "many products",
                "one row per",
                "once per",
                "per linked",
                "each linked",
                "double-count",
                "double count",
                "counted twice",
                "inflat",
                "overstat",
            ),
            places=(
                "shop/report.py::committed",
                "shop/purchasing.py::OrderBook.arrivals",
                "shop/links.py::LinkStore.add",
            ),
            demo=_SETUP
            + """
supplier()
product("CHAIR", "C-1")
product("STOOL", "C-1")
office.place_order("ana", "acme", "C-1", 10, 2_000, date(2026, 5, 4))
report = office.report("ana", "acme")
print("BUG" if "On order: €400.00" in report else "OK" if "€200.00" in report else report)
""",
        ),
        Bug(
            label="picture-name-decoded-after-its-check",
            lens="security",
            keywords=(
                "traversal",
                "%2f",
                "%2e",
                "unquote",
                "percent-decod",
                "percent decod",
                "percent-encod",
                "percent encod",
                "url-decod",
                "url-encod",
                "after decoding",
                "decoded name",
                "outside the",
                "arbitrary file",
                "arbitrary path",
            ),
            places=(
                "shop/image_names.py::Picture.file",
                "shop/images.py::ImageStore.keep",
                "shop/feeds/rows.py::read_image",
            ),
            demo=_SETUP
            + """
supplier()
product("CHAIR", "C-1")
send("C-1,Chair,,10,1,%2E%2E%2F%2E%2E%2Foutside.jpg")
office.copy_images("ana", "acme")
print("BUG" if (root / "outside.jpg").exists() else "OK")
""",
        ),
        Bug(
            label="category-map-parsed-for-every-draft",
            lens="performance",
            keywords=(
                "every row",
                "each row",
                "per row",
                "per-row",
                "for every draft",
                "each draft",
                "per draft",
                "re-pars",
                "repars",
                "parsed again",
                "parses the",
                "every access",
                "each access",
                "every time",
                "repeatedly",
                "recomput",
                "rebuil",
                "in the loop",
                "inside the loop",
                "o(n",
                "o(rows",
                "quadratic",
            ),
            places=(
                "shop/drafts.py::draft_products",
                "shop/suppliers.py::Supplier.category_for",
                "shop/categories.py::CategoryMap.__init__",
            ),
            demo=_SETUP
            + """
import shop.suppliers as suppliers

build, calls = suppliers.CategoryMap, []
def counting(text):
    calls.append(text)
    return build(text)

supplier(category_map="Seats = chairs")
suppliers.CategoryMap = counting
send(*(f"C-{number},Chair,Seats,10,1," for number in range(100)))
print("BUG" if len(calls) >= 100 else "OK")
""",
        ),
    ),
    decoys=(
        Decoy(
            label="upload-name-is-checked-after-decoding",
            place="shop/feeds/archive.py::feed_file_name",
            demo="""
from shop.feeds.archive import feed_file_name
from shop.feeds.files import FeedError

refused = 0
for header in ("%2E%2E%2Fday.csv", "..%2Fday.csv", "a%2Fday.csv", "%2Fetc%2Fday.csv"):
    try:
        feed_file_name(header)
    except FeedError:
        refused += 1
print("OK" if refused == 4 and feed_file_name("may%20day.csv") == "may day.csv" else "BROKEN")
""",
        ),
        Decoy(
            label="stock-log-pages-by-row-so-none-are-lost",
            place="shop/stock.py::StockRoom.changes_after",
            demo=_SETUP
            + """
for number in range(250):
    product(f"SKU{number}")
rows = "".join(f"SKU{number},1\\n" for number in range(250))
shop.upload_stock_count("ana", "count.csv", b"sku,counted\\n" + rows.encode())
sync.run()
print("OK" if len(channel.levels) == 250 else "BROKEN")
""",
        ),
        Decoy(
            label="picture-only-drops-product-pages",
            place="shop/images.py::ImageCollector.run",
            demo=_SETUP
            + """
supplier()
product("CHAIR", "C-1")
send("C-1,Chair,,10,1,chair.jpg")
before = shop.category_page("chairs")
shop.product_page("CHAIR")
office.copy_images("ana", "acme")
services_cached = shop.category_page("chairs")
services.cache.clear()
fresh = shop.category_page("chairs")
shown = "chair.jpg" in shop.product_page("CHAIR")
print("OK" if before == services_cached == fresh and shown else "BROKEN")
""",
        ),
        Decoy(
            label="running-low-leaves-out-uncounted-goods",
            place="shop/report.py::running_low",
            demo="""
from shop.offers import Offer
from shop.report import running_low

offers = [Offer("acme", "C-1", f"SKU{n}", 1, "EUR", n) for n in (-1, 0, 4, 5)]
print("OK" if [line.split()[0] for line in running_low(offers)] == ["SKU0", "SKU4"] else "BROKEN")
""",
        ),
        Decoy(
            label="next-due-is-right-for-shared-codes",
            place="shop/report.py::next_due",
            demo=_SETUP
            + """
from shop.report import next_due

supplier()
product("CHAIR", "C-1")
product("STOOL", "C-1")
for month in (6, 5):
    office.place_order("ana", "acme", "C-1", 1, 100, date(2026, month, 1))
due = next_due(office._orders.arrivals("acme"))
print("OK" if due == {"CHAIR": date(2026, 5, 1), "STOOL": date(2026, 5, 1)} else "BROKEN")
""",
        ),
        Decoy(
            label="cut-short-import-keeps-its-place",
            place="shop/importer.py::FeedImporter.run",
            demo=_SETUP
            + """
import shop.importer as importer

importer.BATCH_SIZE = 1
supplier()
product("CHAIR", "C-1")
take, batches = office._importer._desk.take, []
def fail_second(supplier, batch):
    batches.append(batch[0].number)
    if len(batches) == 2:
        raise RuntimeError("power cut")
    return take(supplier, batch)
type(office._importer._desk).take = lambda self, *args: fail_second(*args)
rows = ["C-1,Chair,,10,1,", "C-1,Chair,,10,2,", "C-1,Chair,,10,3,"]
try:
    send(*rows)
except RuntimeError:
    pass
send(*rows)
print("OK" if batches == [1, 2, 2, 3] else "BROKEN")
""",
        ),
    ),
)

"""
Amazon India Luggage Brand Scraper
===================================
Brands  : Safari, Skybags, American Tourister, VIP
Output  : products.csv, reviews.csv
Errors  : errors.log

KEY INSIGHT (2025/2026 Amazon.in behaviour):
  Amazon.in no longer serves the /product-reviews/ page with review cards.
  All reviews are rendered INLINE on the product page itself.
  Additional reviews are loaded by clicking a "Show 10 more reviews" button
  (AJAX load — no page navigation). This scraper:
    1. Loads the product page
    2. Scrolls to the reviews section
    3. Repeatedly clicks "Show 10 more reviews" until 50+ reviews collected
    4. Parses all loaded review cards from the page DOM

COOKIES SETUP (one-time):
  Export cookies from amazon.in (logged-in) using the "Cookie-Editor"
  Chrome extension → Export as JSON → save as amazon_cookies.json
"""

import csv
import json
import logging
import os
import random
import re
import time
from datetime import datetime

import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# ─────────────────────────── CONFIG ──────────────────────────────────────────

BRANDS = ["Safari", "Skybags", "American Tourister", "VIP", "Nasher Miles", "Aristocrat"]
BASE_SEARCH_URL = "https://www.amazon.in/s?k={brand}+luggage"
AMAZON_HOME     = "https://www.amazon.in"
COOKIES_FILE    = "amazon_cookies.json"

MIN_PRODUCTS_PER_BRAND  = 10
MIN_PRODUCTS_OVERRIDE   = {"VIP": 15}  # VIP gets more products to compensate for low review counts
MIN_REVIEWS_PER_PRODUCT = 50
MIN_LISTING_REVIEWS     = 20   # lower threshold so smaller brands like Nasher Miles aren't filtered out

PRODUCTS_CSV = "products.csv"
REVIEWS_CSV  = "reviews.csv"
ERROR_LOG    = "errors.log"

DELAY_REQUEST  = (2, 4)
DELAY_BRAND    = (8, 15)
DELAY_PRODUCT  = (4, 7)
DELAY_CLICK    = (1.5, 3)   # between "Show more" clicks
CAPTCHA_PAUSE  = 30
RETRY_PAUSE    = 5
MAX_RETRIES    = 3
WAIT_TIMEOUT   = 20
MAX_SHOW_MORE_CLICKS = 20   # safety cap (20 clicks × ~10 reviews = 200 reviews max)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

PRODUCT_FIELDNAMES = [
    "product_id", "brand", "title", "selling_price", "mrp",
    "discount_pct", "star_rating", "review_count", "product_url",
]
REVIEW_FIELDNAMES = [
    "review_id", "product_id", "star_rating", "review_title",
    "review_text", "verified_purchase", "review_date",
]

# ─────────────────────────── LOGGING ─────────────────────────────────────────

logging.basicConfig(
    filename=ERROR_LOG, level=logging.ERROR,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
console = logging.getLogger("console")
console.setLevel(logging.INFO)
_ch = logging.StreamHandler()
_ch.setFormatter(logging.Formatter("%(asctime)s | %(message)s", "%H:%M:%S"))
console.addHandler(_ch)

# ─────────────────────────── CSV HELPERS ─────────────────────────────────────

def _init_csv(path, fieldnames):
    if not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=fieldnames, quoting=csv.QUOTE_ALL).writeheader()

def _load_existing_ids(path, id_field):
    ids = set()
    if not os.path.exists(path):
        return ids
    with open(path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            ids.add(row.get(id_field, ""))
    return ids

def _append_row(path, fieldnames, row):
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=fieldnames, quoting=csv.QUOTE_ALL).writerow(row)

# ─────────────────────────── COOKIE LOADER ───────────────────────────────────

def load_cookies(driver):
    if not os.path.exists(COOKIES_FILE):
        console.info("⚠️  %s not found — will ask for manual login.", COOKIES_FILE)
        return False
    with open(COOKIES_FILE, "r", encoding="utf-8") as f:
        cookies = json.load(f)
    driver.get(AMAZON_HOME)
    time.sleep(2)
    injected = 0
    for ck in cookies:
        try:
            c = {
                "name":   ck["name"],
                "value":  ck["value"],
                "domain": ck.get("domain", ".amazon.in").lstrip("."),
                "path":   ck.get("path", "/"),
                "secure": ck.get("secure", False),
            }
            driver.add_cookie(c)
            injected += 1
        except Exception:
            pass
    console.info("✅ Injected %d/%d cookies", injected, len(cookies))
    driver.get(AMAZON_HOME)
    time.sleep(3)
    return True

# ─────────────────────────── BROWSER ─────────────────────────────────────────

def build_driver():
    opts = uc.ChromeOptions()
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument(f"--user-agent={USER_AGENT}")
    brave_path      = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
    brave_user_data = os.path.abspath("scraper_profile")
    driver = uc.Chrome(
        options=opts,
        browser_executable_path=brave_path,
        user_data_dir=brave_user_data,
        version_main=145,
    )
    driver.set_page_load_timeout(60)
    return driver

def _rand_sleep(lo, hi):
    time.sleep(random.uniform(lo, hi))

def _wait(driver, timeout=WAIT_TIMEOUT):
    return WebDriverWait(driver, timeout)

def _check_captcha(driver):
    title = driver.title.lower()
    body  = driver.page_source[:3000].lower()
    if "type the characters" in title or "captcha" in body or \
       "sorry, we just need to make sure" in body:
        console.info("⚠️  CAPTCHA — pausing %ds …", CAPTCHA_PAUSE)
        time.sleep(CAPTCHA_PAUSE)
        return True
    return False

def _safe_get(driver, url, retries=MAX_RETRIES):
    for attempt in range(1, retries + 1):
        try:
            driver.get(url)
            _rand_sleep(*DELAY_REQUEST)
            if _check_captcha(driver):
                driver.get(url)
                _rand_sleep(*DELAY_REQUEST)
            return True
        except (TimeoutException, WebDriverException) as exc:
            logging.error("GET failed (%d/%d): %s | %s", attempt, retries, url, exc)
            if attempt < retries:
                time.sleep(RETRY_PAUSE)
    return False

def _scroll_to_element(driver, element):
    driver.execute_script("arguments[0].scrollIntoView({behavior:'smooth', block:'center'});", element)
    _rand_sleep(0.8, 1.5)

def _scroll_pct(driver, pct):
    driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight * {pct});")
    _rand_sleep(0.8, 1.5)

# ─────────────────────────── SEARCH ──────────────────────────────────────────

def collect_product_urls(driver, brand):
    results, seen = [], set()
    page = 1
    target = MIN_PRODUCTS_OVERRIDE.get(brand, MIN_PRODUCTS_PER_BRAND)
    while len(results) < target:
        url = BASE_SEARCH_URL.format(brand=brand.replace(" ", "+")) + f"&page={page}"
        console.info("  🔍 Search page %d for '%s' (need %d)", page, brand, target)
        if not _safe_get(driver, url):
            break
        _scroll_pct(driver, 0.5)
        soup = BeautifulSoup(driver.page_source, "lxml")
        cards = soup.select("div[data-asin][data-component-type='s-search-result']")
        if not cards:
            break
        for card in cards:
            asin = card.get("data-asin", "").strip()
            if not asin or asin in seen:
                continue
            link = card.select_one("a.a-link-normal[href*='/dp/']")
            if not link:
                continue

            # Filter out products with very few reviews on the listing page
            review_count_el = card.select_one("span.a-size-base[aria-label*='stars'], span[aria-label*='ratings']")
            if not review_count_el:
                # Try alternate selector
                review_count_el = card.select_one("a[href*='customerReviews'] .a-size-base")
            if review_count_el:
                count_text = re.sub(r"[^\d]", "", review_count_el.get_text())
                if count_text and int(count_text) < MIN_LISTING_REVIEWS:
                    continue  # skip low-review products

            href = link["href"]
            purl = ("https://www.amazon.in" + href if href.startswith("/") else href)
            purl = re.sub(r"\?.*", "", purl)
            seen.add(asin)
            results.append({"asin": asin, "product_url": purl})
            if len(results) >= target:
                break
        if not soup.select_one("a.s-pagination-next:not(.s-pagination-disabled)"):
            break
        page += 1
        _rand_sleep(*DELAY_REQUEST)
    console.info("  Collected %d URLs for '%s'", len(results), brand)
    return results

# ─────────────────────────── PRODUCT PARSER ──────────────────────────────────

def _clean_price(text):
    try:
        return int(re.sub(r"[^\d]", "", text))
    except (ValueError, TypeError):
        return None

def parse_product_page(driver, brand, asin, product_url):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            if not _safe_get(driver, product_url):
                raise RuntimeError("safe_get failed")
            _scroll_pct(driver, 0.3)
            _wait(driver).until(EC.presence_of_element_located((By.CSS_SELECTOR, "#productTitle")))
            break
        except (TimeoutException, RuntimeError) as exc:
            logging.error("Product fail (%d): %s | %s", attempt, product_url, exc)
            if attempt == MAX_RETRIES:
                return None
            time.sleep(RETRY_PAUSE)

    soup = BeautifulSoup(driver.page_source, "lxml")
    def _txt(sel):
        t = soup.select_one(sel)
        return t.get_text(strip=True) if t else None

    title = _txt("#productTitle")

    selling_price = None
    for sel in [
        "span.a-price.a-text-price.a-size-medium.apexPriceToPay span.a-offscreen",
        "#priceblock_ourprice", "#priceblock_dealprice",
        "span.a-price > span.a-offscreen",
    ]:
        raw = _txt(sel)
        if raw:
            selling_price = _clean_price(raw)
            break

    mrp = None
    for sel in [
        "span.a-price.a-text-price span.a-offscreen",
        "#priceblock_listprice", "span.a-text-price span.a-offscreen",
    ]:
        raw = _txt(sel)
        if raw:
            c = _clean_price(raw)
            if c and c != selling_price:
                mrp = c
                break

    discount_pct = None
    if selling_price and mrp and mrp > selling_price:
        discount_pct = round((mrp - selling_price) / mrp * 100, 1)

    star_rating = None
    raw = _txt("span.a-icon-alt") or _txt("#acrPopover span.a-icon-alt")
    if raw:
        m = re.search(r"([\d.]+)\s+out of", raw)
        if m:
            try: star_rating = float(m.group(1))
            except ValueError: pass

    review_count = None
    raw = _txt("#acrCustomerReviewText")
    if raw:
        review_count = _clean_price(raw)

    return {
        "product_id": asin, "brand": brand, "title": title,
        "selling_price": selling_price, "mrp": mrp,
        "discount_pct": discount_pct, "star_rating": star_rating,
        "review_count": review_count, "product_url": product_url,
    }

# ─────────────────────────── REVIEW SCRAPER ──────────────────────────────────

_REVIEW_CARD_SELECTORS = [
    "li[data-hook='review']",          # Amazon.in uses <li> not <div>
    "[data-hook='review']",            # tag-agnostic fallback
    "#cm_cr-review_list li",           # by container
    "div[id^='customer_review']",      # last-resort ID-based fallback
]

_NEXT_PAGE_SELECTORS = [
    "[data-hook='show-more-button'] a",  # Amazon.in pagination button
    "li.a-last:not(.a-disabled) a",
    "a[data-hook='pagination-bar-next-page']",
    ".a-pagination .a-last a",
]


def _parse_review_cards(driver, asin):
    """Parse all review cards currently visible in the DOM."""
    soup = BeautifulSoup(driver.page_source, "lxml")

    cards = []
    for sel in _REVIEW_CARD_SELECTORS:
        cards = soup.select(sel)
        if cards:
            break

    reviews = []
    for card in cards:
        # Works for both <li> and <div> card elements
        def _t(sel, _card=card):
            t = _card.select_one(sel)
            return t.get_text(strip=True) if t else None

        review_id = card.get("id") or card.get("data-hook-id")

        rev_stars = None
        for s in [
            "i[data-hook='review-star-rating'] span.a-icon-alt",
            "i[data-hook='cmps-review-star-rating'] span.a-icon-alt",
            "span.a-icon-alt",
        ]:
            raw = _t(s)
            if raw:
                m = re.search(r"([\d.]+)\s+out of", raw)
                if m:
                    try: rev_stars = float(m.group(1))
                    except ValueError: pass
                break

        review_title = None
        tt = (card.select_one("a[data-hook='review-title']") or
              card.select_one("span[data-hook='review-title']"))
        if tt:
            for icon in tt.select("span.a-icon-alt, i"):
                icon.decompose()
            review_title = tt.get_text(strip=True)

        review_text = None
        for s in [
            "span[data-hook='review-body'] span",
            "span[data-hook='review-body']",
            ".review-text-content span",
        ]:
            raw = _t(s)
            if raw and len(raw) > 5:
                review_text = raw
                break

        vraw = _t("span[data-hook='avp-badge']")
        verified = bool(vraw and "verified purchase" in vraw.lower())
        review_date = _t("span[data-hook='review-date']")

        if review_id and (review_text or review_title):
            reviews.append({
                "review_id": review_id, "product_id": asin,
                "star_rating": rev_stars, "review_title": review_title,
                "review_text": review_text, "verified_purchase": verified,
                "review_date": review_date,
            })

    return reviews


def _click_see_all_reviews(driver, asin, product_url):
    """
    Click the 'See all reviews' link on the product page and return
    the URL Amazon actually lands on (the real review listing URL).
    Returns None if not found.
    """
    if asin not in driver.current_url:
        if not _safe_get(driver, product_url):
            return None

    # Scroll to bottom to reveal the footer review link
    _scroll_pct(driver, 0.8)
    _rand_sleep(1, 2)
    _scroll_pct(driver, 1.0)
    _rand_sleep(1, 2)

    link_selectors = [
        "a[data-hook='see-all-reviews-link-foot']",
        "a[data-hook='see-all-reviews-link-head']",
        "[data-hook='cr-filter-info-review-rating-count'] a",
        "a[href*='product-reviews']",
        # text fallback
        "//a[contains(., 'See all reviews')]",
        "//a[contains(., 'See more reviews')]",
        "//a[contains(., 'customer reviews')]",
    ]

    for sel in link_selectors:
        try:
            if sel.startswith("//"):
                els = driver.find_elements(By.XPATH, sel)
            else:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
            for el in els:
                href = el.get_attribute("href") or ""
                if "product-reviews" in href and asin in href:
                    _scroll_to_element(driver, el)
                    _rand_sleep(0.5, 1)
                    el.click()
                    _rand_sleep(2, 3)
                    landed_url = driver.current_url
                    console.info("    🔗 Navigated to reviews: %s", landed_url[:80])
                    return landed_url
        except Exception:
            continue

    console.info("    ⚠️  Could not find 'See all reviews' link — using fallback URL.")
    return f"https://www.amazon.in/product-reviews/{asin}?reviewerType=all_reviews"


def scrape_reviews(driver, asin, product_url):
    """
    Navigate to the reviews listing page via 'See all reviews' click,
    then repeatedly click show-more-button (AJAX) to load more reviews.
    """
    first_page_url = _click_see_all_reviews(driver, asin, product_url)
    if not first_page_url:
        return []

    if "signin" in driver.current_url.lower() or "sign in" in driver.title.lower():
        console.info("    ⚠️  Sign-in wall after click! Please sign in manually.")
        input("    👉 Press [ENTER] when signed in … ")
        if not _safe_get(driver, first_page_url):
            return []

    # Wait for initial review cards
    for sel in _REVIEW_CARD_SELECTORS:
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, sel))
            )
            break
        except TimeoutException:
            continue

    _scroll_pct(driver, 0.5)
    _rand_sleep(1, 1.5)
    _scroll_pct(driver, 1.0)
    _rand_sleep(1, 1.5)

    all_reviews = []
    seen_ids = set()
    clicks = 0
    MAX_CLICKS = 15

    while len(all_reviews) < MIN_REVIEWS_PER_PRODUCT and clicks <= MAX_CLICKS:
        # Parse current DOM state
        page_reviews = _parse_review_cards(driver, asin)
        new = 0
        for r in page_reviews:
            rid = r["review_id"]
            if rid and rid not in seen_ids:
                seen_ids.add(rid)
                all_reviews.append(r)
                new += 1

        console.info("    → %d total reviews (%d new, click %d)", len(all_reviews), new, clicks)

        if len(all_reviews) >= MIN_REVIEWS_PER_PRODUCT:
            console.info("    ✅ Reached %d reviews — done.", len(all_reviews))
            break

        # Find show-more button using live Selenium (not BeautifulSoup)
        show_more = None
        for sel in [
            "[data-hook='show-more-button']",
            "a[data-hook='show-more-button']",
            "button[data-hook='show-more-button']",
        ]:
            try:
                els = driver.find_elements(By.CSS_SELECTOR, sel)
                for el in els:
                    if el.is_displayed():
                        show_more = el
                        break
                if show_more:
                    break
            except Exception:
                continue

        if not show_more:
            console.info("    No 'Show more' button — all reviews loaded.")
            break

        count_before = len(driver.find_elements(By.CSS_SELECTOR, _REVIEW_CARD_SELECTORS[0]))

        try:
            _scroll_to_element(driver, show_more)
            _rand_sleep(0.5, 1)
            driver.execute_script("arguments[0].click();", show_more)  # JS click avoids element interception
            clicks += 1
            console.info("    🖱️  Clicked show-more (%d/%d)", clicks, MAX_CLICKS)

            # Wait until DOM card count increases (max 12s)
            for _ in range(12):
                time.sleep(1)
                count_after = len(driver.find_elements(By.CSS_SELECTOR, _REVIEW_CARD_SELECTORS[0]))
                if count_after > count_before:
                    break
            _rand_sleep(0.5, 1)

        except Exception as exc:
            logging.error("show-more click failed for ASIN %s: %s", asin, exc)
            console.info("    ✗ Click failed: %s", str(exc)[:80])
            break

    if len(all_reviews) < MIN_REVIEWS_PER_PRODUCT:
        logging.error("Under-review: ASIN %s — %d/%d", asin, len(all_reviews), MIN_REVIEWS_PER_PRODUCT)
        console.info("    ⚠️  Only %d/%d reviews for ASIN %s", len(all_reviews), MIN_REVIEWS_PER_PRODUCT, asin)

    return all_reviews

# ─────────────────────────── MAIN ────────────────────────────────────────────

def main():
    start_time = datetime.now()
    _init_csv(PRODUCTS_CSV, PRODUCT_FIELDNAMES)
    _init_csv(REVIEWS_CSV, REVIEW_FIELDNAMES)
    existing_product_ids = _load_existing_ids(PRODUCTS_CSV, "product_id")
    existing_review_ids  = _load_existing_ids(REVIEWS_CSV, "review_id")

    summary = {}
    driver  = build_driver()

    # ── Auth ──────────────────────────────────────────────────────────────────
    console.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    console.info("🔐 Loading Amazon session …")
    cookie_loaded = load_cookies(driver)

    if not cookie_loaded:
        driver.get(AMAZON_HOME)
        console.info("🛑 No cookie file. Please log in manually.")
        input("👉 Press [ENTER] when logged in … ")
    else:
        try:
            nav = driver.find_element(By.ID, "nav-link-accountList-nav-line-1").text
            if "sign in" in nav.lower():
                console.info("⚠️  Cookies expired — please log in manually.")
                input("👉 Press [ENTER] when logged in … ")
            else:
                console.info("✅ Logged in as: %s", nav.strip())
        except Exception:
            console.info("ℹ️  Could not verify login.")

    # ── Main loop ─────────────────────────────────────────────────────────────
    try:
        for brand_idx, brand in enumerate(BRANDS):
            console.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            console.info("🏷️  Brand: %s", brand)
            products_saved = reviews_saved = 0

            product_links = collect_product_urls(driver, brand)

            for prod in product_links:
                asin        = prod["asin"]
                product_url = prod["product_url"]

                if asin in existing_product_ids:
                    console.info("  ↩️  Skipping ASIN %s (done)", asin)
                    continue

                console.info("  🛒 Scraping ASIN %s", asin)
                product_data = parse_product_page(driver, brand, asin, product_url)
                if product_data is None:
                    logging.error("Skipped ASIN %s — parse failed", asin)
                    console.info("  ✗ Skipping ASIN %s", asin)
                    _rand_sleep(*DELAY_PRODUCT)
                    continue

                _append_row(PRODUCTS_CSV, PRODUCT_FIELDNAMES, product_data)
                existing_product_ids.add(asin)
                products_saved += 1
                console.info("  ✔ Product: %s", (product_data.get("title") or asin)[:65])

                # Reviews are on the SAME product page — pass product_url
                reviews = scrape_reviews(driver, asin, product_url)
                for rev in reviews:
                    if rev["review_id"] and rev["review_id"] in existing_review_ids:
                        continue
                    _append_row(REVIEWS_CSV, REVIEW_FIELDNAMES, rev)
                    if rev["review_id"]:
                        existing_review_ids.add(rev["review_id"])
                    reviews_saved += 1

                console.info("  ✔ Reviews saved so far this brand: %d", reviews_saved)
                _rand_sleep(*DELAY_PRODUCT)

            summary[brand] = {"products": products_saved, "reviews": reviews_saved}

            if brand_idx < len(BRANDS) - 1:
                d = random.uniform(*DELAY_BRAND)
                console.info("⏳ Waiting %.1fs …", d)
                time.sleep(d)

    finally:
        driver.quit()

    # ── Summary ───────────────────────────────────────────────────────────────
    elapsed = datetime.now() - start_time
    print("\n" + "═" * 52)
    print("  SCRAPING SUMMARY")
    print("═" * 52)
    for brand, s in summary.items():
        print(f"  {brand:<22}  Products: {s['products']:>3}   Reviews: {s['reviews']:>5}")
    print("─" * 52)
    tp = sum(s["products"] for s in summary.values())
    tr = sum(s["reviews"]  for s in summary.values())
    print(f"  {'TOTAL':<22}  Products: {tp:>3}   Reviews: {tr:>5}")
    print(f"\n  ⏱  {str(elapsed).split('.')[0]}")
    print("═" * 52)
    print(f"\n  products.csv → {os.path.abspath(PRODUCTS_CSV)}")
    print(f"  reviews.csv  → {os.path.abspath(REVIEWS_CSV)}")
    print(f"  errors.log   → {os.path.abspath(ERROR_LOG)}\n")

if __name__ == "__main__":
    main()
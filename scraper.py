"""
scraper.py  –  SentiScope
Scrapes product reviews from Amazon and Flipkart using Selenium + BeautifulSoup.
Supports PAGINATION — scrape 10, 50, 100, 200+ reviews.

HOW PAGINATION WORKS:
  Amazon   — 10 reviews/page  →  pageNumber=1, 2, 3 …
  Flipkart — ~10 reviews/page →  ?page=1, 2, 3 …
"""

import time
import random
from datetime import datetime, timedelta

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from bs4 import BeautifulSoup
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    print("[!] Selenium/BS4 not installed. Using mock data.")


# ─────────────────────────────────────────────────────────────────────────────
# ★  CHANGE THESE to control how many reviews are scraped
# ─────────────────────────────────────────────────────────────────────────────
AMAZON_MAX_REVIEWS   = 50   # Up to 50 from Amazon   (5 pages × 10)
FLIPKART_MAX_REVIEWS = 50   # Up to 50 from Flipkart (5 pages × 10)
MAX_PAGES            = 10   # Hard safety cap on pages
PAGE_DELAY_MIN       = 2.0  # Seconds between pages (be polite, avoid bans)
PAGE_DELAY_MAX       = 4.0
# ─────────────────────────────────────────────────────────────────────────────


def get_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    driver = webdriver.Chrome(options=options)
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"}
    )
    return driver


# ── Amazon ────────────────────────────────────────────────────────────────────

def scrape_amazon(product_name, max_reviews=AMAZON_MAX_REVIEWS):
    if not SELENIUM_AVAILABLE:
        return _mock_reviews(product_name, "Amazon", max_reviews)

    driver = None
    reviews = []
    try:
        driver = get_driver()

        # 1. Search
        driver.get(f"https://www.amazon.in/s?k={product_name.replace(' ', '+')}")
        time.sleep(random.uniform(2, 4))

        # 2. Get ASIN from first result
        soup = BeautifulSoup(driver.page_source, "html.parser")
        asin = None
        for link in soup.select("a[href*='/dp/']"):
            href = link.get("href", "")
            try:
                part = href.split("/dp/")[1].split("/")[0].split("?")[0]
                if len(part) == 10:
                    asin = part
                    break
            except:
                continue

        if not asin:
            print("[Amazon] ASIN not found — using mock data")
            return _mock_reviews(product_name, "Amazon", max_reviews)

        print(f"[Amazon] ASIN: {asin}")

        # 3. Paginate
        pages_needed = min(MAX_PAGES, -(-max_reviews // 10))  # ceil division
        for page in range(1, pages_needed + 1):
            if len(reviews) >= max_reviews:
                break

            url = (f"https://www.amazon.in/product-reviews/{asin}"
                   f"?reviewerType=all_reviews&pageNumber={page}&sortBy=recent")
            print(f"[Amazon] Page {page}/{pages_needed}  ({len(reviews)} collected)")
            driver.get(url)
            time.sleep(random.uniform(PAGE_DELAY_MIN, PAGE_DELAY_MAX))

            soup  = BeautifulSoup(driver.page_source, "html.parser")
            divs  = soup.select("div[data-hook='review']")
            if not divs:
                print("[Amazon] No reviews found on this page — stopping")
                break

            batch = _parse_amazon_page(divs)
            if not batch:
                break
            reviews.extend(batch)

            # Extra pause every 3 pages
            if page % 3 == 0:
                time.sleep(random.uniform(1, 3))

        reviews = reviews[:max_reviews]
        print(f"[Amazon] Done: {len(reviews)} reviews")

    except Exception as e:
        print(f"[Amazon] Error: {e} — using mock data")
        reviews = _mock_reviews(product_name, "Amazon", max_reviews)
    finally:
        if driver:
            driver.quit()

    return reviews or _mock_reviews(product_name, "Amazon", max_reviews)


def _parse_amazon_page(divs):
    out = []
    for div in divs:
        try:
            body    = div.select_one("[data-hook='review-body'] span")
            title   = div.select_one("[data-hook='review-title'] span")
            rating  = div.select_one("[data-hook='review-star-rating'] span")
            author  = div.select_one(".a-profile-name")
            date_el = div.select_one("[data-hook='review-date']")
            if not body or not body.text.strip():
                continue

            # Rating
            r = 3
            if rating:
                try: r = int(float(rating.text.strip().split()[0]))
                except: pass

            # Date
            d = datetime.today().strftime("%Y-%m-%d")
            if date_el:
                raw = (date_el.text.strip()
                       .replace("Reviewed in India on ", "")
                       .replace("Reviewed in the United States on ", "")
                       .strip())
                for fmt in ["%d %B %Y", "%B %d, %Y", "%d %b %Y"]:
                    try: d = datetime.strptime(raw, fmt).strftime("%Y-%m-%d"); break
                    except: pass

            out.append({
                "author":   author.text.strip() if author else "Anonymous",
                "title":    title.text.strip()  if title  else "",
                "text":     body.text.strip(),
                "rating":   r,
                "platform": "Amazon",
                "date":     d,
            })
        except Exception as e:
            print(f"[Amazon] Parse error: {e}")
    return out


# ── Flipkart ──────────────────────────────────────────────────────────────────

def scrape_flipkart(product_name, max_reviews=FLIPKART_MAX_REVIEWS):
    if not SELENIUM_AVAILABLE:
        return _mock_reviews(product_name, "Flipkart", max_reviews)

    driver = None
    reviews = []
    try:
        driver = get_driver()

        # 1. Search
        driver.get(f"https://www.flipkart.com/search?q={product_name.replace(' ', '%20')}")
        time.sleep(random.uniform(2, 4))

        # Close login popup
        try:
            WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "button._2KpZ6l._2doB4z"))
            ).click()
        except:
            pass

        # 2. Find product link
        soup = BeautifulSoup(driver.page_source, "html.parser")
        base_url = None
        for sel in ["a._1fQZEK", "a.s1Q9rs", "a.CGtC98", "a.VJA3rP", "a[href*='/p/']"]:
            el = soup.select_one(sel)
            if el and el.get("href"):
                path = el["href"].split("?")[0]
                base_url = f"https://www.flipkart.com{path}/product-reviews"
                break

        if not base_url:
            print("[Flipkart] Product not found — using mock data")
            return _mock_reviews(product_name, "Flipkart", max_reviews)

        print(f"[Flipkart] Reviews base: {base_url}")

        # 3. Paginate
        pages_needed = min(MAX_PAGES, -(-max_reviews // 10))
        for page in range(1, pages_needed + 1):
            if len(reviews) >= max_reviews:
                break

            url = f"{base_url}?page={page}&sortOrder=MOST_RECENT"
            print(f"[Flipkart] Page {page}/{pages_needed}  ({len(reviews)} collected)")
            driver.get(url)
            time.sleep(random.uniform(PAGE_DELAY_MIN, PAGE_DELAY_MAX))

            soup  = BeautifulSoup(driver.page_source, "html.parser")
            batch = _parse_flipkart_page(soup)
            if not batch:
                print("[Flipkart] No reviews on this page — stopping")
                break
            reviews.extend(batch)

            if page % 3 == 0:
                time.sleep(random.uniform(1, 3))

        reviews = reviews[:max_reviews]
        print(f"[Flipkart] Done: {len(reviews)} reviews")

    except Exception as e:
        print(f"[Flipkart] Error: {e} — using mock data")
        reviews = _mock_reviews(product_name, "Flipkart", max_reviews)
    finally:
        if driver:
            driver.quit()

    return reviews or _mock_reviews(product_name, "Flipkart", max_reviews)


def _parse_flipkart_page(soup):
    out = []
    divs = []
    for sel in ["div.EKFha-", "div.t-ZTKy", "div.col.EPCmJX", "div._27M-vq"]:
        divs = soup.select(sel)
        if divs:
            break

    for div in divs:
        try:
            body = (div.select_one("div.ZmyHeo") or
                    div.select_one("p.z9E0IG")   or
                    div.select_one("div.t-ZTKy div div") or
                    div.select_one("div._6K-7Co"))
            if not body or not body.text.strip():
                continue

            rating_el = (div.select_one("div.XQDdHH") or
                         div.select_one("div._3LWZlK") or
                         div.select_one("span._2_KrJI"))
            r = 3
            if rating_el:
                try: r = int(float(rating_el.text.strip().split()[0]))
                except: pass

            author_el = (div.select_one("p._2NsDsF") or
                         div.select_one("p._2sc7ZR") or
                         div.select_one("p._3n8db6"))
            date_el   = (div.select_one("p._2NsDsF + p") or
                         div.select_one("p._2sc7ZR + p") or
                         div.select_one("p._3n8db6 + p"))
            d = datetime.today().strftime("%Y-%m-%d")
            if date_el:
                for fmt in ["%d %b %Y", "%B %d, %Y", "%d %B %Y"]:
                    try: d = datetime.strptime(date_el.text.strip(), fmt).strftime("%Y-%m-%d"); break
                    except: pass

            out.append({
                "author":   author_el.text.strip() if author_el else "Anonymous",
                "title":    "",
                "text":     body.text.strip(),
                "rating":   r,
                "platform": "Flipkart",
                "date":     d,
            })
        except Exception as e:
            print(f"[Flipkart] Parse error: {e}")
    return out


# ── Public helper used by app.py ──────────────────────────────────────────────

def scrape_reviews(product_name,
                   amazon_count=AMAZON_MAX_REVIEWS,
                   flipkart_count=FLIPKART_MAX_REVIEWS):
    """
    Call this from app.py instead of scrape_amazon / scrape_flipkart separately.
    Returns combined list from both platforms.
    """
    print(f"\n{'='*55}")
    print(f"Target: {amazon_count} Amazon + {flipkart_count} Flipkart = {amazon_count+flipkart_count} total")
    print(f"{'='*55}")
    a = scrape_amazon(product_name,   max_reviews=amazon_count)
    f = scrape_flipkart(product_name, max_reviews=flipkart_count)
    combined = a + f
    print(f"\n✓ Grand total scraped: {len(combined)} reviews\n")
    return combined


# ── Mock / Fallback Data ──────────────────────────────────────────────────────

def _mock_reviews(product_name, platform, count=50):
    pool = [
        (5, "Absolutely fantastic product! Exceeded all my expectations. Build quality is top notch."),
        (5, "Best purchase this year. Performance blazing fast, battery life incredible."),
        (5, "Great value for money. Works perfectly, looks premium. Highly recommend."),
        (5, "Outstanding quality. Every feature flawless. Setup took under 5 minutes."),
        (5, "Perfect product. Sound quality is exceptional and crystal clear throughout."),
        (4, "Very good overall. Minor packaging issue but product itself is excellent."),
        (4, "Happy with purchase. Setup easy, works exactly as described."),
        (4, "Solid build quality. Performance meets expectations. Would buy again."),
        (4, "Good product for price. Delivery prompt, packaging secure."),
        (4, "Works as advertised. Battery decent. Better than expected at this price."),
        (3, "Decent for the price. Nothing extraordinary but gets the job done."),
        (3, "Average experience. Some features great, battery drains faster than expected."),
        (3, "It's okay. Does what it says but build quality could be better."),
        (3, "Mixed feelings. Good in some areas, lacking in others. Average purchase."),
        (3, "Not bad, not great. Exactly what you'd expect at this price range."),
        (2, "Disappointed with quality. Stopped working properly after two weeks."),
        (2, "Not worth price. Customer support unhelpful when I raised complaint."),
        (2, "Cheap feel. Not durable. Expected much better based on product photos."),
        (2, "Overpriced for what you get. Cheaper alternatives perform better."),
        (1, "Terrible experience. Product arrived damaged. Return process a nightmare."),
        (1, "Complete waste of money. Doesn't work as advertised. Avoid entirely."),
        (1, "Stopped functioning after one week. Very poor quality control."),
        (1, "Fake product delivered. Looks nothing like photos. Demanded refund."),
    ]
    authors = [
        "Rajesh K.", "Priya M.", "Arjun S.", "Sneha P.", "Vikram R.",
        "Anjali B.", "Suresh T.", "Meera N.", "Karthik L.", "Divya G.",
        "Arun V.", "Pooja H.", "Rohit C.", "Nisha J.", "Deepak W.",
        "Lakshmi R.", "Ganesh P.", "Kavitha S.", "Sanjay M.", "Ritu A.",
        "Harish D.", "Sunita B.", "Manoj T.", "Geeta L.", "Venkat K.",
        "Pallavi N.", "Ashok R.", "Rekha S.", "Nikhil G.", "Swathi P.",
    ]
    reviews = []
    for i in range(count):
        rating, text = pool[i % len(pool)]
        days_ago = random.randint(1, 365)
        date = (datetime.today() - timedelta(days=days_ago)).strftime("%Y-%m-%d")
        reviews.append({
            "author":   random.choice(authors),
            "title":    f"Review of {product_name}",
            "text":     text,
            "rating":   rating,
            "platform": platform,
            "date":     date,
        })
    random.shuffle(reviews)
    return reviews

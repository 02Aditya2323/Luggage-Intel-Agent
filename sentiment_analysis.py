"""
sentiment_analysis.py
━━━━━━━━━━━━━━━━━━━━
LLM-based sentiment analysis on products_clean.csv + reviews_clean.csv
Uses Gemini 2.5 Flash via google-genai SDK.
Outputs final_analysis.json
"""

import csv, json, os, re, time, datetime, collections, traceback
from dotenv import load_dotenv
from google import genai

load_dotenv()   # loads GEMINI_API_KEY from .env in cwd

# ─── Config ───────────────────────────────────────────────────────────────────
MODEL          = "gemini-3.1-flash-lite-preview"
SLEEP_BETWEEN  = 6     # seconds between API calls (10 RPM limit)
RETRY_SLEEP    = 15    # seconds before retry on failure
MAX_REVIEWS    = 60    # max reviews sent per product
BRANDS_ORDER   = ["Safari", "Skybags", "American Tourister",
                  "VIP", "Nasher Miles", "Aristocrat"]
PRODUCTS_FILE  = "products_clean.csv"
REVIEWS_FILE   = "reviews_clean.csv"
OUTPUT_FILE    = "final_analysis.json"

# ─── Init client ──────────────────────────────────────────────────────────────
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise SystemExit("❌  GEMINI_API_KEY environment variable not set.")
client = genai.Client(api_key=api_key)

# ─── Helpers ──────────────────────────────────────────────────────────────────
def load_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def to_float(v, default=None):
    try:   return float(str(v).strip())
    except: return default

def strip_fences(text):
    """Remove markdown code fences that Gemini sometimes adds."""
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\s*```$', '', text)
    return text.strip()

def call_gemini(prompt, label=""):
    """Call Gemini, retry once on failure. Return parsed JSON or error dict."""
    for attempt in (1, 2):
        try:
            resp = client.models.generate_content(model=MODEL, contents=prompt)
            raw  = resp.text
            cleaned = strip_fences(raw)
            return json.loads(cleaned), None
        except json.JSONDecodeError as e:
            if attempt == 1:
                print(f"    ⚠  JSON parse error on {label}, retrying in {RETRY_SLEEP}s…")
                time.sleep(RETRY_SLEEP)
            else:
                print(f"    ❌ JSON parse failed twice on {label}")
                return {"error": "parse_failed", "raw": raw[:500]}, None
        except Exception as e:
            if attempt == 1:
                print(f"    ⚠  API error on {label} ({e}), retrying in {RETRY_SLEEP}s…")
                time.sleep(RETRY_SLEEP)
            else:
                print(f"    ❌ API failed twice on {label}: {e}")
                return {"error": str(e)}, None

# ─── Load data ────────────────────────────────────────────────────────────────
products = load_csv(PRODUCTS_FILE)
reviews  = load_csv(REVIEWS_FILE)

# Index reviews by product_id
reviews_by_pid = collections.defaultdict(list)
for r in reviews:
    reviews_by_pid[r['product_id']].append(r['review_text'])

print(f"Loaded {len(products)} products, {len(reviews)} reviews")
print(f"Model : {MODEL}\n")

start_time = time.time()

# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — PER PRODUCT SENTIMENT
# ══════════════════════════════════════════════════════════════════════════════
print("━"*55)
print("STEP 1 — Per-Product Sentiment Analysis")
print("━"*55)

product_sentiments = {}   # product_id → sentiment dict
products_with_reviews = [p for p in products if reviews_by_pid.get(p['product_id'])]
print(f"Products with reviews: {len(products_with_reviews)} "
      f"/ {len(products)} total\n")

for i, prod in enumerate(products_with_reviews, 1):
    pid    = prod['product_id']
    brand  = prod['brand']
    title  = prod.get('title', '')[:120]
    price  = prod.get('selling_price', 'N/A')
    rating = prod.get('star_rating', 'N/A')

    rev_texts = reviews_by_pid[pid][:MAX_REVIEWS]
    n = len(rev_texts)
    numbered = "\n".join(f"{j+1}. {t.strip()}" for j, t in enumerate(rev_texts))

    prompt = f"""You are analyzing Amazon India customer reviews for a luggage product.

Product: {title}
Brand: {brand}
Price: ₹{price}
Rating: {rating}/5

Customer Reviews ({n} reviews):
{numbered}

Return ONLY a valid JSON object, no markdown, no explanation:
{{
  "sentiment_score": <float 1.0-10.0>,
  "sentiment_label": <"positive", "neutral", or "negative">,
  "top_praises": [<3-5 specific recurring praise themes as strings>],
  "top_complaints": [<3-5 specific recurring complaint themes as strings>],
  "aspect_scores": {{
    "wheels": <float 1-10 or null if not mentioned>,
    "handle": <float 1-10 or null>,
    "zipper": <float 1-10 or null>,
    "material": <float 1-10 or null>,
    "durability": <float 1-10 or null>,
    "value_for_money": <float 1-10 or null>
  }},
  "summary": "<2 sentence synthesis of overall customer experience>",
  "review_count_used": {n}
}}"""

    print(f"[{i:02d}/{len(products_with_reviews)}] {pid} ({brand})", end=' ', flush=True)
    result, _ = call_gemini(prompt, label=pid)
    product_sentiments[pid] = result

    # Print progress line
    if "error" not in result:
        sc = result.get('sentiment_score', '?')
        np = len(result.get('top_praises', []))
        nc = len(result.get('top_complaints', []))
        print(f"— score: {sc} | praises: {np} | complaints: {nc}")
    else:
        print(f"— ❌ {result.get('error','?')}")

    if i < len(products_with_reviews):
        time.sleep(SLEEP_BETWEEN)

print(f"\n✅ Step 1 done — {len(product_sentiments)} products analysed")

# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — PER BRAND AGGREGATION
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "━"*55)
print("STEP 2 — Per-Brand Aggregation")
print("━"*55 + "\n")

# Group products by brand
brand_products = collections.defaultdict(list)
for p in products:
    brand_products[p['brand']].append(p)

brand_results = {}

for brand in BRANDS_ORDER:
    bprods = brand_products.get(brand, [])
    if not bprods:
        print(f"  ⚠  {brand}: no products, skipping")
        continue

    # Pricing stats
    prices  = [to_float(p.get('selling_price')) for p in bprods]
    prices  = [x for x in prices if x is not None]
    mrps    = [to_float(p.get('mrp')) for p in bprods]
    mrps    = [x for x in mrps if x is not None]
    discs   = [to_float(p.get('discount_pct')) for p in bprods]
    discs   = [x for x in discs if x is not None]
    ratings = [to_float(p.get('star_rating')) for p in bprods]
    ratings = [x for x in ratings if x is not None]

    avg_price    = round(sum(prices)/len(prices), 2)   if prices  else None
    avg_mrp      = round(sum(mrps)/len(mrps), 2)       if mrps    else None
    avg_discount = round(sum(discs)/len(discs), 1)     if discs   else None
    avg_rating   = round(sum(ratings)/len(ratings), 2) if ratings else None

    # Build product summaries for the prompt
    prod_summaries = []
    for p in bprods:
        pid = p['product_id']
        sent = product_sentiments.get(pid, {})
        if "error" in sent:
            continue
        prod_summaries.append(
            f"- {p.get('title','')[:80]}\n"
            f"  Price: ₹{p.get('selling_price','?')} | Rating: {p.get('star_rating','?')}\n"
            f"  Sentiment score: {sent.get('sentiment_score','?')}\n"
            f"  Praises: {', '.join(sent.get('top_praises',[]))}\n"
            f"  Complaints: {', '.join(sent.get('top_complaints',[]))}\n"
            f"  Summary: {sent.get('summary','')}"
        )

    n_prods = len(prod_summaries)
    total_revs = sum(len(reviews_by_pid.get(p['product_id'],[])) for p in bprods)

    prompt = f"""You are a competitive intelligence analyst for Amazon India luggage market.

Brand: {brand}
Products analyzed: {n_prods}
Average selling price: ₹{avg_price}
Average MRP: ₹{avg_mrp}
Average discount: {avg_discount}%
Average star rating: {avg_rating}
Total reviews analyzed: {total_revs}

Per-product sentiment summaries:
{chr(10).join(prod_summaries) if prod_summaries else "No product sentiment data available."}

Return ONLY a valid JSON object, no markdown, no explanation:
{{
  "brand_sentiment_score": <float 1.0-10.0>,
  "brand_sentiment_label": <"positive", "neutral", or "negative">,
  "brand_top_praises": [<top 5 themes across all products as strings>],
  "brand_top_complaints": [<top 5 themes across all products as strings>],
  "brand_summary": "<3 sentence brand-level conclusion>",
  "value_for_money_score": <float 1.0-10.0>,
  "positioning": <"budget", "mid-range", or "premium">,
  "aspect_scores": {{
    "wheels": <float 1-10 or null>,
    "handle": <float 1-10 or null>,
    "zipper": <float 1-10 or null>,
    "material": <float 1-10 or null>,
    "durability": <float 1-10 or null>,
    "value_for_money": <float 1-10 or null>
  }},
  "anomalies": [<any suspicious patterns e.g. high rating but repeated durability complaints>]
}}"""

    print(f"  [{brand}]", end=' ', flush=True)
    result, _ = call_gemini(prompt, label=brand)

    brand_results[brand] = {
        "pricing":  {"avg_price": avg_price, "avg_mrp": avg_mrp, "avg_discount": avg_discount},
        "ratings":  {"avg_rating": avg_rating, "total_reviews": total_revs, "total_products": len(bprods)},
        "sentiment": result,
        "products": [
            {
                "product_id":   p['product_id'],
                "title":        p.get('title',''),
                "price":        to_float(p.get('selling_price')),
                "mrp":          to_float(p.get('mrp')),
                "discount_pct": to_float(p.get('discount_pct')),
                "rating":       to_float(p.get('star_rating')),
                "review_count": len(reviews_by_pid.get(p['product_id'],[])),
                "sentiment":    product_sentiments.get(p['product_id'], {})
            }
            for p in bprods
        ]
    }

    if "error" not in result:
        sc   = result.get('brand_sentiment_score','?')
        pos  = result.get('positioning','?')
        vfm  = result.get('value_for_money_score','?')
        print(f"score: {sc} | positioning: {pos} | VFM: {vfm}")
    else:
        print(f"❌ {result.get('error','?')}")

    time.sleep(SLEEP_BETWEEN)

print(f"\n✅ Step 2 done — {len(brand_results)} brands analysed")

# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — AGENT INSIGHTS (one final call)
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "━"*55)
print("STEP 3 — Agent Insights")
print("━"*55 + "\n")

brands_text_blocks = []
for brand, data in brand_results.items():
    sent  = data['sentiment']
    price = data['pricing']
    rate  = data['ratings']
    if "error" in sent:
        continue
    block = (
        f"Brand: {brand}\n"
        f"  Products: {rate['total_products']} | Reviews: {rate['total_reviews']}\n"
        f"  Avg price: ₹{price['avg_price']} | Avg MRP: ₹{price['avg_mrp']} | "
        f"Avg discount: {price['avg_discount']}%\n"
        f"  Avg rating: {rate['avg_rating']}\n"
        f"  Sentiment score: {sent.get('brand_sentiment_score','?')} "
        f"({sent.get('brand_sentiment_label','?')})\n"
        f"  Positioning: {sent.get('positioning','?')}\n"
        f"  Value-for-money score: {sent.get('value_for_money_score','?')}\n"
        f"  Top praises: {', '.join(sent.get('brand_top_praises',[]))}\n"
        f"  Top complaints: {', '.join(sent.get('brand_top_complaints',[]))}\n"
        f"  Brand summary: {sent.get('brand_summary','')}\n"
        f"  Aspect scores: {json.dumps(sent.get('aspect_scores',{}))}\n"
        f"  Anomalies: {', '.join(sent.get('anomalies',[]))}\n"
    )
    brands_text_blocks.append(block)

insights_prompt = f"""You are a market intelligence agent analyzing the luggage brand competitive landscape on Amazon India.

Here is the complete data for all brands analyzed:

{'─'*50}
{chr(10).join(brands_text_blocks)}
{'─'*50}

Generate exactly 5 non-obvious competitive insights.
Focus on: anomalies, hidden winners, overpriced brands, suspicious patterns, value gaps, 
who is actually winning and why despite what ratings show.
Use specific brand names and numbers in your analysis.

Return ONLY a valid JSON object, no markdown:
{{
  "insights": [
    {{
      "title": "<short insight title>",
      "detail": "<2-3 sentence explanation with specific brand names and numbers>"
    }},
    {{
      "title": "<short insight title>",
      "detail": "<2-3 sentence explanation>"
    }},
    {{
      "title": "<short insight title>",
      "detail": "<2-3 sentence explanation>"
    }},
    {{
      "title": "<short insight title>",
      "detail": "<2-3 sentence explanation>"
    }},
    {{
      "title": "<short insight title>",
      "detail": "<2-3 sentence explanation>"
    }}
  ]
}}"""

print("  Sending final agent insights call…", end=' ', flush=True)
agent_insights, _ = call_gemini(insights_prompt, label="agent_insights")
if "error" not in agent_insights:
    print(f"✅ Got {len(agent_insights.get('insights',[]))} insights")
else:
    print(f"❌ {agent_insights.get('error','?')}")

# ══════════════════════════════════════════════════════════════════════════════
# SAVE — final_analysis.json
# ══════════════════════════════════════════════════════════════════════════════
output = {
    "metadata": {
        "brands": BRANDS_ORDER,
        "total_products": len(products),
        "total_reviews":  len(reviews),
        "products_with_reviews": len(products_with_reviews),
        "model": MODEL,
        "generated_at": datetime.datetime.now().isoformat()
    },
    "brand_results":  brand_results,
    "agent_insights": agent_insights
}

with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

# ─── Final summary table ───────────────────────────────────────────────────────
elapsed = time.time() - start_time
print("\n" + "═"*65)
print("  FINAL SUMMARY")
print("═"*65)
print(f"  {'Brand':<22} {'Sent.Score':>11} {'Positioning':>13} {'VFM Score':>10}")
print("  " + "─"*60)
for brand in BRANDS_ORDER:
    if brand not in brand_results:
        continue
    sent = brand_results[brand]['sentiment']
    sc   = sent.get('brand_sentiment_score', 'N/A') if "error" not in sent else "ERR"
    pos  = sent.get('positioning', 'N/A')            if "error" not in sent else "ERR"
    vfm  = sent.get('value_for_money_score', 'N/A') if "error" not in sent else "ERR"
    print(f"  {brand:<22} {str(sc):>11} {str(pos):>13} {str(vfm):>10}")
print("═"*65)

print(f"\n  ✅ Saved → {OUTPUT_FILE}")
print(f"  ⏱  Total time: {int(elapsed//60)}m {int(elapsed%60)}s")

# Print insights
if "insights" in agent_insights:
    print("\n" + "━"*65)
    print("  AGENT INSIGHTS")
    print("━"*65)
    for idx, insight in enumerate(agent_insights['insights'], 1):
        print(f"\n  {idx}. {insight.get('title','')}")
        detail = insight.get('detail','')
        # Word-wrap at 60 chars
        words = detail.split()
        line, lines = [], []
        for w in words:
            if sum(len(x)+1 for x in line) + len(w) > 60:
                lines.append(' '.join(line))
                line = [w]
            else:
                line.append(w)
        if line: lines.append(' '.join(line))
        for l in lines:
            print(f"     {l}")

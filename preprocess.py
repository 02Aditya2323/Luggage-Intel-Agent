"""
preprocess.py — Analyze, clean, and save products_clean.csv + reviews_clean.csv
"""

import csv, math, collections, re

# ─── Helpers ──────────────────────────────────────────────────────────────────

def load(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def save(path, rows, fieldnames):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)

def to_float(v):
    try:
        return float(str(v).strip())
    except Exception:
        return None

def sep(title=''):
    print('\n' + '═'*60)
    if title:
        print(f'  {title}')
        print('═'*60)

# ─── Load ─────────────────────────────────────────────────────────────────────

products = load('products.csv')
reviews  = load('reviews.csv')

p_fields = list(products[0].keys())
r_fields = list(reviews[0].keys())

# ══════════════════════════════════════════════════════════════════════════════
# STEP 1 — DIAGNOSIS
# ══════════════════════════════════════════════════════════════════════════════
sep('STEP 1 — DIAGNOSIS')

print(f'\nproducts.csv : {len(products)} rows')
print(f'reviews.csv  : {len(reviews)} rows')

# Blank/null per column
print('\n── Blank values per column (products.csv) ──')
for col in p_fields:
    blank = sum(1 for r in products if not str(r.get(col,'')).strip())
    print(f'  {col:<20} {blank:>4} blank')

print('\n── Blank values per column (reviews.csv) ──')
for col in r_fields:
    blank = sum(1 for r in reviews if not str(r.get(col,'')).strip())
    print(f'  {col:<20} {blank:>4} blank')

# Selling price distribution
prices = [to_float(r['selling_price']) for r in products if to_float(r['selling_price']) is not None]
mrps   = [to_float(r['mrp'])           for r in products if to_float(r['mrp'])           is not None]
print(f'\n── selling_price distribution ──')
print(f'  count : {len(prices)}')
print(f'  min   : {min(prices):.0f}')
print(f'  max   : {max(prices):.0f}')
print(f'  mean  : {sum(prices)/len(prices):.0f}')
print(f'\n── mrp distribution ──')
print(f'  count : {len(mrps)}')
print(f'  min   : {min(mrps):.0f}')
print(f'  max   : {max(mrps):.0f}')
print(f'  mean  : {sum(mrps)/len(mrps):.0f}')

print('\n── Sample prices (first 15 products) ──')
print(f'  {"ASIN":<14} {"Brand":<20} {"selling_price":>14} {"mrp":>10}')
for r in products[:15]:
    print(f'  {r["product_id"]:<14} {r["brand"]:<20} {str(r["selling_price"]):>14} {str(r["mrp"]):>10}')

# discount_pct
empty_disc = sum(1 for r in products if not str(r.get('discount_pct','')).strip())
print(f'\n── discount_pct ──')
print(f'  Empty in {empty_disc}/{len(products)} products')

# Brand counts
print('\n── Brand value counts (products.csv) ──')
bc = collections.Counter(r['brand'] for r in products)
for b, c in bc.most_common():
    print(f'  {b:<25} {c}')

# Duplicate product_ids
pid_counts = collections.Counter(r['product_id'] for r in products)
dup_pids = [pid for pid, c in pid_counts.items() if c > 1]
print(f'\n── Duplicate product_ids : {len(dup_pids)} ──')
for pid in dup_pids:
    print(f'  {pid}')

# Duplicate review_ids
rid_counts = collections.Counter(r['review_id'] for r in reviews)
dup_rids = [rid for rid, c in rid_counts.items() if c > 1]
print(f'\n── Duplicate review_ids : {len(dup_rids)} ──')
for rid in dup_rids[:20]:
    print(f'  {rid}')
if len(dup_rids) > 20:
    print(f'  … and {len(dup_rids)-20} more')

# ══════════════════════════════════════════════════════════════════════════════
# STEP 2 — CLEAN
# ══════════════════════════════════════════════════════════════════════════════
sep('STEP 2 — CLEAN')

# Work on copies
prod = [dict(r) for r in products]
revs = [dict(r) for r in reviews]

# ── Issue 5: Remove duffle bag B0D919CMLP from products + reviews ──────────
REMOVE_ASIN = 'B0D919CMLP'
before_p = len(prod)
before_r = len(revs)
prod = [r for r in prod if r['product_id'] != REMOVE_ASIN]
revs = [r for r in revs if r['product_id'] != REMOVE_ASIN]
print(f'\n[Issue 5] Removed duffle {REMOVE_ASIN}: '
      f'{before_p-len(prod)} product rows, {before_r-len(revs)} review rows removed')

# ── Issue 3: Brand misattributions ────────────────────────────────────────────
BRAND_RULES = [
    ('Safari',     'Safari'),
    ('Skybags',    'Skybags'),
    ('Aristocrat', 'Aristocrat'),
]
print('\n[Issue 3] Brand misattribution fixes:')
fix_count = 0
for r in prod:
    title = r.get('title', '')
    current_brand = r['brand']
    new_brand = None
    for keyword, correct_brand in BRAND_RULES:
        if keyword.lower() in title.lower() and current_brand != correct_brand:
            new_brand = correct_brand
            break
    if new_brand:
        print(f'  {r["product_id"]}  brand: "{current_brand}" → "{new_brand}"  | title: {title[:60]}')
        r['brand'] = new_brand
        fix_count += 1
if fix_count == 0:
    print('  No misattributions found.')

# ── Issue 1: Prices in paise → rupees ─────────────────────────────────────────
print('\n[Issue 1] Price conversions (paise → rupees):')
conv_count = 0
for r in prod:
    sp  = to_float(r.get('selling_price', ''))
    mrp = to_float(r.get('mrp', ''))
    if sp is None or mrp is None:
        continue
    # Heuristic: if selling_price > mrp AND selling_price looks like paise
    # (i.e. sp/100 would be a plausible rupee price < mrp)
    if sp > mrp and (sp / 100) <= mrp:
        new_sp = round(sp / 100, 2)
        print(f'  {r["product_id"]}  selling_price: {sp:.0f} → {new_sp:.2f}  (mrp={mrp:.0f})')
        r['selling_price'] = str(new_sp)
        conv_count += 1
    # Also check mrp in paise
    if mrp > sp * 100 and (mrp / 100) >= sp:
        new_mrp = round(mrp / 100, 2)
        print(f'  {r["product_id"]}  mrp: {mrp:.0f} → {new_mrp:.2f}  (selling_price={sp:.0f})')
        r['mrp'] = str(new_mrp)
        conv_count += 1
if conv_count == 0:
    print('  No price conversions needed.')

# ── Issue 2: Calculate discount_pct ───────────────────────────────────────────
print('\n[Issue 2] Calculating discount_pct...')
disc_calc = 0
disc_skip = 0
for r in prod:
    sp  = to_float(r.get('selling_price', ''))
    mrp = to_float(r.get('mrp', ''))
    if sp is not None and mrp is not None and mrp > 0:
        disc = round((mrp - sp) / mrp * 100, 1)
        r['discount_pct'] = str(disc)
        disc_calc += 1
    else:
        r['discount_pct'] = ''
        disc_skip += 1
print(f'  Calculated: {disc_calc}  |  Skipped (missing price): {disc_skip}')

# ── Issue 4: Missing selling_price for B0G6F1SC7T ─────────────────────────────
missing_sp = [r for r in prod if not str(r.get('selling_price','')).strip()]
print(f'\n[Issue 4] Products with empty selling_price: {len(missing_sp)}')
for r in missing_sp:
    print(f'  {r["product_id"]}  ({r["brand"]})  — left as empty')

# ── Issue 6: Drop reviews with empty/very short review_text ───────────────────
before_rev = len(revs)
revs = [r for r in revs if len(str(r.get('review_text', '')).strip()) >= 5]
dropped = before_rev - len(revs)
print(f'\n[Issue 6] Dropped {dropped} reviews with blank/short text '
      f'({before_rev} → {len(revs)})')

# ── Deduplicate product_ids (keep first) ──────────────────────────────────────
seen_pids = set()
deduped_prod = []
for r in prod:
    if r['product_id'] not in seen_pids:
        seen_pids.add(r['product_id'])
        deduped_prod.append(r)
print(f'\n[Dedup] Products: {len(prod)} → {len(deduped_prod)} (removed {len(prod)-len(deduped_prod)} duplicates)')
prod = deduped_prod

# ── Deduplicate review_ids (keep first) ───────────────────────────────────────
seen_rids = set()
deduped_revs = []
for r in revs:
    if r['review_id'] not in seen_rids:
        seen_rids.add(r['review_id'])
        deduped_revs.append(r)
print(f'[Dedup] Reviews:  {len(revs)} → {len(deduped_revs)} (removed {len(revs)-len(deduped_revs)} duplicates)')
revs = deduped_revs

# ══════════════════════════════════════════════════════════════════════════════
# STEP 3 — VALIDATE
# ══════════════════════════════════════════════════════════════════════════════
sep('STEP 3 — VALIDATION REPORT')

pid_brand_clean = {r['product_id']: r['brand'] for r in prod}

brand_products  = collections.defaultdict(list)
brand_reviews   = collections.defaultdict(int)
for r in prod:
    brand_products[r['brand']].append(r)
for r in revs:
    b = pid_brand_clean.get(r['product_id'], '?')
    brand_reviews[b] += 1

all_brands = ['Safari','Skybags','American Tourister','VIP','Nasher Miles','Aristocrat']

print(f'\n{"Brand":<22} {"Products":>9} {"Reviews":>9} {"AvgPrice":>9} {"AvgDisc%":>9} {"AvgRating":>10}')
print('─'*72)
for b in all_brands:
    plist = brand_products[b]
    rcount = brand_reviews[b]
    prices_b = [to_float(r['selling_price']) for r in plist if to_float(r['selling_price']) is not None]
    discs_b  = [to_float(r['discount_pct'])  for r in plist if to_float(r['discount_pct'])  is not None]
    stars_b  = [to_float(r['star_rating'])   for r in plist if to_float(r['star_rating'])   is not None]
    avg_p = f'{sum(prices_b)/len(prices_b):.0f}' if prices_b else 'N/A'
    avg_d = f'{sum(discs_b)/len(discs_b):.1f}%' if discs_b else 'N/A'
    avg_s = f'{sum(stars_b)/len(stars_b):.2f}' if stars_b else 'N/A'
    print(f'{b:<22} {len(plist):>9} {rcount:>9} {avg_p:>9} {avg_d:>9} {avg_s:>10}')

print('─'*72)
total_p = sum(len(v) for v in brand_products.values())
total_r = sum(brand_reviews.values())
print(f'{"TOTAL":<22} {total_p:>9} {total_r:>9}')

# Price range per brand
print(f'\n{"Brand":<22} {"Min Price":>10} {"Max Price":>10} {"Avg Price":>10}')
print('─'*55)
for b in all_brands:
    prices_b = [to_float(r['selling_price']) for r in brand_products[b] if to_float(r['selling_price']) is not None]
    if prices_b:
        print(f'{b:<22} {min(prices_b):>10.0f} {max(prices_b):>10.0f} {sum(prices_b)/len(prices_b):>10.0f}')
    else:
        print(f'{b:<22} {"N/A":>10}')

# Remaining issues
print('\n── Remaining data quality notes ──')
no_sp = [r for r in prod if not str(r.get('selling_price','')).strip()]
no_mrp = [r for r in prod if not str(r.get('mrp','')).strip()]
print(f'  Products with no selling_price : {len(no_sp)}')
print(f'  Products with no mrp           : {len(no_mrp)}')
neg_disc = [r for r in prod if to_float(r.get('discount_pct','')) is not None and to_float(r['discount_pct']) < 0]
print(f'  Products with negative discount: {len(neg_disc)}')
for r in neg_disc:
    print(f'    {r["product_id"]}  sp={r["selling_price"]}  mrp={r["mrp"]}  disc={r["discount_pct"]}')

# ══════════════════════════════════════════════════════════════════════════════
# STEP 4 — SAVE
# ══════════════════════════════════════════════════════════════════════════════
sep('STEP 4 — SAVE')

save('products_clean.csv', prod, p_fields)
save('reviews_clean.csv',  revs, r_fields)
print(f'\n  ✅ products_clean.csv  → {len(prod)} rows')
print(f'  ✅ reviews_clean.csv   → {len(revs)} rows')
print(f'\n  Originals untouched: products.csv ({len(products)} rows), reviews.csv ({len(reviews)} rows)')

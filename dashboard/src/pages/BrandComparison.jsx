import { useState, useMemo } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend, ZAxis
} from 'recharts'
import data from '../data/final_analysis.json'
import { BRAND_COLORS, sentimentColor, fmt, formatDateLabel } from '../components/constants'
import PillTag from '../components/PillTag'
import AspectBar from '../components/AspectBar'

const ALL_BRANDS = data.metadata.brands
const PAGE = { initial: { opacity: 0, y: 16 }, animate: { opacity: 1, y: 0 }, exit: { opacity: 0, y: -8 }, transition: { duration: 0.3 } }
const DEFAULT_DIRECTIONS = {
  brand: 'asc',
  avgPrice: 'asc',
  discountPct: 'desc',
  avgRating: 'desc',
  sentiment: 'desc',
  vfm: 'desc',
  positioning: 'desc',
  topComplaint: 'asc',
}
const SORT_OPTIONS = [
  { label: 'Sentiment Score', key: 'sentiment' },
  { label: 'Avg Price', key: 'avgPrice' },
  { label: 'Discount %', key: 'discountPct' },
  { label: 'Rating', key: 'avgRating' },
  { label: 'Value for Money', key: 'vfm' },
]
const TABLE_COLUMNS = [
  { label: 'Brand', key: 'brand' },
  { label: 'Avg Price', key: 'avgPrice' },
  { label: 'Discount %', key: 'discountPct' },
  { label: 'Avg Rating', key: 'avgRating' },
  { label: 'Sentiment', key: 'sentiment' },
  { label: 'VFM', key: 'vfm' },
  { label: 'Positioning', key: 'positioning' },
  { label: 'Top Complaint', key: 'topComplaint' },
]

const CustomTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null
  const d = payload[0]?.payload
  return (
    <div style={{ background: 'var(--bg-elevated)', border: '1px solid var(--border)', borderRadius: 8, padding: '0.75rem' }}>
      <div className="syne" style={{ color: BRAND_COLORS[d?.brand], fontWeight: 700, marginBottom: 4 }}>{d?.brand}</div>
      <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Price: ₹{fmt(d?.price)}</div>
      <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Sentiment: {d?.sentiment}/10</div>
      <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>Reviews: {d?.reviews}</div>
    </div>
  )
}

function getSortValue(brand, key, results) {
  const result = results[brand]
  const positioningRank = { budget: 0, 'mid-range': 1, premium: 2 }

  if (key === 'brand') return brand
  if (key === 'avgPrice') return result?.pricing?.avg_price ?? Number.NEGATIVE_INFINITY
  if (key === 'discountPct') return result?.pricing?.avg_discount ?? Number.NEGATIVE_INFINITY
  if (key === 'avgRating') return result?.ratings?.avg_rating ?? Number.NEGATIVE_INFINITY
  if (key === 'sentiment') return result?.sentiment?.brand_sentiment_score ?? Number.NEGATIVE_INFINITY
  if (key === 'vfm') return result?.sentiment?.value_for_money_score ?? Number.NEGATIVE_INFINITY
  if (key === 'positioning') return positioningRank[result?.sentiment?.positioning] ?? Number.NEGATIVE_INFINITY
  if (key === 'topComplaint') return result?.sentiment?.brand_top_complaints?.[0] || ''
  return ''
}

function sortBrands(brands, sortKey, direction, results) {
  const order = direction === 'asc' ? 1 : -1

  return [...brands].sort((a, b) => {
    const left = getSortValue(a, sortKey, results)
    const right = getSortValue(b, sortKey, results)

    if (typeof left === 'string' || typeof right === 'string') {
      return String(left).localeCompare(String(right)) * order
    }

    return (left - right) * order
  })
}

export default function BrandComparison() {
  const [selected, setSelected] = useState(new Set(ALL_BRANDS))
  const [tableSort, setTableSort] = useState({ key: 'sentiment', direction: 'desc' })
  const results = data.brand_results
  const analysisDate = formatDateLabel(data.metadata.generated_at)

  const filtered = useMemo(() => ALL_BRANDS.filter(b => selected.has(b)), [selected])
  const sorted = useMemo(
    () => sortBrands(filtered, tableSort.key, tableSort.direction, results),
    [filtered, tableSort, results],
  )

  // Radar data
  const radarMeta = [
    { key: 'brand_sentiment_score', label: 'Sentiment', max: 10 },
    { key: 'value_for_money_score', label: 'VFM', max: 10 },
    { key: 'avg_rating', label: 'Rating', max: 5, src: 'ratings' },
    { key: 'durability', label: 'Durability', max: 10, src: 'aspects' },
    { key: 'wheels', label: 'Wheels', max: 10, src: 'aspects' },
    { key: 'handle', label: 'Handle', max: 10, src: 'aspects' },
  ]
  const radarData = radarMeta.map(m => {
    const entry = { subject: m.label }
    filtered.forEach(b => {
      const r = results[b]
      let v
      if (m.src === 'ratings') v = r?.ratings?.[m.key]
      else if (m.src === 'aspects') v = r?.sentiment?.aspect_scores?.[m.key]
      else v = r?.sentiment?.[m.key]
      entry[b] = v != null ? (v / m.max) * 10 : 0
    })
    return entry
  })

  // Scatter data
  const scatterData = filtered.map(b => ({
    brand: b,
    price: results[b]?.pricing?.avg_price,
    sentiment: results[b]?.sentiment?.brand_sentiment_score,
    reviews: results[b]?.ratings?.total_reviews,
  }))

  const toggleBrand = (b) => {
    const n = new Set(selected)
    if (n.has(b)) { if (n.size > 1) n.delete(b) } else n.add(b)
    setSelected(n)
  }

  const applySortKey = (key) => {
    setTableSort((prev) => ({
      key,
      direction: prev.key === key ? prev.direction : DEFAULT_DIRECTIONS[key] || 'desc',
    }))
  }

  const handleTableSort = (key) => {
    setTableSort((prev) => ({
      key,
      direction: prev.key === key
        ? (prev.direction === 'asc' ? 'desc' : 'asc')
        : (DEFAULT_DIRECTIONS[key] || 'desc'),
    }))
  }

  return (
    <motion.div {...PAGE} className="app-page">
      <div className="page-hero">
        <h2 className="page-title">Brand Comparison</h2>
        <p className="page-subtitle">Filter, sort and compare brands head to head · {analysisDate}</p>
      </div>

      {/* Filter bar */}
      <div className="dashboard-card" style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'center', marginBottom: '2rem', padding: '1rem' }}>
        <span style={{ fontSize: 11, color: 'var(--text-secondary)', letterSpacing: '0.08em' }}>BRANDS</span>
        {ALL_BRANDS.map(b => (
          <button key={b} type="button" aria-pressed={selected.has(b)} onClick={() => toggleBrand(b)} style={{
            background: selected.has(b) ? `${BRAND_COLORS[b]}22` : 'transparent',
            color: selected.has(b) ? BRAND_COLORS[b] : 'var(--text-secondary)',
            border: `1px solid ${selected.has(b) ? BRAND_COLORS[b] : 'var(--border)'}`,
            borderRadius: 20, padding: '4px 14px', fontSize: 12, cursor: 'pointer',
            fontFamily: "'DM Mono', monospace", transition: 'all 0.15s',
          }}>
            {b}
          </button>
        ))}
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span style={{ fontSize: 11, color: 'var(--text-secondary)' }}>SORT</span>
          <select value={tableSort.key} onChange={e => applySortKey(e.target.value)}
            style={{ background: 'var(--bg-elevated)', border: '1px solid var(--border)', color: 'var(--text-primary)', borderRadius: 6, padding: '4px 10px', fontSize: 12, fontFamily: "'DM Mono', monospace", cursor: 'pointer' }}>
            {SORT_OPTIONS.map((option) => <option key={option.key} value={option.key}>{option.label}</option>)}
          </select>
        </div>
      </div>

      {/* Comparison Table */}
      <section style={{ marginBottom: '2.5rem' }}>
        <h3 className="section-heading">COMPARISON TABLE</h3>
        <div className="table-shell dashboard-card">
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--border)' }}>
                {TABLE_COLUMNS.map((column) => (
                  <th key={column.key} onClick={() => handleTableSort(column.key)}
                    style={{ padding: '0.75rem 1rem', textAlign: 'left', color: 'var(--text-secondary)', fontSize: 10, letterSpacing: '0.08em', cursor: 'pointer', userSelect: 'none',
                      background: tableSort.key === column.key ? 'var(--bg-elevated)' : 'transparent' }}>
                    {column.label.toUpperCase()} {tableSort.key === column.key ? (tableSort.direction === 'asc' ? '↑' : '↓') : ''}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              <AnimatePresence>
                {sorted.map((b, i) => {
                  const r = results[b]
                  const sc = r?.sentiment?.brand_sentiment_score
                  return (
                    <motion.tr key={b}
                      initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: i * 0.05 }}
                      style={{ borderBottom: '1px solid var(--border)', transition: 'background 0.15s' }}
                      onMouseEnter={e => e.currentTarget.style.background = 'var(--bg-elevated)'}
                      onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
                    >
                      <td style={{ padding: '0.75rem 1rem' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                          <span style={{ width: 8, height: 8, borderRadius: '50%', background: BRAND_COLORS[b] }} />
                          <span className="syne" style={{ fontWeight: 700, color: BRAND_COLORS[b] }}>{b}</span>
                        </div>
                      </td>
                      <td style={{ padding: '0.75rem 1rem', color: 'var(--text-primary)' }}>₹{fmt(r?.pricing?.avg_price)}</td>
                      <td style={{ padding: '0.75rem 1rem', color: 'var(--accent-secondary)' }}>{r?.pricing?.avg_discount?.toFixed(1)}%</td>
                      <td style={{ padding: '0.75rem 1rem', color: 'var(--text-primary)' }}>★ {r?.ratings?.avg_rating?.toFixed(2)}</td>
                      <td style={{ padding: '0.75rem 1rem' }}>
                        <span style={{ color: sentimentColor(sc), fontWeight: 700, fontSize: 14 }}>{sc?.toFixed(1)}</span>
                        <span style={{ color: 'var(--text-secondary)' }}>/10</span>
                      </td>
                      <td style={{ padding: '0.75rem 1rem', color: 'var(--text-primary)' }}>{r?.sentiment?.value_for_money_score?.toFixed(1)}</td>
                      <td style={{ padding: '0.75rem 1rem' }}>
                        <PillTag text={r?.sentiment?.positioning || 'unknown'} variant="neutral" />
                      </td>
                      <td style={{ padding: '0.75rem 1rem', color: 'var(--negative)', maxWidth: 160, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {r?.sentiment?.brand_top_complaints?.[0] || '—'}
                      </td>
                    </motion.tr>
                  )
                })}
              </AnimatePresence>
            </tbody>
          </table>
        </div>
      </section>

      {/* Radar + Scatter side by side */}
      <div className="dashboard-grid dashboard-grid--two-up" style={{ marginBottom: '2.5rem' }}>
        <section>
          <h3 className="section-heading">RADAR — MULTI-DIMENSION COMPARISON</h3>
          <div className="dashboard-card" style={{ padding: '1.5rem' }}>
            <ResponsiveContainer width="100%" height={320}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="var(--border)" />
                <PolarAngleAxis dataKey="subject" tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} />
                <PolarRadiusAxis domain={[0, 10]} tick={false} axisLine={false} />
                {filtered.map(b => (
                  <Radar key={b} name={b} dataKey={b} stroke={BRAND_COLORS[b]} fill={BRAND_COLORS[b]} fillOpacity={0.08} strokeWidth={2} dot={false} />
                ))}
                <Legend formatter={v => <span style={{ color: BRAND_COLORS[v], fontSize: 11 }}>{v}</span>} />
                <Tooltip content={({ active, payload }) => active && payload?.length ? (
                  <div style={{ background: 'var(--bg-elevated)', border: '1px solid var(--border)', borderRadius: 8, padding: '0.5rem 0.75rem', fontSize: 11 }}>
                    {payload.map(p => <div key={p.name} style={{ color: BRAND_COLORS[p.name] }}>{p.name}: {p.value?.toFixed(1)}</div>)}
                  </div>
                ) : null} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section>
          <h3 className="section-heading">SENTIMENT vs PRICE (SIZE = REVIEWS)</h3>
          <div className="dashboard-card" style={{ padding: '1.5rem' }}>
            <ResponsiveContainer width="100%" height={320}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="price" type="number" name="Price" tickFormatter={v => `₹${(v/1000).toFixed(1)}k`} tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} axisLine={false} tickLine={false} label={{ value: 'Avg Price', position: 'bottom', fill: 'var(--text-secondary)', fontSize: 11 }} />
                <YAxis dataKey="sentiment" type="number" name="Sentiment" domain={[0, 10]} tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} axisLine={false} tickLine={false} label={{ value: 'Sentiment Score', angle: -90, position: 'insideLeft', fill: 'var(--text-secondary)', fontSize: 11 }} />
                <ZAxis dataKey="reviews" range={[60, 400]} />
                <Tooltip content={<CustomTooltip />} cursor={{ strokeDasharray: '3 3' }} />
                {filtered.map(b => (
                  <Scatter key={b} name={b} data={scatterData.filter(d => d.brand === b)} fill={BRAND_COLORS[b]} opacity={0.85}>
                  </Scatter>
                ))}
              </ScatterChart>
            </ResponsiveContainer>
            {/* Brand labels manual */}
            <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', marginTop: '0.5rem', justifyContent: 'center' }}>
              {filtered.map(b => (
                <span key={b} style={{ fontSize: 11, color: BRAND_COLORS[b], display: 'flex', alignItems: 'center', gap: 4 }}>
                  <span style={{ width: 8, height: 8, borderRadius: '50%', background: BRAND_COLORS[b], display: 'inline-block' }} />{b}
                </span>
              ))}
            </div>
          </div>
        </section>
      </div>

      {/* Brand detail cards */}
      <section>
        <h3 className="section-heading">BRAND DEEP DIVE</h3>
        <div className="dashboard-grid dashboard-grid--cards">
          {filtered.map((b, i) => {
            const r = results[b]
            const sent = r?.sentiment
            return (
              <motion.div key={b} className="dashboard-card" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.08 }}
                style={{ padding: '1.25rem' }}>
                <div className="syne" style={{ fontSize: '1.5rem', fontWeight: 700, color: BRAND_COLORS[b], marginBottom: '0.75rem' }}>{b}</div>
                <p style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.7, marginBottom: '1rem' }}>{sent?.brand_summary}</p>
                <div style={{ marginBottom: '0.75rem' }}>
                  <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '0.4rem' }}>✓ PRAISES</div>
                  {(sent?.brand_top_praises || []).map((p, pi) => (
                    <div key={pi} style={{ fontSize: 12, color: 'var(--positive)', padding: '2px 0' }}>✓ {p}</div>
                  ))}
                </div>
                <div style={{ marginBottom: '0.75rem' }}>
                  <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '0.4rem' }}>✕ COMPLAINTS</div>
                  {(sent?.brand_top_complaints || []).map((c, ci) => (
                    <div key={ci} style={{ fontSize: 12, color: 'var(--negative)', padding: '2px 0' }}>✕ {c}</div>
                  ))}
                </div>
                {sent?.anomalies?.length > 0 && (
                  <div style={{ marginBottom: '0.75rem' }}>
                    <div style={{ fontSize: 10, color: 'var(--neutral)', letterSpacing: '0.08em', marginBottom: '0.4rem' }}>⚠ ANOMALIES</div>
                    {sent.anomalies.map((a, ai) => (
                      <div key={ai} style={{ fontSize: 12, color: 'var(--neutral)', padding: '2px 0' }}>⚠ {a}</div>
                    ))}
                  </div>
                )}
                <div style={{ paddingTop: '0.75rem', borderTop: '1px solid var(--border)' }}>
                  <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '0.5rem' }}>ASPECT SCORES</div>
                  {Object.entries(sent?.aspect_scores || {}).map(([k, v]) => (
                    <AspectBar key={k} label={k.replace(/_/g, ' ')} value={v} />
                  ))}
                </div>
              </motion.div>
            )
          })}
        </div>
      </section>
    </motion.div>
  )
}

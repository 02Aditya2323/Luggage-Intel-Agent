import { useState, useMemo } from 'react'
import { motion } from 'framer-motion'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import data from '../data/final_analysis.json'
import { BRAND_COLORS, sentimentColor, fmt, formatModelLabel } from '../components/constants'
import SentimentBadge from '../components/SentimentBadge'

const PAGE = { initial: { opacity: 0, y: 16 }, animate: { opacity: 1, y: 0 }, exit: { opacity: 0, y: -8 }, transition: { duration: 0.3 } }
const ALL_BRANDS = data.metadata.brands

function GaugeArc({ score }) {
  const pct = score / 10
  const radius = 70, stroke = 14, cx = 90, cy = 90
  const circ = Math.PI * radius
  const dash = pct * circ
  const color = sentimentColor(score)
  return (
    <svg width={180} height={110} style={{ display: 'block', margin: '0 auto' }}>
      <path d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`} fill="none" stroke="var(--border)" strokeWidth={stroke} strokeLinecap="round" />
      <path d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`} fill="none" stroke={color} strokeWidth={stroke} strokeLinecap="round"
        strokeDasharray={`${dash} ${circ}`} style={{ transition: 'stroke-dasharray 0.8s ease' }} />
      <text x={cx} y={cy - 10} textAnchor="middle" fill={color} fontFamily="Syne" fontWeight="800" fontSize="28">{score?.toFixed(1)}</text>
      <text x={cx} y={cy + 8} textAnchor="middle" fill="var(--text-secondary)" fontFamily="DM Mono" fontSize="11">/ 10 SENTIMENT</text>
    </svg>
  )
}

export default function ProductDrilldown() {
  const [selectedBrand, setSelectedBrand] = useState(ALL_BRANDS[0])
  const [selectedPid, setSelectedPid] = useState(null)
  const results = data.brand_results
  const modelLabel = formatModelLabel(data.metadata.model)

  const brandProducts = useMemo(() => results[selectedBrand]?.products || [], [selectedBrand, results])
  const productsWithSentiment = useMemo(() => brandProducts.filter(p => p.sentiment && !p.sentiment.error), [brandProducts])

  // Auto-select first product when brand changes
  const currentPid = selectedPid && brandProducts.find(p => p.product_id === selectedPid) ? selectedPid : productsWithSentiment[0]?.product_id
  const product = brandProducts.find(p => p.product_id === currentPid)
  const sent = product?.sentiment

  const brandColor = BRAND_COLORS[selectedBrand]

  // Aspect chart data
  const aspectData = sent?.aspect_scores
    ? Object.entries(sent.aspect_scores).filter(([, v]) => v != null).map(([k, v]) => ({
        name: k.replace(/_/g, ' '), value: v,
        color: v >= 7 ? 'var(--positive)' : v >= 4 ? 'var(--neutral)' : 'var(--negative)'
      }))
    : []

  return (
    <motion.div {...PAGE} className="app-page">
      <div className="page-hero">
        <h2 className="page-title">Product Drilldown</h2>
        <p className="page-subtitle">Deep dive into per-product sentiment and metrics</p>
      </div>

      {/* Selectors */}
      <div className="dashboard-grid dashboard-grid--selectors" style={{ marginBottom: '2rem' }}>
        <div>
          <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '0.4rem' }}>BRAND</div>
          <select value={selectedBrand} onChange={e => { setSelectedBrand(e.target.value); setSelectedPid(null) }}
            style={{ width: '100%', background: 'var(--bg-card)', border: '1px solid var(--border)', color: 'var(--text-primary)', borderRadius: 8, padding: '0.6rem 0.75rem', fontSize: 13, fontFamily: "'DM Mono', monospace", cursor: 'pointer' }}>
            {ALL_BRANDS.map(b => <option key={b}>{b}</option>)}
          </select>
        </div>
        <div>
          <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '0.4rem' }}>PRODUCT</div>
          <select value={currentPid || ''} onChange={e => setSelectedPid(e.target.value)}
            style={{ width: '100%', background: 'var(--bg-card)', border: '1px solid var(--border)', color: 'var(--text-primary)', borderRadius: 8, padding: '0.6rem 0.75rem', fontSize: 13, fontFamily: "'DM Mono', monospace", cursor: 'pointer' }}>
            {productsWithSentiment.map(p => (
              <option key={p.product_id} value={p.product_id}>{p.title?.slice(0, 70)}{p.title?.length > 70 ? '…' : ''}</option>
            ))}
          </select>
        </div>
      </div>

      {product && sent && (
        <>
          {/* Product header */}
          <div className="dashboard-card" style={{ border: `1px solid ${brandColor}44`, padding: '1.5rem', marginBottom: '1.5rem' }}>
            <h3 className="syne" style={{ fontSize: 17, fontWeight: 700, marginBottom: '0.75rem', lineHeight: 1.4, color: 'var(--text-primary)' }}>
              {product.title}
            </h3>
            <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', alignItems: 'center' }}>
              <div>
                <span className="syne" style={{ fontSize: 24, fontWeight: 800, color: brandColor }}>₹{fmt(product.price)}</span>
                {product.mrp && <span style={{ fontSize: 14, color: 'var(--text-secondary)', textDecoration: 'line-through', marginLeft: '0.5rem' }}>₹{fmt(product.mrp)}</span>}
                {product.discount_pct && (
                  <span style={{ marginLeft: '0.5rem', background: 'rgba(0,212,170,0.12)', color: 'var(--positive)', border: '1px solid rgba(0,212,170,0.3)', borderRadius: 6, padding: '1px 8px', fontSize: 12 }}>
                    {product.discount_pct?.toFixed(0)}% off
                  </span>
                )}
              </div>
              <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
                ★ <span style={{ color: 'var(--text-primary)' }}>{product.rating?.toFixed(1)}</span> · {product.review_count} reviews
              </div>
              <SentimentBadge label={sent.sentiment_label} score={sent.sentiment_score} />
            </div>
          </div>

          {/* Gauge + summary */}
          <div className="dashboard-grid dashboard-grid--product-summary" style={{ marginBottom: '1.5rem' }}>
            <div className="dashboard-card" style={{ padding: '1.25rem', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
              <GaugeArc score={sent.sentiment_score} />
              <div style={{ marginTop: '0.5rem', textAlign: 'center' }}>
                <SentimentBadge label={sent.sentiment_label} score={sent.sentiment_score} />
              </div>
            </div>
            <div className="dashboard-card" style={{ padding: '1.25rem' }}>
              <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '0.5rem' }}>SUMMARY</div>
              <p style={{ fontSize: 14, color: 'var(--text-primary)', lineHeight: 1.8 }}>{sent.summary}</p>
              <div style={{ marginTop: '1rem', fontSize: 11, color: 'var(--text-secondary)' }}>
                Based on {sent.review_count_used} reviews analyzed by {modelLabel}
              </div>
            </div>
          </div>

          {/* Praises + complaints */}
          <div className="dashboard-grid dashboard-grid--two-up" style={{ marginBottom: '1.5rem' }}>
            <div className="dashboard-card" style={{ padding: '1.25rem' }}>
              <div style={{ fontSize: 10, color: 'var(--positive)', letterSpacing: '0.08em', marginBottom: '0.75rem' }}>👍 TOP PRAISES</div>
              {(sent.top_praises || []).map((praise, i) => (
                <motion.div key={i} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.08 }}
                  style={{ background: 'rgba(0,212,170,0.06)', border: '1px solid rgba(0,212,170,0.15)', borderRadius: 8, padding: '0.6rem 0.85rem', marginBottom: '0.5rem', fontSize: 13, color: 'var(--positive)' }}>
                  ✓ {praise}
                </motion.div>
              ))}
            </div>
            <div className="dashboard-card" style={{ padding: '1.25rem' }}>
              <div style={{ fontSize: 10, color: 'var(--negative)', letterSpacing: '0.08em', marginBottom: '0.75rem' }}>👎 TOP COMPLAINTS</div>
              {(sent.top_complaints || []).map((c, i) => (
                <motion.div key={i} initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.08 }}
                  style={{ background: 'rgba(255,71,87,0.06)', border: '1px solid rgba(255,71,87,0.15)', borderRadius: 8, padding: '0.6rem 0.85rem', marginBottom: '0.5rem', fontSize: 13, color: 'var(--negative)' }}>
                  ✕ {c}
                </motion.div>
              ))}
            </div>
          </div>

          {/* Aspect bars chart */}
          <div className="dashboard-card" style={{ padding: '1.25rem', marginBottom: '1.5rem' }}>
            <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '1rem' }}>ASPECT SCORES</div>
            {aspectData.length > 0 ? (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={aspectData} layout="vertical" barCategoryGap="30%">
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal={false} />
                  <XAxis type="number" domain={[0, 10]} tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis type="category" dataKey="name" tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} axisLine={false} tickLine={false} width={90} />
                  <Tooltip cursor={{ fill: 'rgba(240, 240, 245, 0.035)' }} content={({ active, payload }) => active && payload?.length ? (
                    <div style={{ background: 'var(--bg-elevated)', border: '1px solid var(--border)', borderRadius: 8, padding: '0.5rem 0.75rem', fontSize: 12 }}>
                      <div style={{ color: payload[0]?.payload?.color }}>{payload[0]?.name}: {payload[0]?.value}/10</div>
                    </div>
                  ) : null} />
                  <Bar dataKey="value" name="Score" radius={[0, 4, 4, 0]}>
                    {aspectData.map((e, i) => <Cell key={i} fill={e.color} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ color: 'var(--text-secondary)', fontSize: 13, padding: '1rem 0' }}>No aspect scores available.</div>
            )}
          </div>

          {/* Other products in brand */}
          <div className="table-shell dashboard-card">
            <div style={{ padding: '0.75rem 1.25rem', borderBottom: '1px solid var(--border)', fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em' }}>
              OTHER {selectedBrand.toUpperCase()} PRODUCTS — CLICK TO SELECT
            </div>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border)', background: 'var(--bg-elevated)' }}>
                  {['Title', 'Price', 'Rating', 'Sentiment'].map(col => (
                    <th key={col} style={{ padding: '0.6rem 1rem', textAlign: 'left', color: 'var(--text-secondary)', fontSize: 10, letterSpacing: '0.06em' }}>{col.toUpperCase()}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {productsWithSentiment.map((p) => (
                  <tr key={p.product_id} onClick={() => setSelectedPid(p.product_id)}
                    style={{ borderBottom: '1px solid var(--border)', cursor: 'pointer', background: p.product_id === currentPid ? `${brandColor}10` : 'transparent', transition: 'background 0.15s' }}
                    onMouseEnter={e => { if (p.product_id !== currentPid) e.currentTarget.style.background = 'var(--bg-elevated)' }}
                    onMouseLeave={e => { e.currentTarget.style.background = p.product_id === currentPid ? `${brandColor}10` : 'transparent' }}>
                    <td style={{ padding: '0.6rem 1rem', color: p.product_id === currentPid ? brandColor : 'var(--text-primary)', maxWidth: 300, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {p.title?.slice(0, 55)}{p.title?.length > 55 ? '…' : ''}
                    </td>
                    <td style={{ padding: '0.6rem 1rem', color: 'var(--text-secondary)' }}>₹{fmt(p.price)}</td>
                    <td style={{ padding: '0.6rem 1rem', color: 'var(--text-secondary)' }}>★ {p.rating?.toFixed(1)}</td>
                    <td style={{ padding: '0.6rem 1rem', color: sentimentColor(p.sentiment?.sentiment_score), fontWeight: 600 }}>
                      {p.sentiment?.sentiment_score?.toFixed(1) ?? '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {!product && (
        <div style={{ color: 'var(--text-secondary)', fontSize: 14, textAlign: 'center', padding: '3rem' }}>
          No products with sentiment data found for this brand.
        </div>
      )}
    </motion.div>
  )
}

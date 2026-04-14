import { motion } from 'framer-motion'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell, LabelList
} from 'recharts'
import data from '../data/final_analysis.json'
import StatCard from '../components/StatCard'
import BrandCard from '../components/BrandCard'
import { BRAND_COLORS, fmt, formatDateLabel } from '../components/constants'

const PAGE = { initial: { opacity: 0, y: 16 }, animate: { opacity: 1, y: 0 }, exit: { opacity: 0, y: -8 }, transition: { duration: 0.3 } }

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background: 'var(--bg-elevated)', border: '1px solid var(--border)', borderRadius: 8, padding: '0.75rem 1rem', fontSize: 12 }}>
      <div style={{ color: 'var(--text-secondary)', marginBottom: 4 }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ color: p.color || 'var(--text-primary)' }}>
          {p.name}: {typeof p.value === 'number' ? (p.name?.includes('%') ? `${p.value.toFixed(1)}%` : `₹${fmt(p.value)}`) : p.value}
        </div>
      ))}
    </div>
  )
}

export default function Overview() {
  const brands = data.metadata.brands
  const results = data.brand_results
  const analysisDate = formatDateLabel(data.metadata.generated_at)

  // Avg sentiment across brands
  const avgSentiment = (
    brands.reduce((s, b) => s + (results[b]?.sentiment?.brand_sentiment_score || 0), 0) / brands.length
  ).toFixed(1)

  // Pricing chart data
  const pricingData = brands.map(b => ({
    brand: b.split(' ')[0],
    fullBrand: b,
    price: results[b]?.pricing?.avg_price,
    mrp: results[b]?.pricing?.avg_mrp,
  }))

  // Discount chart data
  const discountData = [...brands]
    .sort((a, b) => (results[b]?.pricing?.avg_discount || 0) - (results[a]?.pricing?.avg_discount || 0))
    .map(b => ({
      brand: b.split(' ')[0],
      fullBrand: b,
      discount: results[b]?.pricing?.avg_discount,
    }))

  return (
    <motion.div {...PAGE} className="app-page">
      {/* Page title */}
      <div className="page-hero">
        <h2 className="page-title">Market Overview</h2>
        <p className="page-subtitle">Amazon India luggage competitive landscape · {analysisDate}</p>
      </div>

      {/* Stat Bar */}
      <div className="dashboard-grid dashboard-grid--stats" style={{ marginBottom: '2rem' }}>
        <StatCard index={0} label="Brands Tracked" value={brands.length} accent="var(--accent-primary)" />
        <StatCard index={1} label="Products Analyzed" value={data.metadata.total_products} accent="var(--accent-secondary)" />
        <StatCard index={2} label="Reviews Processed" value={data.metadata.total_reviews.toLocaleString()} accent="var(--accent-warning)" />
        <StatCard index={3} label="Avg Sentiment Score" value={`${avgSentiment}/10`} sub="across all brands" accent="var(--neutral)" />
      </div>

      {/* Brand Scorecards */}
      <section style={{ marginBottom: '2.5rem' }}>
        <h3 className="section-heading">BRAND SENTIMENT SCORECARDS</h3>
        <div className="dashboard-grid dashboard-grid--cards">
          {brands.map((b, i) => results[b] && (
            <BrandCard key={b} brand={b} data={results[b]} index={i} />
          ))}
        </div>
      </section>

      {/* Pricing Chart */}
      <section style={{ marginBottom: '2.5rem' }}>
        <h3 className="section-heading">PRICING OVERVIEW — AVG PRICE vs MRP</h3>
        <div className="dashboard-card" style={{ padding: '1.5rem' }}>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={pricingData} barCategoryGap="30%" barGap={4}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
              <XAxis dataKey="brand" tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} axisLine={false} tickLine={false} />
              <YAxis tickFormatter={v => `₹${(v/1000).toFixed(0)}k`} tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(240, 240, 245, 0.045)' }} />
              <Bar dataKey="mrp" name="Avg MRP" fill="var(--border)" radius={[4,4,0,0]}>
                {pricingData.map((e) => (
                  <Cell key={e.fullBrand} fill={`${BRAND_COLORS[e.fullBrand]}22`} stroke={BRAND_COLORS[e.fullBrand]} strokeWidth={1} />
                ))}
              </Bar>
              <Bar dataKey="price" name="Avg Price" radius={[4,4,0,0]}>
                {pricingData.map((e) => (
                  <Cell key={e.fullBrand} fill={BRAND_COLORS[e.fullBrand]} />
                ))}
                <LabelList dataKey="price" position="top" formatter={v => `₹${fmt(v)}`} style={{ fontSize: 10, fill: 'var(--text-secondary)' }} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <div className="chart-legend" style={{ marginTop: '0.5rem' }}>
            {brands.map(b => (
              <div key={b} style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: 11, color: 'var(--text-secondary)' }}>
                <span style={{ width: 10, height: 10, borderRadius: 2, background: BRAND_COLORS[b] }} />
                {b}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Discount Chart */}
      <section>
        <h3 className="section-heading">AVERAGE DISCOUNT % BY BRAND</h3>
        <div className="dashboard-card" style={{ padding: '1.5rem' }}>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={discountData} layout="vertical" barCategoryGap="35%">
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal={false} />
              <XAxis type="number" tickFormatter={v => `${v}%`} tick={{ fill: 'var(--text-secondary)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="brand" tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} axisLine={false} tickLine={false} width={80} />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(240, 240, 245, 0.04)' }} />
              <Bar dataKey="discount" name="Avg Discount%" radius={[0,4,4,0]}>
                {discountData.map((e) => (
                  <Cell key={e.fullBrand} fill={BRAND_COLORS[e.fullBrand]} />
                ))}
                <LabelList dataKey="discount" position="right" formatter={v => `${v?.toFixed(1)}%`} style={{ fontSize: 11, fill: 'var(--text-secondary)' }} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>
    </motion.div>
  )
}

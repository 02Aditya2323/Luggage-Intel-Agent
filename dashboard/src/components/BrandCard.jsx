import { motion } from 'framer-motion'
import { BRAND_COLORS, sentimentColor, fmt } from './constants'
import PillTag from './PillTag'
import AspectBar from './AspectBar'

export default function BrandCard({ brand, data, index = 0 }) {
  const sent = data.sentiment
  const price = data.pricing
  const score = sent?.brand_sentiment_score
  const brandColor = BRAND_COLORS[brand] || 'var(--accent-primary)'

  return (
    <motion.div
      className="dashboard-card"
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.07, duration: 0.4 }}
      whileHover={{ boxShadow: `0 0 0 1px ${brandColor}40` }}
      style={{
        borderRadius: 14,
        padding: '1.25rem',
        display: 'flex',
        flexDirection: 'column',
        gap: '0.75rem',
        transition: 'box-shadow 0.2s ease',
      }}
    >
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: 4 }}>
            <span style={{ width: 10, height: 10, borderRadius: '50%', background: brandColor, display: 'inline-block' }} />
            <h3 className="syne" style={{ fontSize: '2rem', fontWeight: 800, color: brandColor }}>{brand}</h3>
          </div>
          <div style={{ fontSize: 13, color: 'var(--text-secondary)' }}>
            {data.ratings.total_products} products · {data.ratings.total_reviews} reviews
          </div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <div className="syne" style={{ fontSize: 48, fontWeight: 800, color: sentimentColor(score), lineHeight: 1 }}>
            {score?.toFixed(1) ?? 'N/A'}
          </div>
          <div style={{ fontSize: 12, color: 'var(--text-secondary)' }}>/10 sentiment</div>
        </div>
      </div>

      {/* Sentiment bar */}
      <div style={{ height: 4, background: 'var(--border)', borderRadius: 2 }}>
        <div style={{
          width: `${((score || 0) / 10) * 100}%`,
          height: '100%',
          background: sentimentColor(score),
          borderRadius: 2,
          transition: 'width 0.6s ease',
        }} />
      </div>

      {/* Badges row */}
      <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', alignItems: 'center' }}>
        <PillTag text={sent?.positioning || 'unknown'} variant="neutral" />
        <span style={{ fontSize: 11, color: 'var(--text-secondary)', background: 'var(--bg-elevated)', border: '1px solid var(--border)', borderRadius: 6, padding: '2px 10px' }}>
          VFM {sent?.value_for_money_score?.toFixed(1)}/10
        </span>
        <span style={{ fontSize: 11, color: 'var(--text-secondary)', background: 'var(--bg-elevated)', border: '1px solid var(--border)', borderRadius: 6, padding: '2px 10px' }}>
          ★ {data.ratings.avg_rating?.toFixed(2)}
        </span>
      </div>

      {/* Praises */}
      <div>
        <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '0.3rem' }}>TOP PRAISES</div>
        <div style={{ display: 'flex', gap: '0.3rem', flexWrap: 'wrap' }}>
          {(sent?.brand_top_praises || []).slice(0, 2).map((p, i) => (
            <PillTag key={i} text={p} variant="positive" />
          ))}
        </div>
      </div>

      {/* Complaints */}
      <div>
        <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '0.3rem' }}>TOP COMPLAINTS</div>
        <div style={{ display: 'flex', gap: '0.3rem', flexWrap: 'wrap' }}>
          {(sent?.brand_top_complaints || []).slice(0, 2).map((c, i) => (
            <PillTag key={i} text={c} variant="negative" />
          ))}
        </div>
      </div>

      {/* Price info */}
      <div style={{ display: 'flex', gap: '1rem', paddingTop: '0.5rem', borderTop: '1px solid var(--border)' }}>
        <div>
          <div style={{ fontSize: 10, color: 'var(--text-secondary)' }}>AVG PRICE</div>
          <div style={{ fontSize: 14, color: 'var(--text-primary)', fontWeight: 500 }}>₹{fmt(price.avg_price)}</div>
        </div>
        <div>
          <div style={{ fontSize: 10, color: 'var(--text-secondary)' }}>AVG DISCOUNT</div>
          <div style={{ fontSize: 14, color: 'var(--accent-secondary)', fontWeight: 500 }}>{price.avg_discount?.toFixed(1)}%</div>
        </div>
      </div>

      {/* Aspect bars */}
      <div style={{ paddingTop: '0.25rem' }}>
        <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.08em', marginBottom: '0.5rem' }}>ASPECT SCORES</div>
        {Object.entries(sent?.aspect_scores || {}).map(([k, v]) => (
          <AspectBar key={k} label={k.replace(/_/g, ' ')} value={v} />
        ))}
      </div>
    </motion.div>
  )
}

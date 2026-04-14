import { motion } from 'framer-motion'
import data from '../data/final_analysis.json'
import { formatDateLabel, formatModelLabel } from '../components/constants'

const PAGE = { initial: { opacity: 0, y: 16 }, animate: { opacity: 1, y: 0 }, exit: { opacity: 0, y: -8 }, transition: { duration: 0.3 } }

const ACCENT_CYCLE = [
  'var(--accent-primary)',
  'var(--accent-secondary)',
  'var(--accent-warning)',
  'var(--negative)',
  'var(--neutral)',
]

export default function AgentInsights() {
  const insights = data.agent_insights?.insights || []
  const { brands, total_products, total_reviews, generated_at, model } = data.metadata
  const modelLabel = formatModelLabel(model)
  const analysisDate = formatDateLabel(generated_at)

  return (
    <motion.div {...PAGE} className="app-page app-page--narrow">
      {/* Hero header */}
      <div className="page-hero" style={{ marginBottom: '3rem', paddingBottom: '2rem', borderBottom: '1px solid var(--border)' }}>
        <motion.div initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}>
          <div style={{ fontSize: 11, color: 'var(--accent-primary)', letterSpacing: '0.2em', marginBottom: '0.75rem' }}>
            {modelLabel.toUpperCase()} · LLM ANALYSIS
          </div>
          <h1 className="page-title page-title--xl" style={{ marginBottom: '1rem' }}>
            AGENT<br />INSIGHTS
          </h1>
          <p style={{ fontSize: 15, color: 'var(--text-secondary)', lineHeight: 1.7, maxWidth: 600 }}>
            5 non-obvious competitive conclusions synthesized from{' '}
            <span style={{ color: 'var(--text-primary)' }}>{total_reviews.toLocaleString()} reviews</span>{' '}
            across{' '}
            <span style={{ color: 'var(--text-primary)' }}>{brands.length} brands</span>{' '}
            on Amazon India.
          </p>
        </motion.div>
      </div>

      {/* Insights */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem', marginBottom: '3rem' }}>
        {insights.map((insight, i) => {
          const accent = ACCENT_CYCLE[i % ACCENT_CYCLE.length]
          const num = String(i + 1).padStart(2, '0')
          return (
            <motion.div
              key={i}
              className="dashboard-card"
              initial={{ opacity: 0, y: 32 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.12, duration: 0.5 }}
              whileHover={{ boxShadow: `0 0 0 1px ${accent}40, 0 8px 32px rgba(0,0,0,0.3)` }}
              style={{
                padding: '2rem',
                borderLeft: `3px solid ${accent}`,
                position: 'relative',
                overflow: 'hidden',
                transition: 'box-shadow 0.2s ease',
              }}
            >
              {/* Giant faded number */}
              <div className="syne" style={{
                position: 'absolute', right: '1.5rem', top: '50%', transform: 'translateY(-50%)',
                fontSize: 100, fontWeight: 900, color: `${accent}08`, lineHeight: 1,
                pointerEvents: 'none', userSelect: 'none',
              }}>
                {num}
              </div>

              {/* Content */}
              <div style={{ position: 'relative', zIndex: 1 }}>
                <div style={{ fontSize: 11, color: accent, letterSpacing: '0.12em', marginBottom: '0.5rem', fontWeight: 500 }}>
                  INSIGHT {num}
                </div>
                <h3 className="syne" style={{ fontSize: 22, fontWeight: 700, marginBottom: '1rem', color: 'var(--text-primary)', lineHeight: 1.3 }}>
                  {insight.title}
                </h3>
                <p style={{ fontSize: 14, color: 'var(--text-secondary)', lineHeight: 1.8 }}>
                  {insight.detail}
                </p>
              </div>

              {/* Animated left accent line pulse */}
              <motion.div
                initial={{ scaleY: 0 }}
                animate={{ scaleY: 1 }}
                transition={{ delay: i * 0.12 + 0.3, duration: 0.4 }}
                style={{
                  position: 'absolute', left: 0, top: 0, bottom: 0,
                  width: 3, background: accent, transformOrigin: 'top',
                }}
              />
            </motion.div>
          )
        })}
      </div>

      {/* Stats footer */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.8, duration: 0.5 }}
        className="dashboard-card metadata-strip"
        style={{ padding: '1.25rem 1.5rem' }}
      >
        <div style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.1em' }}>ANALYSIS METADATA</div>
        {[
          { label: 'Reviews', value: total_reviews.toLocaleString() },
          { label: 'Brands', value: brands.length },
          { label: 'Products', value: total_products },
          { label: 'Model', value: modelLabel },
          { label: 'Date', value: analysisDate },
        ].map(({ label, value }) => (
          <div key={label} style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            <span style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.06em' }}>{label.toUpperCase()}</span>
            <span className="syne" style={{ fontSize: 14, fontWeight: 700, color: 'var(--text-primary)' }}>{value}</span>
          </div>
        ))}
      </motion.div>
    </motion.div>
  )
}

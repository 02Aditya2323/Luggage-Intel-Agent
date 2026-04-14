import { motion } from 'framer-motion'

export default function StatCard({ label, value, sub, accent = 'var(--accent-primary)', index = 0 }) {
  return (
    <motion.div
      className="dashboard-card"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08, duration: 0.4 }}
      style={{
        borderRadius: 12,
        padding: '1.25rem 1.5rem',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      <div style={{
        position: 'absolute', top: 0, left: 0, right: 0,
        height: 2, background: accent,
      }} />
      <div style={{ fontSize: 11, color: 'var(--text-secondary)', letterSpacing: '0.1em', marginBottom: '0.5rem' }}>
        {label.toUpperCase()}
      </div>
      <div className="syne" style={{ fontSize: 32, fontWeight: 700, color: 'var(--text-primary)', lineHeight: 1 }}>
        {value}
      </div>
      {sub && (
        <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: '0.4rem' }}>{sub}</div>
      )}
    </motion.div>
  )
}

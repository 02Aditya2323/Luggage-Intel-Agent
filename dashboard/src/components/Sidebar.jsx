import { NavLink } from 'react-router-dom'
import { motion } from 'framer-motion'
import data from '../data/final_analysis.json'
import { formatDateLabel } from './constants'

const NAV = [
  { to: '/overview',   label: 'Overview',          icon: '◈' },
  { to: '/comparison', label: 'Brand Comparison',   icon: '⬡' },
  { to: '/products',   label: 'Product Drilldown',  icon: '◎' },
  { to: '/insights',   label: 'Agent Insights',     icon: '✦' },
]

export default function Sidebar() {
  const { total_products, brands, generated_at } = data.metadata
  const analysisYear = generated_at ? new Date(generated_at).getFullYear() : new Date().getFullYear()

  return (
    <aside className="sidebar-shell">
      {/* Logo */}
      <div className="sidebar-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.25rem' }}>
          <span style={{ fontSize: 20, color: 'var(--accent-primary)' }}>◈</span>
          <h1 className="syne" style={{ fontSize: 17, fontWeight: 800, letterSpacing: '0.08em', color: 'var(--text-primary)' }}>
            LUGGAGE INTEL
          </h1>
        </div>
        <p style={{ fontSize: 10, color: 'var(--text-secondary)', letterSpacing: '0.12em' }}>
          AMAZON INDIA · {analysisYear}
        </p>
      </div>

      {/* Nav */}
      <nav className="sidebar-nav">
        {NAV.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            style={{ textDecoration: 'none' }}
          >
            {({ isActive }) => (
              <motion.div
                whileHover={{ x: 2 }}
                className={`sidebar-link${isActive ? ' is-active' : ''}`}
                style={{
                  '--nav-accent': isActive ? 'var(--accent-primary)' : 'transparent',
                  '--nav-bg': isActive ? 'rgba(108,99,255,0.12)' : 'transparent',
                  '--nav-color': isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
                }}
              >
                <span style={{ fontSize: 14, color: isActive ? 'var(--accent-primary)' : 'inherit' }}>
                  {item.icon}
                </span>
                {item.label}
              </motion.div>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Metadata footer */}
      <div className="sidebar-footer">
        <div style={{ color: 'var(--accent-secondary)', fontWeight: 500, marginBottom: '0.4rem', letterSpacing: '0.06em' }}>
          DATASET
        </div>
        <div>{brands.length} brands tracked</div>
        <div>{total_products} products analyzed</div>
        <div>{data.metadata.total_reviews.toLocaleString()} reviews processed</div>
        <div>Updated {formatDateLabel(generated_at)}</div>
      </div>
    </aside>
  )
}

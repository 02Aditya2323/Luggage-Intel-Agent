export default function AspectBar({ label, value }) {
  const isNull = value == null
  const color = isNull ? 'var(--border)' : value >= 7 ? 'var(--positive)' : value >= 4 ? 'var(--neutral)' : 'var(--negative)'
  const pct = isNull ? 0 : (value / 10) * 100
  return (
    <div style={{ marginBottom: '0.5rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
        <span style={{ fontSize: 11, color: 'var(--text-secondary)', textTransform: 'capitalize' }}>{label}</span>
        <span style={{ fontSize: 11, color: isNull ? 'var(--text-secondary)' : color, fontWeight: 500 }}>
          {isNull ? 'N/A' : `${value}/10`}
        </span>
      </div>
      <div style={{ height: 4, background: 'var(--border)', borderRadius: 2, overflow: 'hidden' }}>
        <div style={{ width: `${pct}%`, height: '100%', background: color, borderRadius: 2, transition: 'width 0.6s ease' }} />
      </div>
    </div>
  )
}

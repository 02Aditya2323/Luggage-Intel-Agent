export default function PillTag({ text, variant = 'positive' }) {
  const styles = {
    positive: { bg: 'rgba(0,212,170,0.1)', color: 'var(--positive)', border: 'rgba(0,212,170,0.3)' },
    negative: { bg: 'rgba(255,71,87,0.1)', color: 'var(--negative)', border: 'rgba(255,71,87,0.3)' },
    neutral:  { bg: 'rgba(255,184,48,0.1)', color: 'var(--neutral)', border: 'rgba(255,184,48,0.3)' },
  }
  const s = styles[variant] || styles.positive
  return (
    <span style={{
      background: s.bg, color: s.color,
      border: `1px solid ${s.border}`,
      borderRadius: 20, padding: '2px 10px',
      fontSize: 11, fontFamily: "'DM Mono', monospace",
      whiteSpace: 'nowrap',
    }}>
      {text}
    </span>
  )
}

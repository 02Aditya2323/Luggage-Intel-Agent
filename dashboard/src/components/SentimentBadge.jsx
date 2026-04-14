export default function SentimentBadge({ label, score }) {
  const color = score >= 7 ? 'var(--positive)' : score >= 5 ? 'var(--neutral)' : 'var(--negative)'
  const bg    = score >= 7 ? 'rgba(0,212,170,0.12)' : score >= 5 ? 'rgba(255,184,48,0.12)' : 'rgba(255,71,87,0.12)'
  const text  = label || (score >= 7 ? 'positive' : score >= 5 ? 'neutral' : 'negative')
  return (
    <span style={{
      background: bg, color, border: `1px solid ${color}`,
      borderRadius: 6, padding: '2px 10px', fontSize: 11,
      fontFamily: "'DM Mono', monospace", letterSpacing: '0.08em',
      textTransform: 'uppercase', fontWeight: 500,
    }}>
      {text}
    </span>
  )
}

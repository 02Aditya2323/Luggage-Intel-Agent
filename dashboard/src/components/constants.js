export const BRAND_COLORS = {
  'Safari': '#6C63FF',
  'Skybags': '#00D4AA',
  'American Tourister': '#FF6B35',
  'VIP': '#FFB830',
  'Nasher Miles': '#FF4757',
  'Aristocrat': '#A8FF78',
}

export function sentimentColor(score) {
  if (score == null) return 'var(--text-secondary)'
  if (score >= 7) return 'var(--positive)'
  if (score >= 5) return 'var(--neutral)'
  return 'var(--negative)'
}

export function fmt(n, d = 0) {
  if (n == null || isNaN(n)) return 'N/A'
  return Number(n).toLocaleString('en-IN', { maximumFractionDigits: d })
}

export function formatModelLabel(model) {
  if (!model) return 'Unknown Model'

  const knownLabels = {
    'gemini-3.1-flash-lite-preview': 'Gemini 3.1 Flash Lite Preview',
  }

  if (knownLabels[model]) return knownLabels[model]

  return model
    .split('-')
    .map((part) => (part ? part[0].toUpperCase() + part.slice(1) : part))
    .join(' ')
}

export function formatDateLabel(value, options = { day: '2-digit', month: 'short', year: 'numeric' }) {
  if (!value) return 'Unknown Date'

  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value

  return new Intl.DateTimeFormat('en-IN', options).format(date)
}

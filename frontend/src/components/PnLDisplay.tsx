interface Props { value: number; changePct: number; size?: 'lg' | 'sm' }

export default function PnLDisplay({ value, changePct, size = 'lg' }: Props) {
  const color = changePct >= 0 ? 'text-green' : 'text-red'
  const arrow = changePct >= 0 ? '▲' : '▼'
  const cls = size === 'lg' ? 'text-4xl font-bold' : 'text-xl font-semibold'

  return (
    <div className="text-center">
      <div className={cls}>${value.toLocaleString('en-US', { minimumFractionDigits: 2 })}</div>
      <div className={`${color} text-sm mt-1`}>
        {arrow} {Math.abs(changePct).toFixed(2)}%
      </div>
    </div>
  )
}

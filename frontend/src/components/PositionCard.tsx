import { TrendingUp, TrendingDown } from 'lucide-react'

export default function PositionCard({ pos }: { pos: any }) {
  const color = pos.pnl_pct >= 0 ? 'text-green' : 'text-red'
  const Icon = pos.pnl_pct >= 0 ? TrendingUp : TrendingDown
  return (
    <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
      <div className="flex justify-between items-center">
        <div>
          <div className="font-semibold">{pos.symbol}</div>
          <div className="text-xs text-gray-400 mt-0.5">{pos.quantity} {pos.side.toUpperCase()}</div>
        </div>
        <div className={`flex items-center gap-1 ${color}`}>
          <Icon size={16} />
          <span className="font-bold">{pos.pnl_pct.toFixed(2)}%</span>
        </div>
      </div>
      <div className="flex justify-between text-xs text-gray-400 mt-3">
        <span>Entry ${pos.entry_price.toFixed(2)}</span>
        <span>Current ${pos.current_price.toFixed(2)}</span>
      </div>
    </div>
  )
}

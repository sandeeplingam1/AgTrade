export default function TradeRow({ trade }: { trade: any }) {
  const pnl = trade.pnl || 0
  const color = pnl >= 0 ? 'text-green' : 'text-red'
  const sideColor = trade.side === 'buy' ? 'text-green' : 'text-red'

  return (
    <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
      <div className="flex justify-between items-center">
        <div className="flex items-center gap-2">
          <span className={`text-xs font-semibold px-2 py-0.5 rounded border ${sideColor === 'text-green' ? 'border-green/30 bg-green/5' : 'border-red/30 bg-red/5'} ${sideColor}`}>
            {trade.side?.toUpperCase()}
          </span>
          <span className="font-semibold">{trade.symbol}</span>
        </div>
        <div className={`text-right ${color}`}>
          <div className="font-bold">${pnl.toFixed(2)}</div>
          {trade.pnl_pct && <div className="text-xs">{trade.pnl_pct.toFixed(2)}%</div>}
        </div>
      </div>
      <div className="flex justify-between text-xs text-gray-400 mt-2">
        <span>Entry ${trade.entry_price?.toFixed(2) || 'N/A'}</span>
        <span>Exit ${trade.exit_price?.toFixed(2) || 'N/A'}</span>
        <span className="capitalize">{trade.exit_reason?.replace(/_/g, ' ')}</span>
      </div>
    </div>
  )
}

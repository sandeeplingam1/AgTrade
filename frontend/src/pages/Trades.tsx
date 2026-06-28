import { useState, useEffect } from 'react'
import TradeRow from '../components/TradeRow'
import { api } from '../hooks/useApi'

export default function Trades({ data }: { data: any }) {
  const [trades, setTrades] = useState<any[]>([])
  const [filter, setFilter] = useState('all')
  const liveTrades = data?.trades || []

  useEffect(() => { api.trades('', 50).then(setTrades).catch(() => {}) }, [])

  const all = trades.length ? trades : liveTrades
  const wins = all.filter((t: any) => (t.pnl || 0) > 0)
  const losses = all.filter((t: any) => (t.pnl || 0) <= 0)
  const filtered = filter === 'all' ? all : filter === 'wins' ? wins : losses
  const avgPnl = all.length ? all.reduce((s: number, t: any) => s + (t.pnl || 0), 0) / all.length : 0

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      <div>
        <h1 className="text-lg font-bold">Trades</h1>
        <p className="text-xs text-gray-500 mt-0.5">Closed buy/sell order history</p>
      </div>

      {all.length === 0 ? (
        <div className="text-center py-16 text-gray-500">
          <div className="text-5xl mb-4">📋</div>
          <div className="font-medium">No trades yet</div>
          <div className="text-sm mt-1">Run a backtest or start the bot to see trade history.</div>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {[
              { label: 'Total', value: all.length, cls: 'text-white' },
              { label: 'Wins', value: wins.length, cls: 'text-green' },
              { label: 'Losses', value: losses.length, cls: 'text-red' },
              { label: 'Avg P&L', value: `$${avgPnl.toFixed(2)}`, cls: avgPnl >= 0 ? 'text-green' : 'text-red' },
            ].map(s => (
              <div key={s.label} className="bg-dark-card rounded-xl p-3 border border-dark-border text-center">
                <div className="text-[10px] text-gray-500">{s.label}</div>
                <div className={`text-lg font-bold ${s.cls}`}>{s.value}</div>
              </div>
            ))}
          </div>

          <div className="flex gap-2">
            {[
              { key: 'all', label: 'All' },
              { key: 'wins', label: 'Wins' },
              { key: 'losses', label: 'Losses' },
            ].map(f => (
              <button key={f.key} onClick={() => setFilter(f.key)}
                className={`text-xs px-3 py-1.5 rounded-full border transition-colors
                  ${filter === f.key ? 'bg-accent border-accent text-white' : 'border-dark-border text-gray-400 hover:border-gray-500'}`}>
                {f.label} ({f.key === 'all' ? all.length : f.key === 'wins' ? wins.length : losses.length})
              </button>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            {filtered.map((t: any, i: number) => <TradeRow key={i} trade={t} />)}
          </div>
        </>
      )}
    </div>
  )
}

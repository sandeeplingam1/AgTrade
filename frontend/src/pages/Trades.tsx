import { useState, useEffect } from 'react'
import TradeRow from '../components/TradeRow'
import { api } from '../hooks/useApi'

export default function Trades({ data }: { data: any }) {
  const [trades, setTrades] = useState<any[]>([])
  const [filter, setFilter] = useState('all')
  const liveTrades = data?.trades || []

  useEffect(() => { api.trades('', 50).then(setTrades).catch(() => {}) }, [])

  const all = trades.length ? trades : liveTrades
  const filtered = filter === 'all' ? all : filter === 'wins' ? all.filter((t: any) => (t.pnl || 0) > 0) : all.filter((t: any) => (t.pnl || 0) <= 0)

  const filters = [
    { key: 'all', label: 'All' },
    { key: 'wins', label: 'Wins' },
    { key: 'losses', label: 'Losses' },
  ]

  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        {filters.map(f => (
          <button key={f.key} onClick={() => setFilter(f.key)}
            className={`text-xs px-3 py-1.5 rounded-full border transition-colors
              ${filter === f.key ? 'bg-accent border-accent text-white' : 'border-dark-border text-gray-400'}`}>
            {f.label}
          </button>
        ))}
      </div>
      {filtered.length === 0 ? (
        <div className="flex flex-col items-center justify-center h-48 text-gray-500">
          <div className="text-4xl mb-2">📋</div>
          <div className="text-sm">No trades yet</div>
        </div>
      ) : (
        <div className="space-y-2">
          {filtered.map((t: any, i: number) => <TradeRow key={i} trade={t} />)}
        </div>
      )}
    </div>
  )
}

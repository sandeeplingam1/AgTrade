import { useState, useEffect } from 'react'
import PnLDisplay from '../components/PnLDisplay'
import EquityChart from '../components/EquityChart'
import PositionCard from '../components/PositionCard'
import { api } from '../hooks/useApi'

export default function Portfolio({ data }: { data: any }) {
  const [equity, setEquity] = useState<any[]>([])
  const [period, setPeriod] = useState('30d')

  useEffect(() => { api.equity(period).then(setEquity).catch(() => {}) }, [period])

  const p = data?.portfolio || { total_equity: 0, change_pct: 0, sharpe: 0, win_rate: 0, max_drawdown: 0, total_trades: 0, total_pnl: 0 }
  const positions = data?.positions || []
  const status = data?.bot_status || { status: 'unknown', active_trades: 0 }

  return (
    <div className="space-y-4">
      <div className="text-center">
        <div className="text-xs text-gray-400 mb-1">Total Portfolio</div>
        <PnLDisplay value={p.total_equity} changePct={p.change_pct} />
        <div className="flex items-center justify-center gap-2 mt-2">
          <span className={`inline-block w-2 h-2 rounded-full ${status.status === 'running' ? 'bg-green' : 'bg-red'}`} />
          <span className="text-xs text-gray-400 capitalize">{status.status}</span>
          <span className="text-xs text-gray-500">· {status.active_trades} active</span>
        </div>
      </div>

      <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
        <div className="flex justify-between items-center mb-3">
          <span className="text-sm text-gray-400">Equity Curve</span>
          <div className="flex gap-2 text-xs">
            {['7d', '30d', '90d', 'all'].map(p => (
              <button key={p} onClick={() => setPeriod(p)}
                className={`px-2 py-1 rounded ${period === p ? 'bg-accent text-white' : 'text-gray-500'}`}>{p}</button>
            ))}
          </div>
        </div>
        <EquityChart data={equity} />
      </div>

      <div className="grid grid-cols-4 gap-2">
        {[
          { label: 'Sharpe', value: p.sharpe, color: p.sharpe >= 1 ? 'text-green' : 'text-red' },
          { label: 'Win Rate', value: `${p.win_rate}%`, color: p.win_rate >= 50 ? 'text-green' : 'text-red' },
          { label: 'Drawdown', value: `${p.max_drawdown}%`, color: p.max_drawdown < 10 ? 'text-green' : 'text-red' },
          { label: 'Trades', value: p.total_trades, color: 'text-white' },
        ].map((m, i) => (
          <div key={i} className="bg-dark-card rounded-xl p-3 border border-dark-border text-center">
            <div className="text-xs text-gray-400 mb-1">{m.label}</div>
            <div className={`text-lg font-bold ${m.color}`}>{m.value}</div>
          </div>
        ))}
      </div>

      {positions.length > 0 && (
        <div>
          <div className="text-sm text-gray-400 mb-2">Open Positions</div>
          <div className="space-y-2">
            {positions.map((pos: any, i: number) => <PositionCard key={i} pos={pos} />)}
          </div>
        </div>
      )}
    </div>
  )
}

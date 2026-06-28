import { useState, useEffect } from 'react'
import PnLDisplay from '../components/PnLDisplay'
import EquityChart from '../components/EquityChart'
import { api } from '../hooks/useApi'

const METRICS = [
  { key: 'sharpe', label: 'Sharpe Ratio', desc: 'Risk-adjusted return', fmt: (v: number) => v.toFixed(2), color: (v: number) => v >= 1 ? 'text-green' : v >= 0 ? 'text-yellow-400' : 'text-red' },
  { key: 'win_rate', label: 'Win Rate', desc: '% profitable trades', fmt: (v: number) => `${v}%`, color: (v: number) => v >= 50 ? 'text-green' : v >= 30 ? 'text-yellow-400' : 'text-red' },
  { key: 'max_drawdown', label: 'Max Drawdown', desc: 'Biggest peak-to-trough', fmt: (v: number) => `${v}%`, color: (v: number) => v < 10 ? 'text-green' : v < 20 ? 'text-yellow-400' : 'text-red' },
  { key: 'total_trades', label: 'Total Trades', desc: 'All closed positions', fmt: (v: number) => `${v}`, color: () => 'text-white' },
]

export default function Portfolio({ data }: { data: any }) {
  const [equity, setEquity] = useState<any[]>([])
  const [period, setPeriod] = useState('30d')

  useEffect(() => { api.equity(period).then(setEquity).catch(() => {}) }, [period])

  const p = data?.portfolio || { total_equity: 0, change_pct: 0, sharpe: 0, win_rate: 0, max_drawdown: 0, total_trades: 0, total_pnl: 0 }
  const status = data?.bot_status || { status: 'unknown', active_trades: 0 }
  const positions = data?.positions || []
  const prices = data?.prices || {}
  const changes = data?.changes || {}

  return (
    <div className="space-y-5 max-w-4xl mx-auto">

      {/* No data state */}
      {!data?.portfolio && Object.keys(prices).length === 0 && (
        <div className="text-center py-16 text-gray-500">
          <div className="text-5xl mb-3">📊</div>
          <div className="font-medium">No portfolio data yet</div>
          <div className="text-sm mt-1">Run a backtest or start the bot to see performance here.</div>
        </div>
      )}

      {/* Top row: Portfolio Value + Live Prices side by side */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-dark-card rounded-xl p-5 border border-dark-border">
          <h2 className="text-xs text-gray-500 uppercase tracking-wider mb-3">Portfolio Value</h2>
          <PnLDisplay value={p.total_equity} changePct={p.change_pct} />
          <div className="flex items-center justify-center gap-3 mt-3">
            <span className={`inline-block w-2 h-2 rounded-full ${status.status === 'running' ? 'bg-green animate-pulse' : 'bg-red'}`} />
            <span className="text-xs text-gray-400 capitalize">Bot {status.status}</span>
            <span className="text-xs text-gray-600">|</span>
            <span className="text-xs text-gray-500">{status.active_trades} active</span>
          </div>
        </div>

        <div className="bg-dark-card rounded-xl p-5 border border-dark-border">
          <h2 className="text-xs text-gray-500 uppercase tracking-wider mb-3">Live Prices</h2>
          {Object.keys(prices).length === 0 ? (
            <div className="text-sm text-gray-500 text-center py-4">Connecting to market data...</div>
          ) : (
            <div className="grid grid-cols-2 gap-3">
              {Object.entries(prices).map(([sym, price]) => (
                <div key={sym}>
                  <div className="text-[10px] text-gray-500 uppercase">{sym.replace('/USD', '').replace('/USDT', '')}</div>
                  <div className="text-xl font-bold mt-0.5">${(price as number).toLocaleString(undefined, { minimumFractionDigits: 2 })}</div>
                  <div className={`text-xs ${(changes[sym] || '').startsWith('+') ? 'text-green' : 'text-red'}`}>{changes[sym] || '0.00%'}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* P&L + Metrics row */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-dark-card rounded-xl p-5 border border-dark-border">
          <h2 className="text-xs text-gray-500 uppercase tracking-wider mb-3">Profit & Loss</h2>
          <div className={`text-3xl font-bold ${p.total_pnl >= 0 ? 'text-green' : 'text-red'}`}>
            ${Math.abs(p.total_pnl).toLocaleString(undefined, { minimumFractionDigits: 2 })}
            <span className="text-sm ml-2 font-normal">{p.total_pnl >= 0 ? 'profit' : 'loss'}</span>
          </div>
          <div className="flex gap-4 mt-2 text-xs text-gray-500">
            <span>Return: <span className={p.change_pct >= 0 ? 'text-green' : 'text-red'}>{p.change_pct >= 0 ? '+' : ''}{p.change_pct}%</span></span>
            <span>Equity: ${p.total_equity.toLocaleString()}</span>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          {METRICS.map(m => (
            <div key={m.key} className="bg-dark-card rounded-xl p-4 border border-dark-border">
              <div className="text-[10px] text-gray-500 uppercase tracking-wider">{m.label}</div>
              <div className={`text-xl font-bold mt-0.5 ${m.color(p[m.key])}`}>{m.fmt(p[m.key])}</div>
              <div className="text-[10px] text-gray-600 mt-0.5">{m.desc}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Equity Chart - full width */}
      <div className="bg-dark-card rounded-xl p-5 border border-dark-border">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-xs text-gray-500 uppercase tracking-wider">Equity Curve</h2>
          <div className="flex gap-1">
            {['7d', '30d', '90d', 'all'].map(p => (
              <button key={p} onClick={() => setPeriod(p)}
                className={`px-2 py-0.5 text-xs rounded ${period === p ? 'bg-accent text-white' : 'text-gray-500 hover:text-white'}`}>{p}</button>
            ))}
          </div>
        </div>
        <EquityChart data={equity} />
      </div>

      {/* Positions preview */}
      {positions.length > 0 && (
        <div className="bg-dark-card rounded-xl p-5 border border-dark-border">
          <h2 className="text-xs text-gray-500 uppercase tracking-wider mb-3">Open Positions</h2>
          <div className="space-y-2">
            {positions.slice(0, 3).map((pos: any, i: number) => (
              <div key={i} className="flex justify-between items-center py-2 border-b border-dark-border last:border-0">
                <div>
                  <span className="font-medium">{pos.symbol}</span>
                  <span className="text-xs text-gray-500 ml-2">{pos.quantity} {pos.side.toUpperCase()}</span>
                </div>
                <div className={pos.pnl_pct >= 0 ? 'text-green' : 'text-red'}>
                  {pos.pnl_pct >= 0 ? '+' : ''}{pos.pnl_pct}%
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

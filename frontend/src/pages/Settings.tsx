import { useState, useEffect, useRef } from 'react'
import { Power, AlertTriangle, Terminal, Cpu } from 'lucide-react'
import { api } from '../hooks/useApi'

export default function Settings({ data }: { data: any }) {
  const [logs, setLogs] = useState<string[]>([])
  const [loading, setLoading] = useState({ start: false, stop: false, kill: false })
  const logEnd = useRef<HTMLDivElement>(null)

  useEffect(() => {
    api.logs(50).then(setLogs).catch(() => {})
    const interval = setInterval(() => api.logs(50).then(setLogs).catch(() => {}), 5000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => { logEnd.current?.scrollIntoView({ behavior: 'smooth' }) }, [logs])

  const botStatus = data?.bot_status || { status: 'unknown', active_trades: 0 }
  const prices = data?.prices || {}
  const changes = data?.changes || {}

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      <div>
        <h1 className="text-lg font-bold">Settings</h1>
        <p className="text-xs text-gray-500 mt-0.5">Bot controls, live status, and logs</p>
      </div>

      {/* Live Market Status */}
      <section>
        <h2 className="text-xs text-gray-500 uppercase tracking-wider mb-2">Live Market Data</h2>
        <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
          <div className="grid grid-cols-2 gap-3">
            {Object.keys(prices).length === 0 ? (
              <div className="col-span-2 text-center text-sm text-gray-500 py-4">
                Waiting for market data from Coinbase WebSocket...
              </div>
            ) : (
              Object.entries(prices).map(([sym, price]) => (
                <div key={sym} className="bg-dark rounded-lg p-3">
                  <div className="text-[10px] text-gray-500 uppercase">{sym}</div>
                  <div className="text-lg font-bold mt-0.5">${(price as number).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</div>
                  <div className={`text-xs mt-0.5 ${(changes[sym] || '').startsWith('+') ? 'text-green' : 'text-red'}`}>
                    {changes[sym] || '0.00%'}
                  </div>
                </div>
              ))
            )}
          </div>
          <div className="text-[10px] text-gray-600 mt-2 flex items-center gap-1">
            <span className="inline-block w-1.5 h-1.5 rounded-full bg-green animate-pulse" />
            Streaming from Coinbase WebSocket
          </div>
        </div>
      </section>

      {/* Bot Controls */}
      <section>
        <h2 className="text-xs text-gray-500 uppercase tracking-wider mb-2">Bot Controls</h2>
        <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <Cpu size={20} className="text-accent" />
              <div>
                <div className="text-sm font-medium">Trading Bot</div>
                <div className={`text-xs mt-0.5 ${botStatus.status === 'running' ? 'text-green' : 'text-red'}`}>
                  {botStatus.status.toUpperCase()} · {botStatus.active_trades} active trade{botStatus.active_trades !== 1 ? 's' : ''}
                </div>
              </div>
            </div>
            <span className={`inline-block w-3 h-3 rounded-full ${botStatus.status === 'running' ? 'bg-green shadow-[0_0_8px_#00c853]' : 'bg-red'}`} />
          </div>

          <div className="grid grid-cols-3 gap-2">
            <button onClick={() => {}} disabled={loading.start}
              className="flex items-center justify-center gap-2 bg-green/10 text-green border border-green/30 rounded-xl py-3 text-sm font-medium disabled:opacity-50 hover:bg-green/20 transition">
              <Power size={16} /> Start
            </button>
            <button onClick={() => {}} disabled={loading.stop}
              className="flex items-center justify-center gap-2 bg-yellow-400/10 text-yellow-400 border border-yellow-400/30 rounded-xl py-3 text-sm font-medium disabled:opacity-50 hover:bg-yellow-400/20 transition">
              <Power size={16} /> Stop
            </button>
            <button onClick={() => {}} disabled={loading.kill}
              className="flex items-center justify-center gap-2 bg-red/10 text-red border border-red/30 rounded-xl py-3 text-sm font-medium disabled:opacity-50 hover:bg-red/20 transition">
              <AlertTriangle size={16} /> Kill All
            </button>
          </div>
        </div>
      </section>

      {/* Logs */}
      <section>
        <h2 className="text-xs text-gray-500 uppercase tracking-wider mb-2">Bot Logs</h2>
        <div className="bg-dark-card rounded-xl border border-dark-border">
          <div className="flex items-center gap-2 px-4 pt-3 pb-1">
            <Terminal size={14} className="text-gray-500" />
            <span className="text-[10px] text-gray-500">Live output from the trading engine (auto-refreshes every 5s)</span>
          </div>
          {logs.length === 0 ? (
            <div className="px-4 pb-4 text-sm text-gray-500">No logs yet</div>
          ) : (
            <div className="h-64 overflow-y-auto px-4 pb-4 font-mono text-xs">
              {logs.map((line, i) => (
                <div key={i} className="py-0.5 text-gray-400 hover:text-white transition-colors">{line}</div>
              ))}
              <div ref={logEnd} />
            </div>
          )}
        </div>
      </section>
    </div>
  )
}

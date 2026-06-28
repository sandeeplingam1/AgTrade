import { useState, useEffect, useRef } from 'react'
import { Power, AlertTriangle, Terminal } from 'lucide-react'
import { api } from '../hooks/useApi'

export default function Settings({ data }: { data: any }) {
  const [status, setStatus] = useState('running')
  const [logs, setLogs] = useState<string[]>([])
  const [loading, setLoading] = useState({ start: false, stop: false, kill: false })
  const logEnd = useRef<HTMLDivElement>(null)

  useEffect(() => {
    api.logs(50).then(setLogs).catch(() => {})
    const interval = setInterval(() => api.logs(50).then(setLogs).catch(() => {}), 5000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => { logEnd.current?.scrollIntoView({ behavior: 'smooth' }) }, [logs])

  async function handleAction(action: 'start' | 'stop' | 'kill') {
    setLoading(p => ({ ...p, [action]: true }))
    try {
      if (action === 'start') { await api.botStart(); setStatus('running') }
      else if (action === 'stop') { await api.botStop(); setStatus('stopped') }
      else { await api.botKill(); setStatus('killed') }
    } catch {}
    setLoading(p => ({ ...p, [action]: false }))
  }

  const botStatus = data?.bot_status || { status: 'unknown', active_trades: 0 }

  return (
    <div className="space-y-4">
      <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
        <div className="flex items-center justify-between mb-4">
          <div>
            <div className="text-sm font-medium">Bot Status</div>
            <div className={`text-xs mt-1 ${botStatus.status === 'running' ? 'text-green' : 'text-red'}`}>
              {botStatus.status.toUpperCase()} · {botStatus.active_trades} active trades
            </div>
          </div>
          <span className={`inline-block w-3 h-3 rounded-full ${botStatus.status === 'running' ? 'bg-green shadow-[0_0_8px_#00c853]' : 'bg-red'}`} />
        </div>

        <div className="grid grid-cols-3 gap-2">
          <button onClick={() => handleAction('start')} disabled={loading.start}
            className="flex items-center justify-center gap-2 bg-green-dark/20 text-green border border-green/30 rounded-xl py-3 text-sm font-medium disabled:opacity-50">
            <Power size={16} /> Start
          </button>
          <button onClick={() => handleAction('stop')} disabled={loading.stop}
            className="flex items-center justify-center gap-2 bg-yellow-400/10 text-yellow-400 border border-yellow-400/30 rounded-xl py-3 text-sm font-medium disabled:opacity-50">
            <Power size={16} /> Stop
          </button>
          <button onClick={() => handleAction('kill')} disabled={loading.kill}
            className="flex items-center justify-center gap-2 bg-red/10 text-red border border-red/30 rounded-xl py-3 text-sm font-medium disabled:opacity-50">
            <AlertTriangle size={16} /> Kill
          </button>
        </div>
      </div>

      <div className="bg-dark-card rounded-xl border border-dark-border">
        <div className="flex items-center gap-2 px-4 pt-4 pb-2">
          <Terminal size={14} className="text-gray-400" />
          <span className="text-xs text-gray-400">Bot Logs</span>
        </div>
        <div className="h-64 overflow-y-auto px-4 pb-4 font-mono text-xs">
          {logs.map((line, i) => (
            <div key={i} className="py-0.5 text-gray-400 hover:text-white transition-colors">{line}</div>
          ))}
          <div ref={logEnd} />
        </div>
      </div>
    </div>
  )
}

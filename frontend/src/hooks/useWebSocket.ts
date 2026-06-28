import { useEffect, useRef, useState, useCallback } from 'react'

export interface DashboardData {
  portfolio: { total_equity: number; change_pct: number; sharpe: number; win_rate: number; max_drawdown: number; total_trades: number; total_pnl: number }
  positions: { symbol: string; quantity: number; entry_price: number; current_price: number; pnl_pct: number; side: string; entry_time: string }[]
  signals: { symbol: string; action: string; confidence: number; regime: string; reasons: string[]; timestamp: string }[]
  trades: { symbol: string; side: string; pnl: number; pnl_pct: number; exit_reason: string; entry_time: string }[]
  bot_status: { status: string; active_trades: number }
  prices: Record<string, number>
  changes: Record<string, string>
}

export function useWebSocket() {
  const [data, setData] = useState<DashboardData | null>(null)
  const cache = useRef<DashboardData>({} as DashboardData)
  const ws = useRef<WebSocket | null>(null)

  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = window.location.host
    const url = `${protocol}//${host}/ws`
    connect(url)
    const interval = setInterval(() => ws.current?.send('ping'), 5000)
    return () => { ws.current?.close(); clearInterval(interval) }
  }, [])

  function connect(url: string) {
    ws.current = new WebSocket(url)
    ws.current.onmessage = (e) => {
      try {
        const update = JSON.parse(e.data)
        Object.assign(cache.current, update)
        setData({ ...cache.current })
      } catch {}
    }
    ws.current.onclose = () => setTimeout(() => connect(url), 3000)
    ws.current.onerror = () => ws.current?.close()
  }

  return data
}

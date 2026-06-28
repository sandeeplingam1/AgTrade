const BASE = '/api'

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`)
  if (!r.ok) throw new Error(`API error: ${r.status}`)
  return r.json()
}

async function post<T>(path: string, body?: Record<string, string>): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!r.ok) throw new Error(`API error: ${r.status}`)
  return r.json()
}

export const api = {
  portfolio: () => get<any>('/portfolio'),
  trades: (symbol = '', limit = 50) => get<any[]>(`/trades?symbol=${symbol}&limit=${limit}`),
  positions: () => get<any[]>('/positions'),
  signals: (limit = 20) => get<any[]>(`/signals?limit=${limit}`),
  equity: (period = '30d') => get<any[]>(`/equity?period=${period}`),
  news: () => get<any[]>('/news'),
  calendar: () => get<any[]>('/calendar'),
  logs: (n = 100) => get<string[]>(`/logs?n=${n}`),
  botStatus: () => get<any>('/bot/status'),
  botStart: () => post('/bot/start'),
  botStop: () => post('/bot/stop'),
  botKill: () => post('/bot/kill'),
  closePosition: (symbol: string) => post('/trades/close', { symbol }),
}

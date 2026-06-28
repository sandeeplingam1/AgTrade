import { useEffect, useState } from 'react'
import type { DashboardData } from '../hooks/useWebSocket'

interface Account {
  id: string; name: string; balance: number; initial_balance: number
  trades: any[]; positions: Record<string, any>; created_at: string
  performance?: { total_trades: number; total_pnl: number; win_rate: number; return_pct: number }
}

export default function AgenticPage({ data }: { data: DashboardData | null }) {
  const [accounts, setAccounts] = useState<Account[]>([])
  const [creating, setCreating] = useState(false)

  useEffect(() => { fetchAccounts() }, [])

  async function fetchAccounts() {
    try { setAccounts(await (await fetch('/api/agentic/accounts')).json()) } catch {}
  }

  async function createAccount() {
    setCreating(true)
    try {
      await fetch('/api/agentic/account', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: 'AI Agent', initial_balance: 10000 }),
      })
      await fetchAccounts()
    } finally { setCreating(false) }
  }

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-lg font-bold">Agentic Trading</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Sandbox accounts for AI agents. Like Robinhood's Agentic Trading — create a pre-funded account and let Claude, GPT-4o, or any MCP-compatible agent trade autonomously.
        </p>
      </div>

      {/* Create button + explanation */}
      <div className="bg-accent/5 border border-accent/20 rounded-xl p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="text-sm">
            <div className="font-medium text-accent">How it works</div>
            <ul className="text-xs text-gray-400 mt-2 space-y-1 list-disc list-inside">
              <li>Create an isolated sandbox account with a pre-funded balance</li>
              <li>Connect any MCP-compatible AI agent (Claude, GPT-4o, Cursor)</li>
              <li>The agent can analyze your portfolio and execute trades within this account</li>
              <li>All trades are paper-only — no real money at risk</li>
            </ul>
          </div>
          <button onClick={createAccount} disabled={creating}
            className="shrink-0 px-4 py-2 bg-accent rounded-lg text-sm font-medium hover:brightness-110 disabled:opacity-50">
            {creating ? 'Creating...' : '+ Create Account'}
          </button>
        </div>
      </div>

      {/* Empty state */}
      {accounts.length === 0 && (
        <div className="text-center py-16 text-gray-500">
          <div className="text-5xl mb-4">🤖</div>
          <div className="font-medium">No agentic accounts yet</div>
          <div className="text-sm mt-1 max-w-xs mx-auto">
            Click "Create Account" above to get started. Each account is a separate sandbox with its own balance and trade history.
          </div>
        </div>
      )}

      {/* Account cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
      {accounts.map(acc => {
        const perf = acc.performance || { total_trades: 0, total_pnl: 0, win_rate: 0, return_pct: 0 }
        return (
          <div key={acc.id} className="bg-dark-card rounded-xl p-4 border border-dark-border space-y-3">
            <div className="flex justify-between items-start">
              <div>
                <h3 className="font-semibold">{acc.name}</h3>
                <p className="text-[10px] text-gray-600 font-mono">ID: {acc.id}</p>
              </div>
              <span className="text-[10px] bg-accent/15 text-accent px-2 py-0.5 rounded-full font-medium">Sandbox</span>
            </div>

            <div className="grid grid-cols-4 gap-2 text-center">
              <div>
                <div className="text-[10px] text-gray-500">Balance</div>
                <div className="text-sm font-bold">${acc.balance.toLocaleString(undefined, { minimumFractionDigits: 0 })}</div>
              </div>
              <div>
                <div className="text-[10px] text-gray-500">Return</div>
                <div className={`text-sm font-bold ${perf.return_pct >= 0 ? 'text-green' : 'text-red'}`}>
                  {perf.return_pct >= 0 ? '+' : ''}{perf.return_pct}%
                </div>
              </div>
              <div>
                <div className="text-[10px] text-gray-500">Win Rate</div>
                <div className="text-sm font-bold">{perf.win_rate}%</div>
              </div>
              <div>
                <div className="text-[10px] text-gray-500">Trades</div>
                <div className="text-sm font-bold">{perf.total_trades}</div>
              </div>
            </div>

            <div className="text-[10px] text-gray-600 flex justify-between pt-1 border-t border-dark-border">
              <span>Created {new Date(acc.created_at).toLocaleDateString()}</span>
              <span>Initial ${acc.initial_balance.toLocaleString()}</span>
            </div>
          </div>
        )
      })}
      </div>

      {/* MCP connection guide */}
      {accounts.length > 0 && (
        <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
          <h3 className="font-semibold text-sm mb-2">Connect an AI Agent</h3>
          <p className="text-xs text-gray-400 mb-3">
            Add this MCP server to Claude Desktop, Cursor, or any MCP client to let your AI agent trade inside the sandbox accounts above.
          </p>
          <div className="bg-dark rounded-lg p-3 text-xs font-mono">
            <p className="text-gray-600 mb-1"># Claude Desktop MCP config (claude_desktop_config.json):</p>
            <pre className="text-gray-300">{JSON.stringify({
              mcpServers: {
                agtrade: {
                  command: 'python3',
                  args: ['-m', 'agtrade.agentic.mcp_server'],
                }
              }
            }, null, 2)}</pre>
            <p className="text-gray-600 mt-2"># Or connect via HTTP SSE:</p>
            <p className="text-gray-300">http://localhost:8000/mcp</p>
          </div>
        </div>
      )}
    </div>
  )
}

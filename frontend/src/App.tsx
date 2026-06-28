import { useState } from 'react'
import { useWebSocket, type DashboardData } from './hooks/useWebSocket'
import BottomNav from './components/BottomNav'
import Portfolio from './pages/Portfolio'
import PositionsPage from './pages/PositionsPage'
import Trades from './pages/Trades'
import Signals from './pages/Signals'
import NewsPage from './pages/NewsPage'
import AgenticPage from './pages/AgenticPage'
import Settings from './pages/Settings'

function Ticker({ live }: { live: DashboardData | null }) {
  const prices = live?.prices
  const changes = live?.changes
  if (!prices || Object.keys(prices).length === 0) return null
  return (
    <div className="flex items-center gap-4 md:gap-6 overflow-x-auto px-4 md:px-8 lg:px-12 py-2.5 bg-dark2 border-b border-gray-800 text-sm no-scrollbar">
      <span className="text-[10px] text-gray-600 uppercase tracking-wider font-medium shrink-0">Live</span>
      {Object.entries(prices).map(([sym, price]) => {
        const ch = changes?.[sym] ?? "0.00%"
        const isUp = ch.startsWith("+")
        const ticker = sym.replace("/USD", "").replace("/USDT", "")
        return (
          <div key={sym} className="flex items-center gap-2 shrink-0">
            <span className="font-semibold text-gray-300 text-xs">{ticker}</span>
            <span className="font-mono text-sm font-medium text-white">${(price as number).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
            <span className={`font-mono text-[11px] font-medium px-1.5 py-0.5 rounded ${isUp ? 'bg-green/10 text-green' : 'bg-red/10 text-red'}`}>{ch}</span>
          </div>
        )
      })}
    </div>
  )
}

export default function App() {
  const live = useWebSocket()
  const [tab, setTab] = useState(0)

  const tabs = [
    <Portfolio data={live} />,
    <PositionsPage data={live} />,
    <Trades data={live} />,
    <Signals data={live} />,
    <AgenticPage data={live} />,
    <NewsPage />,
    <Settings data={live} />,
  ]

  return (
    <div className="h-dvh flex flex-col bg-dark text-white">
      <Ticker live={live} />
      <div className="flex-1 overflow-y-auto px-4 md:px-8 lg:px-12 pt-4 pb-20">{tabs[tab]}</div>
      <BottomNav tab={tab} setTab={setTab} />
    </div>
  )
}

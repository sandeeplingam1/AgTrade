import { useState } from 'react'
import { useWebSocket } from './hooks/useWebSocket'
import BottomNav from './components/BottomNav'
import Portfolio from './pages/Portfolio'
import PositionsPage from './pages/PositionsPage'
import Trades from './pages/Trades'
import Signals from './pages/Signals'
import NewsPage from './pages/NewsPage'
import Settings from './pages/Settings'

export default function App() {
  const live = useWebSocket()
  const [tab, setTab] = useState(0)

  const tabs = [
    <Portfolio data={live} />,
    <PositionsPage data={live} />,
    <Trades data={live} />,
    <Signals data={live} />,
    <NewsPage />,
    <Settings data={live} />,
  ]

  return (
    <div className="h-dvh flex flex-col bg-dark text-white max-w-lg mx-auto">
      <div className="flex-1 overflow-y-auto px-4 pt-4 pb-20">{tabs[tab]}</div>
      <BottomNav tab={tab} setTab={setTab} />
    </div>
  )
}

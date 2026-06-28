import { Wallet, BarChart3, Clock, Radio, Bot, Newspaper, Settings } from 'lucide-react'

const items = [
  { icon: Wallet, label: 'Portfolio' },
  { icon: BarChart3, label: 'Positions' },
  { icon: Clock, label: 'Trades' },
  { icon: Radio, label: 'Signals' },
  { icon: Bot, label: 'Agentic' },
  { icon: Newspaper, label: 'News' },
  { icon: Settings, label: 'Settings' },
]

export default function BottomNav({ tab, setTab }: { tab: number; setTab: (i: number) => void }) {
  return (
    <nav className="fixed bottom-0 left-0 right-0 bg-dark-card border-t border-dark-border">
      <div className="flex justify-around max-w-4xl mx-auto py-2">
        {items.map((item, i) => {
          const active = tab === i
          return (
            <button key={i} onClick={() => setTab(i)}
              className={`flex flex-col items-center gap-0.5 text-xs transition-colors
                ${active ? 'text-white' : 'text-gray-500'}`}>
              <item.icon size={20} className={active ? 'text-accent' : ''} />
              <span>{item.label}</span>
            </button>
          )
        })}
      </div>
    </nav>
  )
}

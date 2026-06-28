import { useState, useEffect } from 'react'
import NewsCard from '../components/NewsCard'
import EventCard from '../components/EventCard'
import { api } from '../hooks/useApi'

export default function NewsPage() {
  const [news, setNews] = useState<any[]>([])
  const [events, setEvents] = useState<any[]>([])
  const [tab, setTab] = useState<'news' | 'calendar'>('news')

  useEffect(() => {
    api.news().then(setNews).catch(() => {})
    api.calendar().then(setEvents).catch(() => {})
  }, [])

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      <div>
        <h1 className="text-lg font-bold">News & Calendar</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Market news with sentiment analysis and upcoming economic events that may affect your positions
        </p>
      </div>

      {/* Tab toggle */}
      <div className="flex gap-2 bg-dark-card rounded-xl p-1 border border-dark-border w-fit">
        {(['news', 'calendar'] as const).map(t => (
          <button key={t} onClick={() => setTab(t)}
            className={`text-xs px-4 py-1.5 rounded-lg transition-colors capitalize font-medium
              ${tab === t ? 'bg-accent text-white' : 'text-gray-400 hover:text-white'}`}>
            {t === 'news' ? '📰 News' : '📅 Economic Calendar'}
          </button>
        ))}
      </div>

      {/* News feed */}
      {tab === 'news' && (
        news.length === 0 ? (
          <div className="text-center py-16 text-gray-500">
            <div className="text-5xl mb-4">📰</div>
            <div className="font-medium">No news available</div>
            <div className="text-sm mt-1 max-w-xs mx-auto">
              Set a NEWSAPI_KEY in your .env file to fetch live market news with AI sentiment analysis.
            </div>
          </div>
        ) : (
          <div className="space-y-2">
            {news.map((a: any, i: number) => <NewsCard key={i} article={a} />)}
          </div>
        )
      )}

      {/* Economic calendar */}
      {tab === 'calendar' && (
        events.length === 0 ? (
          <div className="text-center py-16 text-gray-500">
            <div className="text-5xl mb-4">📅</div>
            <div className="font-medium">No upcoming events</div>
            <div className="text-sm mt-1 max-w-xs mx-auto">
              Economic events from ForexFactory will appear here. The bot will automatically pause trading before high-impact events like FOMC, NFP, and CPI.
            </div>
          </div>
        ) : (
          <div className="space-y-2">
            <div className="text-xs text-gray-500">{events.length} upcoming events</div>
            {events.map((e: any, i: number) => <EventCard key={i} event={e} />)}
          </div>
        )
      )}
    </div>
  )
}

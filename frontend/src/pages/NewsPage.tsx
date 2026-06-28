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
    <div className="space-y-4">
      <div className="flex gap-2">
        {(['news', 'calendar'] as const).map(t => (
          <button key={t} onClick={() => setTab(t)}
            className={`text-xs px-4 py-1.5 rounded-full border transition-colors capitalize
              ${tab === t ? 'bg-accent border-accent text-white' : 'border-dark-border text-gray-400'}`}>
            {t === 'news' ? '📰 News' : '📅 Events'}
          </button>
        ))}
      </div>

      {tab === 'news' && (
        news.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-48 text-gray-500">
            <div className="text-4xl mb-2">📰</div>
            <div className="text-sm">No news yet</div>
          </div>
        ) : (
          <div className="space-y-2">
            {news.map((a: any, i: number) => <NewsCard key={i} article={a} />)}
          </div>
        )
      )}

      {tab === 'calendar' && (
        events.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-48 text-gray-500">
            <div className="text-4xl mb-2">📅</div>
            <div className="text-sm">No upcoming events</div>
          </div>
        ) : (
          <div className="space-y-2">
            {events.map((e: any, i: number) => <EventCard key={i} event={e} />)}
          </div>
        )
      )}
    </div>
  )
}

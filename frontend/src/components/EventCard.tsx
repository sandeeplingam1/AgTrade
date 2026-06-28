const impactColors: Record<string, string> = {
  high: 'text-red border-red/30 bg-red/5',
  medium: 'text-yellow-400 border-yellow-400/30 bg-yellow-400/5',
  low: 'text-gray-300 border-gray-600 bg-gray-800',
}

export default function EventCard({ event }: { event: any }) {
  const impact = event.impact || 'low'
  const time = event.timestamp ? new Date(event.timestamp) : null
  const now = Date.now()
  const msLeft = time ? time.getTime() - now : 0
  const hoursLeft = msLeft > 0 ? Math.floor(msLeft / 3600000) : 0
  const minsLeft = msLeft > 0 ? Math.floor((msLeft % 3600000) / 60000) : 0

  return (
    <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
      <div className="flex justify-between items-center">
        <div>
          <div className="text-sm font-medium">{event.title}</div>
          <div className="text-xs text-gray-400 mt-0.5">{event.country} · {event.currency}</div>
        </div>
        <span className={`text-xs px-2 py-0.5 rounded-full border ${impactColors[impact] || impactColors.low}`}>
          {impact.toUpperCase()}
        </span>
      </div>
      <div className="flex justify-between text-xs text-gray-400 mt-2">
        <span>{time?.toLocaleString() || 'N/A'}</span>
        {msLeft > 0 && <span className="text-accent">in {hoursLeft}h {minsLeft}m</span>}
        {msLeft <= 0 && <span className="text-gray-500">Past</span>}
      </div>
      {(event.previous || event.forecast) && (
        <div className="flex gap-4 text-xs text-gray-400 mt-2">
          {event.previous && <span>Prev: {event.previous}</span>}
          {event.forecast && <span>Forecast: {event.forecast}</span>}
        </div>
      )}
    </div>
  )
}

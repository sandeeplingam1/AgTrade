const labels: Record<string, string> = {
  bullish: 'Bullish', bearish: 'Bearish', slightly_bullish: 'Slightly Bullish',
  slightly_bearish: 'Slightly Bearish', neutral: 'Neutral',
}
const colors: Record<string, string> = {
  bullish: 'text-green border-green/30 bg-green/5',
  bearish: 'text-red border-red/30 bg-red/5',
  neutral: 'text-gray-300 border-gray-600 bg-gray-800',
}

export default function NewsCard({ article }: { article: any }) {
  const sentiment = article.sentiment_label || 'neutral'
  return (
    <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <div className="text-sm font-medium line-clamp-2">{article.title}</div>
          <div className="text-xs text-gray-400 mt-1 line-clamp-2">{article.summary}</div>
        </div>
        <span className={`text-xs px-2 py-0.5 rounded-full border whitespace-nowrap ${colors[sentiment] || colors.neutral}`}>
          {labels[sentiment] || sentiment}
        </span>
      </div>
      <div className="flex justify-between text-xs text-gray-500 mt-2">
        <span>{article.source}</span>
        {article.published_at && <span>{new Date(article.published_at).toLocaleDateString()}</span>}
      </div>
    </div>
  )
}

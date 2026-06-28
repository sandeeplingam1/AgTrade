import { ChevronDown, ChevronUp } from 'lucide-react'

const actionColors: Record<string, string> = {
  buy: 'bg-green/10 text-green border-green/30',
  sell: 'bg-red/10 text-red border-red/30',
  hold: 'bg-gray-800 text-gray-300 border-gray-600',
}

export default function SignalCard({ signal }: { signal: any }) {
  const action = signal.action?.toLowerCase() || 'hold'
  const colorClass = actionColors[action] || actionColors.hold
  const Icon = action === 'buy' ? ChevronUp : action === 'sell' ? ChevronDown : () => null

  return (
    <div className="bg-dark-card rounded-xl p-4 border border-dark-border">
      <div className="flex justify-between items-center">
        <div className="flex items-center gap-2">
          <span className="font-semibold">{signal.symbol}</span>
          <span className={`text-xs px-2 py-0.5 rounded-full border flex items-center gap-1 ${colorClass}`}>
            {Icon && <Icon size={12} />}
            {action.toUpperCase()}
          </span>
        </div>
        <span className="text-xs text-gray-400">{signal.regime}</span>
      </div>
      <div className="mt-3">
        <div className="flex justify-between text-xs text-gray-400 mb-1">
          <span>Confidence</span>
          <span>{signal.confidence ? `${(signal.confidence * 100).toFixed(0)}%` : 'N/A'}</span>
        </div>
        <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
          <div className="h-full bg-accent rounded-full transition-all"
            style={{ width: `${(signal.confidence || 0) * 100}%` }} />
        </div>
      </div>
      {signal.reasons?.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {signal.reasons.map((r: string, i: number) => (
            <span key={i} className="text-xs bg-gray-800 px-2 py-0.5 rounded text-gray-400">{r}</span>
          ))}
        </div>
      )}
      <div className="text-xs text-gray-500 mt-2">{signal.timestamp ? new Date(signal.timestamp).toLocaleTimeString() : ''}</div>
    </div>
  )
}

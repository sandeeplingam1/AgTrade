import SignalCard from '../components/SignalCard'

export default function Signals({ data }: { data: any }) {
  const signals = data?.signals || []

  if (!signals.length) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-500">
        <div className="text-4xl mb-2">📡</div>
        <div className="text-sm">Waiting for signals...</div>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="text-sm text-gray-400">Live Signal Feed</div>
      <div className="space-y-2">
        {signals.map((s: any, i: number) => <SignalCard key={i} signal={s} />)}
      </div>
    </div>
  )
}

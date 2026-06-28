import SignalCard from '../components/SignalCard'

export default function Signals({ data }: { data: any }) {
  const signals = data?.signals || []

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      <div>
        <h1 className="text-lg font-bold">Signals</h1>
        <p className="text-xs text-gray-500 mt-0.5">Trading signals from strategy agents (MA Crossover, RSI, Sentiment)</p>
      </div>

      {signals.length === 0 ? (
        <div className="text-center py-16 text-gray-500">
          <div className="text-5xl mb-4">📡</div>
          <div className="font-medium">Waiting for signals</div>
          <div className="text-sm mt-1">Run a backtest or start the bot to generate signals.</div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {signals.map((s: any, i: number) => <SignalCard key={i} signal={s} />)}
        </div>
      )}
    </div>
  )
}

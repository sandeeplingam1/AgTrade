import PositionCard from '../components/PositionCard'

export default function PositionsPage({ data }: { data: any }) {
  const positions = data?.positions || []

  return (
    <div className="space-y-4 max-w-4xl mx-auto">
      <div>
        <h1 className="text-lg font-bold">Positions</h1>
        <p className="text-xs text-gray-500 mt-0.5">Currently open trades</p>
      </div>

      {positions.length === 0 ? (
        <div className="text-center py-16 text-gray-500">
          <div className="text-5xl mb-4">📭</div>
          <div className="font-medium">No open positions</div>
          <div className="text-sm mt-1">Trades appear here when the bot enters a position.</div>
        </div>
      ) : (
        <>
          <div className="text-xs text-gray-500">{positions.length} open</div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {positions.map((pos: any, i: number) => <PositionCard key={i} pos={pos} />)}
          </div>
        </>
      )}
    </div>
  )
}

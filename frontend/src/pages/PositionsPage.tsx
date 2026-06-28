import PositionCard from '../components/PositionCard'

export default function PositionsPage({ data }: { data: any }) {
  const positions = data?.positions || []

  if (!positions.length) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-500">
        <div className="text-4xl mb-2">📭</div>
        <div className="text-sm">No open positions</div>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="text-sm text-gray-400">Open Positions ({positions.length})</div>
      {positions.map((pos: any, i: number) => <PositionCard key={i} pos={pos} />)}
    </div>
  )
}

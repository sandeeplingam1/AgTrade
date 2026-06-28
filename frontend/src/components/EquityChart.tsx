import { AreaChart, Area, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

interface Props { data: { date: string; equity: number }[] }

export default function EquityChart({ data }: Props) {
  if (!data?.length) return <div className="h-48 flex items-center justify-center text-gray-500 text-sm">No equity data</div>
  const color = (data[data.length - 1]?.equity || 0) >= (data[0]?.equity || 0) ? '#00c853' : '#ff1744'
  return (
    <div className="h-48">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data}>
          <defs>
            <linearGradient id="equityGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={color} stopOpacity={0.3} />
              <stop offset="100%" stopColor={color} stopOpacity={0} />
            </linearGradient>
          </defs>
          <XAxis dataKey="date" hide />
          <YAxis domain={['dataMin', 'dataMax']} hide />
          <Tooltip
            contentStyle={{ background: '#1a1a1a', border: '1px solid #2a2a2a', borderRadius: 8, color: '#fff' }}
            formatter={(v: number) => [`$${v.toFixed(2)}`, 'Equity']}
          />
          <Area type="monotone" dataKey="equity" stroke={color} fill="url(#equityGrad)" strokeWidth={2} dot={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

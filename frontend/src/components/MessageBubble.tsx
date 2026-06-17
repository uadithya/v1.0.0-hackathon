interface Message {
  id: string
  role: 'user' | 'bot'
  text: string
  data?: Record<string, unknown>
  intent?: string
  timestamp: Date
}

interface Props {
  message: Message
}

function PriceCard({ data }: { data: Record<string, unknown> }) {
  const p = data as { crop: string; district: string; modal_price: number; msp?: number; msp_gap_pct?: number; below_msp?: boolean; date?: string }
  return (
    <div className="mt-2 bg-green-50 rounded-xl p-3 border border-green-200 text-sm">
      <div className="flex justify-between items-center">
        <span className="font-semibold capitalize text-mandi-dark">{p.crop} — {p.district}</span>
        <span className={p.below_msp ? 'text-red-600 font-bold' : 'text-green-700 font-bold'}>
          ₹{p.modal_price?.toLocaleString('en-IN')}/qtl
        </span>
      </div>
      {p.msp && (
        <div className="flex justify-between mt-1 text-xs text-gray-600">
          <span>MSP: ₹{p.msp?.toLocaleString('en-IN')}/qtl</span>
          <span className={p.below_msp ? 'text-red-500 font-semibold' : 'text-green-600 font-semibold'}>
            {p.msp_gap_pct !== undefined ? (p.msp_gap_pct > 0 ? '+' : '') + p.msp_gap_pct?.toFixed(1) + '% vs MSP' : ''}
            {p.below_msp && ' ⚠ BELOW MSP'}
          </span>
        </div>
      )}
      {p.date && <div className="text-xs text-gray-400 mt-1">Date: {p.date}</div>}
    </div>
  )
}

function WeatherCard({ data }: { data: Record<string, unknown> }) {
  const w = data as { district: string; forecast: Array<{ date: string; temp_max: number; temp_min: number; precipitation_mm: number; description: string; crop_alerts: string[] }> }
  if (!w.forecast?.length) return null
  return (
    <div className="mt-2 space-y-2">
      {w.forecast.map((day, i) => (
        <div key={i} className="bg-blue-50 rounded-xl p-3 border border-blue-200 text-sm">
          <div className="flex justify-between items-center">
            <span className="font-semibold text-blue-800">{i === 0 ? 'Today' : i === 1 ? 'Tomorrow' : 'Day 3'} — {day.description}</span>
            <span className="text-blue-700">{day.temp_min}°–{day.temp_max}°C</span>
          </div>
          <div className="text-xs text-blue-600 mt-0.5">Rain: {day.precipitation_mm}mm</div>
          {day.crop_alerts?.map((alert, j) => (
            <div key={j} className="text-xs bg-yellow-100 text-yellow-800 rounded px-2 py-0.5 mt-1">⚠ {alert}</div>
          ))}
        </div>
      ))}
    </div>
  )
}

function PredictionCard({ data }: { data: Record<string, unknown> }) {
  const p = data as { crop: string; district: string; trend: string; predicted_prices: number[]; explanation: string; confidence_pct: number }
  return (
    <div className="mt-2 bg-purple-50 rounded-xl p-3 border border-purple-200 text-sm">
      <div className="flex justify-between items-center mb-1">
        <span className="font-semibold capitalize text-purple-800">7-Day Forecast: {p.crop}</span>
        <span className={p.trend === 'rising' ? 'text-green-600 font-bold' : p.trend === 'falling' ? 'text-red-600 font-bold' : 'text-gray-600 font-bold'}>
          {p.trend === 'rising' ? '↑ Rising' : p.trend === 'falling' ? '↓ Falling' : '→ Stable'}
        </span>
      </div>
      <p className="text-xs text-gray-600 mt-1">{p.explanation}</p>
      <p className="text-xs text-purple-600 mt-1">Confidence: {p.confidence_pct}%</p>
    </div>
  )
}

export default function MessageBubble({ message }: Props) {
  const isUser = message.role === 'user'
  const time = message.timestamp.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div className={`max-w-[85%] px-4 py-2 ${isUser ? 'chat-bubble-user' : 'chat-bubble-bot'}`}>
        <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.text}</p>
        {!isUser && message.data && (
          <>
            {(message.data as Record<string, unknown>).price && <PriceCard data={(message.data as Record<string, unknown>).price as Record<string, unknown>} />}
            {(message.data as Record<string, unknown>).weather && <WeatherCard data={(message.data as Record<string, unknown>).weather as Record<string, unknown>} />}
            {(message.data as Record<string, unknown>).prediction && <PredictionCard data={(message.data as Record<string, unknown>).prediction as Record<string, unknown>} />}
          </>
        )}
        <div className={`text-right text-xs mt-1 ${isUser ? 'text-green-700' : 'text-gray-400'}`}>{time}</div>
      </div>
    </div>
  )
}

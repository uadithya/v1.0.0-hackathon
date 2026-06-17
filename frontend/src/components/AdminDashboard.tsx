import { useEffect, useState } from 'react'
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts'
import { getAdminDashboard } from '../services/api'

const COLORS = ['#075E54', '#128C7E', '#25D366', '#DCF8C6', '#34B7F1']

interface DashboardData {
  total_farmers: number
  total_queries: number
  active_alerts: number
  queries_by_district: { district: string; count: number }[]
  scheme_uptake: { scheme: string; total: number; eligible: number }[]
  recent_queries: { id: number; raw_query: string; intent: string; channel: string; created_at: string }[]
  price_trends: { crop: string; district: string; price: number; date: string }[]
}

export default function AdminDashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    getAdminDashboard()
      .then(setData)
      .catch(() => setError('Failed to load dashboard'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin w-8 h-8 border-4 border-mandi-dark border-t-transparent rounded-full" /></div>
  if (error) return <div className="text-red-500 text-center p-8">{error}</div>
  if (!data) return null

  const schemeData = data.scheme_uptake.flatMap(s => [
    { name: s.scheme + ' Eligible', value: s.eligible },
    { name: s.scheme + ' Not Eligible', value: s.total - s.eligible },
  ])

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-mandi-dark">Admin Dashboard</h1>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'Total Farmers', value: data.total_farmers, icon: '👨‍🌾', color: 'bg-green-50 border-green-200' },
          { label: 'Total Queries', value: data.total_queries, icon: '💬', color: 'bg-blue-50 border-blue-200' },
          { label: 'Active Alerts', value: data.active_alerts, icon: '🔔', color: 'bg-yellow-50 border-yellow-200' },
          { label: 'Districts Covered', value: data.queries_by_district.length, icon: '📍', color: 'bg-purple-50 border-purple-200' },
        ].map(stat => (
          <div key={stat.label} className={`rounded-xl p-4 border ${stat.color}`}>
            <div className="text-2xl mb-1">{stat.icon}</div>
            <div className="text-2xl font-bold text-gray-800">{stat.value}</div>
            <div className="text-xs text-gray-500 mt-0.5">{stat.label}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
          <h3 className="font-semibold text-gray-700 mb-3">Queries by District</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data.queries_by_district}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="district" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#075E54" radius={[4,4,0,0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
          <h3 className="font-semibold text-gray-700 mb-3">Scheme Uptake</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={schemeData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                {schemeData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Legend />
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 md:col-span-2">
          <h3 className="font-semibold text-gray-700 mb-3">Tomato Price Trend — Nashik (30 days)</h3>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart data={data.price_trends}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="date" tick={{ fontSize: 10 }} tickFormatter={d => d.slice(5)} />
              <YAxis tick={{ fontSize: 11 }} unit="₹" />
              <Tooltip formatter={(v) => [`₹${v}/qtl`, 'Modal Price']} />
              <Line type="monotone" dataKey="price" stroke="#075E54" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white rounded-xl p-4 shadow-sm border border-gray-100">
        <h3 className="font-semibold text-gray-700 mb-3">Recent Query Log</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-gray-500 border-b">
                <th className="pb-2 pr-4">Query</th>
                <th className="pb-2 pr-4">Intent</th>
                <th className="pb-2 pr-4">Channel</th>
                <th className="pb-2">Time</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_queries.map(q => (
                <tr key={q.id} className="border-b border-gray-50 hover:bg-gray-50">
                  <td className="py-2 pr-4 max-w-xs truncate">{q.raw_query || '—'}</td>
                  <td className="py-2 pr-4">
                    <span className="bg-green-100 text-green-800 text-xs px-2 py-0.5 rounded-full">{q.intent || 'general'}</span>
                  </td>
                  <td className="py-2 pr-4 text-gray-500">{q.channel}</td>
                  <td className="py-2 text-gray-400 text-xs">{q.created_at ? new Date(q.created_at).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' }) : '—'}</td>
                </tr>
              ))}
              {data.recent_queries.length === 0 && <tr><td colSpan={4} className="py-4 text-center text-gray-400">No queries yet</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

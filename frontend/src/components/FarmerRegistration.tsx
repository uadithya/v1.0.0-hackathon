import { useState } from 'react'
import { registerFarmer, type Farmer } from '../services/api'

const DISTRICTS = ['nashik', 'pune', 'aurangabad', 'nagpur', 'latur', 'delhi', 'ludhiana', 'amritsar', 'hyderabad', 'warangal', 'kurnool', 'chennai', 'coimbatore', 'bengaluru', 'indore']
const LANGUAGES = [{ value: 'en', label: 'English' }, { value: 'hi', label: 'हिंदी' }, { value: 'mr', label: 'मराठी' }, { value: 'te', label: 'తెలుగు' }, { value: 'pa', label: 'ਪੰਜਾਬੀ' }]

interface Props {
  onRegistered: (farmer: Farmer) => void
}

export default function FarmerRegistration({ onRegistered }: Props) {
  const [form, setForm] = useState({ name: '', phone: '', district: 'nashik', land_hectares: 1, language: 'en' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const farmer = await registerFarmer(form)
      onRegistered(farmer)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Registration failed. Please try again.'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black bg-opacity-60 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-6">
        <div className="text-center mb-6">
          <span className="text-4xl">🌾</span>
          <h2 className="text-2xl font-bold text-mandi-dark mt-2">Welcome to MandiBuddy</h2>
          <p className="text-gray-500 text-sm mt-1">Your farm market intelligence assistant</p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Full Name</label>
            <input required className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-mandi-teal"
              placeholder="Enter your name" value={form.name}
              onChange={e => setForm(f => ({ ...f, name: e.target.value }))} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Phone Number</label>
            <input required className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-mandi-teal"
              placeholder="+91 9876543210" value={form.phone}
              onChange={e => setForm(f => ({ ...f, phone: e.target.value }))} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">District</label>
            <select required className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-mandi-teal capitalize"
              value={form.district} onChange={e => setForm(f => ({ ...f, district: e.target.value }))}>
              {DISTRICTS.map(d => <option key={d} value={d} className="capitalize">{d.charAt(0).toUpperCase() + d.slice(1)}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Land Holding (hectares)</label>
            <input required type="number" step="0.1" min="0.1" max="100"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-mandi-teal"
              value={form.land_hectares} onChange={e => setForm(f => ({ ...f, land_hectares: parseFloat(e.target.value) }))} />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Preferred Language</label>
            <select className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-mandi-teal"
              value={form.language} onChange={e => setForm(f => ({ ...f, language: e.target.value }))}>
              {LANGUAGES.map(l => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>
          </div>
          {error && <p className="text-red-500 text-sm">{error}</p>}
          <button type="submit" disabled={loading}
            className="w-full bg-mandi-dark text-white font-semibold py-3 rounded-lg hover:bg-mandi-teal transition-colors disabled:opacity-60">
            {loading ? 'Registering...' : 'Get Started'}
          </button>
        </form>
      </div>
    </div>
  )
}

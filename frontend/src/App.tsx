import { Routes, Route, Link, useLocation } from 'react-router-dom'
import ChatPage from './pages/ChatPage'
import AdminPage from './pages/AdminPage'

export default function App() {
  const location = useLocation()
  const isAdmin = location.pathname === '/admin'

  return (
    <div className="min-h-screen bg-gray-100">
      <nav className="bg-mandi-dark text-white px-4 py-3 flex items-center justify-between shadow-md">
        <div className="flex items-center gap-2">
          <span className="text-2xl">🌾</span>
          <span className="font-bold text-lg tracking-wide">MandiBuddy</span>
          <span className="text-xs bg-mandi-teal px-2 py-0.5 rounded-full ml-1">Farm Intelligence</span>
        </div>
        <div className="flex gap-4 text-sm">
          <Link to="/" className={!isAdmin ? 'font-semibold border-b-2 border-mandi-green pb-0.5' : 'opacity-70 hover:opacity-100'}>
            Chat
          </Link>
          <Link to="/admin" className={isAdmin ? 'font-semibold border-b-2 border-mandi-green pb-0.5' : 'opacity-70 hover:opacity-100'}>
            Admin
          </Link>
        </div>
      </nav>
      <Routes>
        <Route path="/" element={<ChatPage />} />
        <Route path="/admin" element={<AdminPage />} />
      </Routes>
    </div>
  )
}

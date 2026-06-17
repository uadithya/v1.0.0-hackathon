import { useState, useEffect } from 'react'
import ChatInterface from '../components/ChatInterface'
import FarmerRegistration from '../components/FarmerRegistration'
import type { Farmer } from '../services/api'

export default function ChatPage() {
  const [farmer, setFarmer] = useState<Farmer | null>(null)
  const [showRegistration, setShowRegistration] = useState(false)

  useEffect(() => {
    const stored = localStorage.getItem('mandibuddy_farmer')
    if (stored) {
      setFarmer(JSON.parse(stored))
    } else {
      setShowRegistration(true)
    }
  }, [])

  const handleRegistered = (f: Farmer) => {
    localStorage.setItem('mandibuddy_farmer', JSON.stringify(f))
    setFarmer(f)
    setShowRegistration(false)
  }

  return (
    <div className="max-w-2xl mx-auto h-[calc(100vh-60px)] flex flex-col">
      {showRegistration && <FarmerRegistration onRegistered={handleRegistered} />}
      <ChatInterface farmer={farmer} />
    </div>
  )
}

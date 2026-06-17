import { useState, useRef, useEffect } from 'react'
import { sendQuery, type Farmer, type QueryResponse } from '../services/api'
import MessageBubble from './MessageBubble'

interface Message {
  id: string
  role: 'user' | 'bot'
  text: string
  data?: QueryResponse['data']
  intent?: string
  timestamp: Date
}

const SUGGESTIONS = [
  'tomato price nashik',
  'wheat price ludhiana',
  'weather pune',
  'check eligibility schemes',
  'FPO near hyderabad',
  'predict onion price nashik',
]

const LANG_OPTIONS = [
  { value: 'en', label: 'EN' },
  { value: 'hi', label: 'हि' },
  { value: 'mr', label: 'मर' },
  { value: 'te', label: 'తె' },
  { value: 'pa', label: 'ਪੰ' },
]

interface Props {
  farmer: Farmer | null
}

export default function ChatInterface({ farmer }: Props) {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '0',
      role: 'bot',
      text: farmer
        ? `Jai Kisan, ${farmer.name}! 🌾 Ask me about mandi prices, weather, government schemes, or nearby FPOs.`
        : 'Welcome to MandiBuddy! Register to get personalised farm advisories.',
      timestamp: new Date(),
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [language, setLanguage] = useState(farmer?.language || 'en')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  useEffect(() => {
    if (farmer) {
      setLanguage(farmer.language || 'en')
      setMessages([{
        id: '0',
        role: 'bot',
        text: `Jai Kisan, ${farmer.name}! 🌾 Ask me about mandi prices, weather, government schemes, or nearby FPOs.`,
        timestamp: new Date(),
      }])
    }
  }, [farmer])

  const sendMessage = async (text: string) => {
    if (!text.trim() || loading) return
    const userMsg: Message = { id: Date.now().toString(), role: 'user', text, timestamp: new Date() }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setLoading(true)
    try {
      const resp = await sendQuery({ farmer_id: farmer?.id, message: text, language })
      const botMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'bot',
        text: resp.response_text,
        data: resp.data,
        intent: resp.intent,
        timestamp: new Date(),
      }
      setMessages(prev => [...prev, botMsg])
    } catch {
      setMessages(prev => [...prev, { id: (Date.now() + 1).toString(), role: 'bot', text: 'Sorry, I could not process your request. Please try again.', timestamp: new Date() }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex flex-col h-full bg-white shadow-xl rounded-lg overflow-hidden">
      <div className="bg-mandi-dark px-4 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-mandi-teal rounded-full flex items-center justify-center text-xl">🌾</div>
          <div>
            <p className="text-white font-semibold text-sm">MandiBuddy</p>
            <p className="text-green-300 text-xs">{farmer ? `${farmer.district} • ${farmer.land_hectares}ha` : 'Farm Market Intelligence'}</p>
          </div>
        </div>
        <div className="flex gap-1">
          {LANG_OPTIONS.map(l => (
            <button key={l.value} onClick={() => setLanguage(l.value)}
              className={`px-2 py-1 rounded text-xs font-medium transition-colors ${language === l.value ? 'bg-mandi-green text-white' : 'bg-white bg-opacity-20 text-white hover:bg-opacity-30'}`}>
              {l.label}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-gray-50 scrollbar-hide" style={{backgroundImage: 'url("data:image/svg+xml,%3Csvg width=\'40\' height=\'40\' viewBox=\'0 0 40 40\' xmlns=\'http://www.w3.org/2000/svg\'%3E%3Cg fill=\'%23e8f5e9\' fill-opacity=\'0.5\'%3E%3Cpath d=\'M20 20c0-5.5-4.5-10-10-10S0 14.5 0 20s4.5 10 10 10 10-4.5 10-10zm10 0c0 5.5 4.5 10 10 10s10-4.5 10-10-4.5-10-10-10-10 4.5-10 10z\'/%3E%3C/g%3E%3C/svg%3E")'}}>
        {messages.map(msg => <MessageBubble key={msg.id} message={msg} />)}
        {loading && (
          <div className="flex gap-1 p-3">
            <div className="w-2 h-2 bg-mandi-teal rounded-full animate-bounce" style={{animationDelay:'0ms'}} />
            <div className="w-2 h-2 bg-mandi-teal rounded-full animate-bounce" style={{animationDelay:'150ms'}} />
            <div className="w-2 h-2 bg-mandi-teal rounded-full animate-bounce" style={{animationDelay:'300ms'}} />
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="px-3 py-2 bg-white border-t border-gray-100">
        <div className="flex gap-2 overflow-x-auto pb-1 scrollbar-hide">
          {SUGGESTIONS.map(s => (
            <button key={s} onClick={() => sendMessage(s)}
              className="whitespace-nowrap text-xs bg-gray-100 hover:bg-gray-200 text-gray-600 px-3 py-1 rounded-full transition-colors">
              {s}
            </button>
          ))}
        </div>
      </div>

      <div className="px-4 py-3 bg-white border-t border-gray-200 flex gap-2">
        <input
          className="flex-1 border border-gray-300 rounded-full px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-mandi-teal"
          placeholder="Ask about mandi prices, weather, schemes..."
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && sendMessage(input)}
          disabled={loading}
        />
        <button onClick={() => sendMessage(input)} disabled={loading || !input.trim()}
          className="w-10 h-10 bg-mandi-dark hover:bg-mandi-teal rounded-full flex items-center justify-center text-white disabled:opacity-50 transition-colors flex-shrink-0">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" className="w-5 h-5">
            <path d="M3.478 2.405a.75.75 0 00-.926.94l2.432 7.905H13.5a.75.75 0 010 1.5H4.984l-2.432 7.905a.75.75 0 00.926.94 60.519 60.519 0 0018.445-8.986.75.75 0 000-1.218A60.517 60.517 0 003.478 2.405z" />
          </svg>
        </button>
      </div>
    </div>
  )
}

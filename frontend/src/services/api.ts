import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const api = axios.create({ baseURL: BASE_URL })

export interface Farmer {
  id: number
  name: string
  phone: string
  district: string
  land_hectares: number
  language: string
}

export interface QueryResponse {
  intent: string
  crop: string | null
  district: string | null
  language: string
  response_text: string
  data: Record<string, unknown>
  response_ms: number
}

export const registerFarmer = (data: { name: string; phone: string; district: string; land_hectares: number; language: string }) =>
  api.post<Farmer>('/farmer/register', data).then(r => r.data)

export const getFarmer = (id: number) =>
  api.get<Farmer>(`/farmer/${id}`).then(r => r.data)

export const getPrice = (crop: string, district: string) =>
  api.get(`/price/${crop}/${district}`).then(r => r.data)

export const getWeather = (district: string, crop?: string) =>
  api.get(`/weather/${district}`, { params: crop ? { crop } : {} }).then(r => r.data)

export const getPrediction = (crop: string, district: string) =>
  api.get(`/predict/${crop}/${district}`).then(r => r.data)

export const getEligibility = (farmerId: number) =>
  api.get(`/eligibility/${farmerId}`).then(r => r.data)

export const getFPOs = (district: string) =>
  api.get(`/fpo/${district}`).then(r => r.data)

export const subscribeAlert = (data: { farmer_id: number; crop: string; threshold_pct: number; direction: string }) =>
  api.post('/alert/subscribe', data).then(r => r.data)

export const sendQuery = (data: { farmer_id?: number; message: string; language?: string }) =>
  api.post<QueryResponse>('/query', data).then(r => r.data)

export const getAdminDashboard = () =>
  api.get('/admin/dashboard').then(r => r.data)

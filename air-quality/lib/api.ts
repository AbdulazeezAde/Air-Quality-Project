import axios from 'axios';
import { Platform } from 'react-native';

// Base URL resolution order:
// 1. EXPO_PUBLIC_API_BASE_URL from .env (recommended — works for physical devices)
// 2. Android emulator loopback alias
// 3. Localhost (iOS simulator / web)
//
// For a physical Android/iOS phone you MUST set EXPO_PUBLIC_API_BASE_URL to your
// computer's LAN IP, e.g. http://192.168.1.20:8000 — "localhost" on a phone
// refers to the phone itself, not your machine.
function resolveBaseUrl(): string {
  const fromEnv = process.env.EXPO_PUBLIC_API_BASE_URL;
  if (fromEnv) return fromEnv;
  if (Platform.OS === 'android') return 'http://10.0.2.2:8000';
  return 'http://127.0.0.1:8000';
}

export const API_BASE_URL = resolveBaseUrl();

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

export type CityOut = {
  name: string;
  state: string;
  lat: number;
  lon: number;
  city_enc: number;
  state_enc: number;
  region: string;
  latest_date: string;
  records: number;
  avg_pm25: number;
  avg_aqi: number;
};

export type LocationPredictionResponse = {
  prediction_id: number;
  timestamp: string;
  model: string;
  city: string;
  state: string;
  region: string;
  latitude: number;
  longitude: number;
  distance_km: number | null;
  risk_label: number;
  risk_name: 'Low' | 'Moderate' | 'High';
  probabilities: Record<string, number> | null;
  aqi: number;
  pm25: number;
  pm10: number;
  no2: number;
  so2: number;
  co: number;
  o3: number;
  temperature: number;
  humidity: number;
  wind_speed: number;
  pressure_hpa: number;
  reading_date: string;
  data_source: string;
  external_api_status: string;
};

export type HistoryEntry = {
  id: number;
  timestamp: string;
  city: string;
  state: string;
  region: string;
  model: string;
  risk_label: number;
  risk_name: 'Low' | 'Moderate' | 'High';
  aqi: number;
  pm25: number;
  pm10: number;
  temperature: number;
  humidity: number;
  wind_speed: number;
  data_source: string;
  external_api_status: string;
};

export type HistoryResponse = { total: number; entries: HistoryEntry[] };

export type StatsResponse = {
  days: number;
  total_predictions: number;
  risk_distribution: Record<string, number>;
  most_active_city: string | null;
  average_readings: { aqi: number | null; pm25: number | null; temperature: number | null };
};

export type HealthResponse = {
  status: string;
  models_loaded: string[];
  n_features: number;
  dataset_rows: number;
  supported_cities: number;
};

export const getHealth = () => api.get<HealthResponse>('/health');
export const getCities = () => api.get<{ total: number; cities: CityOut[] }>('/cities');
export const predictByLocation = (payload: { latitude?: number; longitude?: number; city?: string }) =>
  api.post<LocationPredictionResponse>('/predict/location', payload);
export const getPredictionById = (id: number | string) =>
  api.get<LocationPredictionResponse>(`/predict/${id}`);
export const getHistory = (params: Record<string, unknown> = {}) =>
  api.get<HistoryResponse>('/history', { params });
export const getHistoryByCity = (city: string, params: Record<string, unknown> = {}) =>
  api.get<HistoryResponse>(`/history/city/${encodeURIComponent(city)}`, { params });
export const getStats = (days = 30) => api.get<StatsResponse>('/history/stats', { params: { days } });
export const deletePrediction = (id: number | string) => api.delete(`/history/${id}`);

export default api;

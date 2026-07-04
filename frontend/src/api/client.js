import axios from 'axios';

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

export const getHealth = () => api.get('/health');
export const getCities = () => api.get('/cities');
export const predictByLocation = ({ latitude, longitude, city }) =>
  api.post('/predict/location', { latitude, longitude, city });
export const getPredictionById = (id) => api.get(`/predict/${id}`);
export const getHistory = (params = {}) => api.get('/history', { params });
export const getHistoryByCity = (city, params = {}) => api.get(`/history/city/${city}`, { params });
export const getStats = (days = 30) => api.get('/history/stats', { params: { days } });
export const deletePrediction = (id) => api.delete(`/history/${id}`);

export default api;

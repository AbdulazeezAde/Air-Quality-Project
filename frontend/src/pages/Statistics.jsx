import { useEffect, useState } from 'react';
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { getHistory, getStats } from '../api/client.js';
import StatCard from '../components/StatCard.jsx';

export default function Statistics() {
  const [stats, setStats] = useState(null);
  const [history, setHistory] = useState([]);
  useEffect(() => {
    getStats(30).then((res) => setStats(res.data));
    getHistory({ days: 30, limit: 100 }).then((res) => setHistory(res.data.entries.slice().reverse().map((x) => ({ date: x.timestamp.slice(0, 10), aqi: x.aqi }))));
  }, []);
  return <section className="page stack"><header className="page-head"><div><h1>Statistics</h1><p>Recent saved prediction trends.</p></div></header><div className="stat-grid"><StatCard label="Predictions" value={stats?.total_predictions ?? 0} /><StatCard label="Avg AQI" value={stats?.average_readings?.aqi ?? '-'} /><StatCard label="Avg PM2.5" value={stats?.average_readings?.pm25 ?? '-'} /><StatCard label="Most active city" value={stats?.most_active_city ?? '-'} /></div><div className="panel chart-panel"><h2>AQI trend</h2><ResponsiveContainer width="100%" height={260}><LineChart data={history}><XAxis dataKey="date" /><YAxis /><Tooltip /><Line dataKey="aqi" stroke="#2563eb" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer></div></section>;
}

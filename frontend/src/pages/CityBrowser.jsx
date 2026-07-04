import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getCities, predictByLocation } from '../api/client.js';
import ErrorBanner from '../components/ErrorBanner.jsx';

export default function CityBrowser() {
  const [cities, setCities] = useState([]);
  const [query, setQuery] = useState('');
  const [error, setError] = useState('');
  const navigate = useNavigate();
  useEffect(() => { getCities().then((res) => setCities(res.data.cities)).catch((err) => setError(err.message)); }, []);
  const filtered = useMemo(() => cities.filter((c) => `${c.name} ${c.state} ${c.region}`.toLowerCase().includes(query.toLowerCase())), [cities, query]);
  const run = async (city) => { const { data } = await predictByLocation({ city: city.name }); localStorage.setItem('lastPrediction', JSON.stringify(data)); navigate(`/result/${data.prediction_id}`, { state: data }); };
  return <section className="page stack"><header className="page-head"><div><h1>Supported cities</h1><p>One representative city for every Nigerian state and the FCT.</p></div></header><ErrorBanner message={error} /><input className="input" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search city, state, or region" /><div className="city-grid">{filtered.map((city) => <article className="city-card" key={`${city.state}-${city.name}`}><h2>{city.name}</h2><p>{city.state} - {city.region}</p><small>Avg AQI {city.avg_aqi} - Avg PM2.5 {city.avg_pm25}</small><button className="button" onClick={() => run(city)}>Predict</button></article>)}</div></section>;
}

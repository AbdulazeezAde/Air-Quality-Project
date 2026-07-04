import { useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { getPredictionById } from '../api/client.js';
import ErrorBanner from '../components/ErrorBanner.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import RiskBadge from '../components/RiskBadge.jsx';
import StatCard from '../components/StatCard.jsx';

export default function ResultDetail() {
  const { id } = useParams();
  const location = useLocation();
  const [result, setResult] = useState(location.state || null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!result) getPredictionById(id).then((res) => setResult(res.data)).catch((err) => setError(err.message));
  }, [id, result]);

  if (error) return <ErrorBanner message={error} />;
  if (!result) return <LoadingSpinner label="Loading result" />;

  return (
    <section className="page stack">
      <header className="page-head"><div><h1>{result.city}, {result.state}</h1><p>Reading date {result.reading_date} - Source: {result.data_source}</p></div><RiskBadge risk={result.risk_name} /></header>
      <div className="stat-grid readings">
        <StatCard label="AQI" value={result.aqi} />
        <StatCard label="PM2.5" value={result.pm25} sub="ug/m3" />
        <StatCard label="PM10" value={result.pm10} sub="ug/m3" />
        <StatCard label="Temperature" value={`${result.temperature}?C`} />
        <StatCard label="Humidity" value={`${result.humidity}%`} />
        <StatCard label="Wind" value={`${result.wind_speed} m/s`} />
      </div>
      <div className="panel"><h2>Health advice</h2><ul><li>People with asthma or respiratory symptoms should limit strenuous outdoor activity during high-risk periods.</li><li>Keep indoor spaces ventilated when outdoor AQI is moderate and avoid smoke exposure.</li><li>Seek medical care if breathlessness, wheezing, or persistent cough worsens.</li></ul></div>
      <Link className="button" to="/history">View history</Link>
    </section>
  );
}

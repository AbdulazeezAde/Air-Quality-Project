import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getHealth } from '../api/client.js';
import ErrorBanner from '../components/ErrorBanner.jsx';
import RiskBadge from '../components/RiskBadge.jsx';
import StatCard from '../components/StatCard.jsx';

export default function Home() {
  const [health, setHealth] = useState(null);
  const [last, setLast] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    getHealth().then((res) => setHealth(res.data)).catch((err) => setError(err.message));
    try {
      setLast(JSON.parse(localStorage.getItem('lastPrediction') || 'null'));
    } catch {
      localStorage.removeItem('lastPrediction');
      setLast(null);
    }
  }, []);

  return (
    <section className="page stack">
      <header className="page-head"><div><h1>Respiratory risk dashboard</h1><p>Dataset-backed predictions for Nigerian state capitals.</p></div><Link className="button primary" to="/predict/location">Run prediction</Link></header>
      <ErrorBanner message={error} />
      <div className="stat-grid">
        <StatCard label="API status" value={health?.status || 'Checking'} />
        <StatCard label="Models loaded" value={health?.models_loaded?.length ?? '-'} />
        <StatCard label="Supported cities" value={health?.supported_cities ?? '-'} />
        <StatCard label="Features" value={health?.n_features ?? '-'} />
      </div>
      {last && <div className="panel"><div className="panel-row"><div><h2>Last prediction</h2><p>{last.city}, {last.state} - AQI {last.aqi}</p></div><RiskBadge risk={last.risk_name} /></div><Link className="button" to={`/result/${last.prediction_id}`}>View detail</Link></div>}
    </section>
  );
}

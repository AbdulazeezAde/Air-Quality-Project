import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { deletePrediction, getHistory } from '../api/client.js';
import ErrorBanner from '../components/ErrorBanner.jsx';
import RiskBadge from '../components/RiskBadge.jsx';

export default function History() {
  const [history, setHistory] = useState({ total: 0, entries: [] });
  const [error, setError] = useState('');
  const load = () => getHistory({ limit: 100 }).then((res) => setHistory(res.data)).catch((err) => setError(err.message));
  useEffect(() => { load(); }, []);
  const remove = async (id) => { await deletePrediction(id); load(); };

  return <section className="page stack"><header className="page-head"><div><h1>Prediction history</h1><p>{history.total} saved predictions</p></div></header><ErrorBanner message={error} /><div className="table-wrap"><table><thead><tr><th>Date</th><th>City</th><th>AQI</th><th>Risk</th><th>Source</th><th></th></tr></thead><tbody>{history.entries.map((row) => <tr key={row.id}><td>{new Date(row.timestamp).toLocaleString()}</td><td>{row.city}, {row.state}</td><td>{row.aqi}</td><td><RiskBadge risk={row.risk_name} /></td><td>{row.data_source}</td><td className="actions"><Link to={`/result/${row.id}`}>Open</Link><button onClick={() => remove(row.id)}>Delete</button></td></tr>)}</tbody></table></div></section>;
}

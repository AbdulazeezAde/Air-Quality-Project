import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getCities, predictByLocation } from '../api/client.js';
import CitySearch from '../components/CitySearch.jsx';
import ErrorBanner from '../components/ErrorBanner.jsx';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import { useGeolocation } from '../hooks/useGeolocation.js';

export default function PredictLocation() {
  const [cities, setCities] = useState([]);
  const [city, setCity] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const geo = useGeolocation();
  const navigate = useNavigate();

  useEffect(() => { getCities().then((res) => setCities(res.data.cities)).catch((err) => setError(err.message)); }, []);

  const submit = async () => {
    setSubmitting(true); setError('');
    try {
      const payload = city ? { city } : geo.coords;
      const { data } = await predictByLocation(payload || {});
      localStorage.setItem('lastPrediction', JSON.stringify(data));
      navigate(`/result/${data.prediction_id}`, { state: data });
    } catch (err) {
      setError(err.response?.data?.detail?.error || err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="page stack narrow">
      <header className="page-head"><div><h1>Predict by location</h1><p>Use GPS or choose a supported city from the national dataset.</p></div></header>
      <ErrorBanner message={error || geo.error} />
      <div className="panel stack">
        <button className="button" onClick={geo.detect} disabled={geo.loading}>{geo.loading ? 'Detecting...' : 'Use my location'}</button>
        {geo.coords && <p className="muted">Detected: {geo.coords.latitude.toFixed(4)}, {geo.coords.longitude.toFixed(4)}</p>}
        <div className="divider">or</div>
        <CitySearch cities={cities} value={city} onChange={setCity} />
        <button className="button primary" onClick={submit} disabled={submitting || (!city && !geo.coords)}>{submitting ? 'Preparing readings...' : 'Get risk prediction'}</button>
        {submitting && <LoadingSpinner label="Running model prediction" />}
      </div>
    </section>
  );
}

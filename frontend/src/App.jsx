import { NavLink, Route, Routes } from 'react-router-dom';
import Home from './pages/Home.jsx';
import PredictLocation from './pages/PredictLocation.jsx';
import ResultDetail from './pages/ResultDetail.jsx';
import History from './pages/History.jsx';
import Statistics from './pages/Statistics.jsx';
import CityBrowser from './pages/CityBrowser.jsx';

export default function App() {
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">R</span><div><strong>RespiCheck</strong><small>Nigeria</small></div></div>
        <nav>
          <NavLink to="/">Dashboard</NavLink>
          <NavLink to="/predict/location">Predict</NavLink>
          <NavLink to="/cities">Cities</NavLink>
          <NavLink to="/history">History</NavLink>
          <NavLink to="/statistics">Statistics</NavLink>
        </nav>
      </aside>
      <main className="content">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/predict/location" element={<PredictLocation />} />
          <Route path="/result/:id" element={<ResultDetail />} />
          <Route path="/cities" element={<CityBrowser />} />
          <Route path="/history" element={<History />} />
          <Route path="/statistics" element={<Statistics />} />
        </Routes>
      </main>
    </div>
  );
}

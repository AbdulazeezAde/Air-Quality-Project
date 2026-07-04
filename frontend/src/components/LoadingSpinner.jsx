export default function LoadingSpinner({ label = 'Loading...' }) {
  return <div className="loading"><span className="spinner" />{label}</div>;
}

export default function CitySearch({ cities, value, onChange }) {
  return (
    <select className="select" value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">Select a city</option>
      {cities.map((city) => (
        <option key={`${city.state}-${city.name}`} value={city.name}>
          {city.name}, {city.state} - {city.region}
        </option>
      ))}
    </select>
  );
}

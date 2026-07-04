const classes = {
  Low: 'risk risk-low',
  Moderate: 'risk risk-moderate',
  High: 'risk risk-high',
};

export default function RiskBadge({ risk }) {
  return <span className={classes[risk] || 'risk'}>{risk || 'Unknown'}</span>;
}

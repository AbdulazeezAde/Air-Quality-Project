import { useEffect, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { LineChart } from '@/components/line-chart';
import { PageHeader } from '@/components/page-header';
import { Panel } from '@/components/panel';
import { RiskDistribution } from '@/components/risk-distribution';
import { Screen } from '@/components/screen';
import { StatCard } from '@/components/stat-card';
import { Brand } from '@/constants/theme';
import { getHistory, getStats, type StatsResponse } from '@/lib/api';

export default function StatisticsScreen() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [trend, setTrend] = useState<{ date: string; value: number }[]>([]);

  useEffect(() => {
    getStats(30).then((res) => setStats(res.data));
    getHistory({ days: 30, limit: 100 }).then((res) =>
      setTrend(
        res.data.entries
          .slice()
          .reverse()
          .map((x) => ({ date: x.timestamp.slice(0, 10), value: x.aqi }))
      )
    );
  }, []);

  return (
    <Screen>
      <PageHeader title="Statistics" subtitle="Recent saved prediction trends." />
      <View style={styles.grid}>
        <StatCard label="Predictions" value={stats?.total_predictions ?? 0} />
        <StatCard label="Avg AQI" value={stats?.average_readings?.aqi ?? '-'} />
        <StatCard label="Avg PM2.5" value={stats?.average_readings?.pm25 ?? '-'} />
        <StatCard label="Most active city" value={stats?.most_active_city ?? '-'} />
      </View>
      <Panel>
        <Text style={styles.title}>AQI trend</Text>
        <LineChart data={trend} />
      </Panel>
      <Panel>
        <Text style={styles.title}>Risk distribution</Text>
        <RiskDistribution distribution={stats?.risk_distribution ?? {}} />
      </Panel>
    </Screen>
  );
}

const styles = StyleSheet.create({
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  title: {
    fontSize: 17,
    fontWeight: '800',
    color: Brand.text,
  },
});

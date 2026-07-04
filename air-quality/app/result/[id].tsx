import { useEffect, useState } from 'react';
import { Stack, useLocalSearchParams } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { StyleSheet, Text, View } from 'react-native';

import { ErrorBanner } from '@/components/error-banner';
import { LoadingSpinner } from '@/components/loading-spinner';
import { PageHeader } from '@/components/page-header';
import { Panel } from '@/components/panel';
import { RiskBadge } from '@/components/risk-badge';
import { Screen } from '@/components/screen';
import { StatCard } from '@/components/stat-card';
import { Brand } from '@/constants/theme';
import { getPredictionById, type LocationPredictionResponse } from '@/lib/api';

export default function ResultDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const [result, setResult] = useState<LocationPredictionResponse | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!id) return;
    getPredictionById(id)
      .then((res) => setResult(res.data))
      .catch((err) => setError(err.message));
  }, [id]);

  return (
    <>
      <Stack.Screen options={{ title: 'Result', headerShown: true }} />
      <StatusBar style="light" />
      <Screen>
        <ErrorBanner message={error} />
        {!result && !error ? <LoadingSpinner label="Loading result" /> : null}
        {result ? (
          <>
            <PageHeader
              title={`${result.city}, ${result.state}`}
              subtitle={`Reading date ${result.reading_date} · Source: ${result.data_source}`}
              action={<RiskBadge risk={result.risk_name} />}
            />
            <View style={styles.grid}>
              <StatCard label="AQI" value={result.aqi} />
              <StatCard label="PM2.5" value={result.pm25} sub="µg/m³" />
              <StatCard label="PM10" value={result.pm10} sub="µg/m³" />
              <StatCard label="Temperature" value={`${result.temperature}°C`} />
              <StatCard label="Humidity" value={`${result.humidity}%`} />
              <StatCard label="Wind" value={`${result.wind_speed} m/s`} />
            </View>
            <Panel>
              <Text style={styles.title}>Health advice</Text>
              <Text style={styles.bullet}>
                • People with asthma or respiratory symptoms should limit strenuous outdoor activity during
                high-risk periods.
              </Text>
              <Text style={styles.bullet}>
                • Keep indoor spaces ventilated when outdoor AQI is moderate and avoid smoke exposure.
              </Text>
              <Text style={styles.bullet}>
                • Seek medical care if breathlessness, wheezing, or persistent cough worsens.
              </Text>
            </Panel>
          </>
        ) : null}
      </Screen>
    </>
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
    marginBottom: 4,
  },
  bullet: {
    color: Brand.muted,
    lineHeight: 20,
  },
});

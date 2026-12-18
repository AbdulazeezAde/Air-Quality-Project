import { useCallback, useState } from 'react';
import { useFocusEffect, useRouter } from 'expo-router';
import { StyleSheet, Text, View } from 'react-native';

import { ActionCard } from '@/components/action-card';
import { AppButton } from '@/components/app-button';
import { ErrorBanner } from '@/components/error-banner';
import { PageHeader } from '@/components/page-header';
import { Panel } from '@/components/panel';
import { RiskBadge } from '@/components/risk-badge';
import { Screen } from '@/components/screen';
import { StatCard } from '@/components/stat-card';
import { Brand } from '@/constants/theme';
import { getHealth, type HealthResponse, type LocationPredictionResponse } from '@/lib/api';
import { getLastPrediction } from '@/lib/storage';

export default function DashboardScreen() {
  const router = useRouter();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [last, setLast] = useState<LocationPredictionResponse | null>(null);
  const [error, setError] = useState('');

  useFocusEffect(
    useCallback(() => {
      let cancelled = false;
      getHealth()
        .then((res) => !cancelled && setHealth(res.data))
        .catch((err) => !cancelled && setError(err.message));
      getLastPrediction().then((data) => !cancelled && setLast(data));
      return () => {
        cancelled = true;
      };
    }, [])
  );

  return (
    <Screen>
      <PageHeader
        title="Respiratory risk dashboard"
        subtitle="Dataset-backed predictions for Nigerian state capitals."
      />
      <ErrorBanner message={error} />
      <View style={styles.actions}>
        <ActionCard
          icon="locate"
          title="Predict now"
          subtitle="Run a fresh risk prediction by GPS or city"
          onPress={() => router.push('/predict')}
        />
        <ActionCard
          icon="business"
          title="Browse cities"
          subtitle="Explore readings across all supported cities"
          onPress={() => router.push('/cities')}
        />
        <ActionCard
          icon="stats-chart"
          title="Review trends"
          subtitle="See AQI history and risk distribution"
          onPress={() => router.push('/statistics')}
        />
      </View>
      <View style={styles.grid}>
        <StatCard label="API status" value={health?.status ?? 'Checking'} />
        <StatCard label="Models loaded" value={health?.models_loaded?.length ?? '-'} />
        <StatCard label="Supported cities" value={health?.supported_cities ?? '-'} />
        <StatCard label="Features" value={health?.n_features ?? '-'} />
      </View>
      {last ? (
        <Panel>
          <View style={styles.lastRow}>
            <View>
              <Text style={styles.lastTitle}>Last prediction</Text>
              <Text style={styles.lastSub}>
                {last.city}, {last.state} — AQI {last.aqi}
              </Text>
            </View>
            <RiskBadge risk={last.risk_name} />
          </View>
          <AppButton
            label="View detail"
            onPress={() => router.push({ pathname: '/result/[id]', params: { id: String(last.prediction_id) } })}
          />
        </Panel>
      ) : null}
    </Screen>
  );
}

const styles = StyleSheet.create({
  actions: {
    gap: 10,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  lastRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 14,
  },
  lastTitle: {
    fontSize: 17,
    fontWeight: '800',
    color: Brand.text,
  },
  lastSub: {
    color: Brand.muted,
    marginTop: 4,
  },
});

import { useCallback, useState } from 'react';
import { useFocusEffect, useRouter } from 'expo-router';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';

import { ErrorBanner } from '@/components/error-banner';
import { PageHeader } from '@/components/page-header';
import { Panel } from '@/components/panel';
import { RiskBadge } from '@/components/risk-badge';
import { Screen } from '@/components/screen';
import { Brand } from '@/constants/theme';
import { deletePrediction, getHistory, type HistoryEntry } from '@/lib/api';

export default function HistoryScreen() {
  const [history, setHistory] = useState<{ total: number; entries: HistoryEntry[] }>({ total: 0, entries: [] });
  const [error, setError] = useState('');
  const router = useRouter();

  const load = useCallback(() => {
    getHistory({ limit: 100 })
      .then((res) => setHistory(res.data))
      .catch((err) => setError(err.message));
  }, []);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load])
  );

  const remove = async (id: number) => {
    await deletePrediction(id);
    load();
  };

  return (
    <Screen>
      <PageHeader title="Prediction history" subtitle={`${history.total} saved predictions`} />
      <ErrorBanner message={error} />
      <View style={styles.list}>
        {history.entries.map((row) => (
          <Panel key={row.id} style={styles.row}>
            <Pressable
              style={styles.rowMain}
              onPress={() => router.push({ pathname: '/result/[id]', params: { id: String(row.id) } })}>
              <View style={styles.rowTop}>
                <Text style={styles.city}>
                  {row.city}, {row.state}
                </Text>
                <RiskBadge risk={row.risk_name} />
              </View>
              <Text style={styles.meta}>
                {new Date(row.timestamp).toLocaleString()} · AQI {row.aqi} · {row.data_source}
              </Text>
            </Pressable>
            <Pressable style={styles.deleteButton} onPress={() => remove(row.id)} hitSlop={10}>
              <Ionicons name="trash-outline" size={18} color="#b42318" />
            </Pressable>
          </Panel>
        ))}
        {history.entries.length === 0 ? <Text style={styles.empty}>No predictions saved yet.</Text> : null}
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  list: {
    gap: 10,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 14,
    gap: 10,
  },
  rowMain: {
    flex: 1,
    gap: 6,
  },
  rowTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
  },
  city: {
    fontSize: 16,
    fontWeight: '700',
    color: Brand.text,
  },
  meta: {
    color: Brand.mutedLight,
    fontSize: 12,
  },
  deleteButton: {
    padding: 8,
  },
  empty: {
    color: Brand.muted,
    textAlign: 'center',
    marginTop: 24,
  },
});

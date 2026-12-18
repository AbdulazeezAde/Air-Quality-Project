import { useEffect, useMemo, useState } from 'react';
import { useRouter } from 'expo-router';
import { StyleSheet, Text, TextInput, View } from 'react-native';

import { AppButton } from '@/components/app-button';
import { ErrorBanner } from '@/components/error-banner';
import { PageHeader } from '@/components/page-header';
import { Panel } from '@/components/panel';
import { Screen } from '@/components/screen';
import { Brand } from '@/constants/theme';
import { getCities, predictByLocation, type CityOut } from '@/lib/api';
import { saveLastPrediction } from '@/lib/storage';

export default function CitiesScreen() {
  const [cities, setCities] = useState<CityOut[]>([]);
  const [query, setQuery] = useState('');
  const [error, setError] = useState('');
  const [runningKey, setRunningKey] = useState<string | null>(null);
  const router = useRouter();

  useEffect(() => {
    getCities()
      .then((res) => setCities(res.data.cities))
      .catch((err) => setError(err.message));
  }, []);

  const filtered = useMemo(
    () =>
      cities.filter((c) => `${c.name} ${c.state} ${c.region}`.toLowerCase().includes(query.toLowerCase())),
    [cities, query]
  );

  const run = async (city: CityOut) => {
    const key = `${city.state}-${city.name}`;
    setRunningKey(key);
    setError('');
    try {
      const { data } = await predictByLocation({ city: city.name });
      await saveLastPrediction(data);
      router.push({ pathname: '/result/[id]', params: { id: String(data.prediction_id) } });
    } catch (err: any) {
      setError(err?.message || 'Prediction failed.');
    } finally {
      setRunningKey(null);
    }
  };

  return (
    <Screen>
      <PageHeader title="Supported cities" subtitle="One representative city for every Nigerian state and the FCT." />
      <ErrorBanner message={error} />
      <TextInput
        value={query}
        onChangeText={setQuery}
        placeholder="Search city, state, or region"
        placeholderTextColor={Brand.mutedLight}
        style={styles.input}
      />
      <View style={styles.list}>
        {filtered.map((city) => {
          const key = `${city.state}-${city.name}`;
          return (
            <Panel key={key} style={styles.card}>
              <Text style={styles.cityName}>{city.name}</Text>
              <Text style={styles.citySub}>
                {city.state} · {city.region}
              </Text>
              <Text style={styles.cityStats}>
                Avg AQI {city.avg_aqi} · Avg PM2.5 {city.avg_pm25}
              </Text>
              <AppButton
                label="Predict"
                onPress={() => run(city)}
                loading={runningKey === key}
                disabled={runningKey !== null}
              />
            </Panel>
          );
        })}
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({
  input: {
    minHeight: 48,
    borderWidth: 1,
    borderColor: Brand.border,
    borderRadius: Brand.radius.sm,
    backgroundColor: Brand.surface,
    paddingHorizontal: 14,
    color: Brand.text,
  },
  list: {
    gap: 12,
  },
  card: {
    gap: 6,
  },
  cityName: {
    fontSize: 17,
    fontWeight: '800',
    color: Brand.text,
  },
  citySub: {
    color: Brand.mutedLight,
  },
  cityStats: {
    color: Brand.mutedLight,
    marginBottom: 6,
  },
});

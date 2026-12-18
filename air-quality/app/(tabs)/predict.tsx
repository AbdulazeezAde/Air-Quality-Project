import { Ionicons } from '@expo/vector-icons';
import { useEffect, useState } from 'react';
import { useRouter } from 'expo-router';
import { StyleSheet, Text, View } from 'react-native';

import { AppButton } from '@/components/app-button';
import { CitySelect } from '@/components/city-select';
import { ErrorBanner } from '@/components/error-banner';
import { LoadingSpinner } from '@/components/loading-spinner';
import { PageHeader } from '@/components/page-header';
import { Panel } from '@/components/panel';
import { Screen } from '@/components/screen';
import { Brand } from '@/constants/theme';
import { useGeolocation } from '@/hooks/use-geolocation';
import { getCities, predictByLocation, type CityOut } from '@/lib/api';
import { saveLastPrediction } from '@/lib/storage';

const STEPS = [
  { icon: 'locate' as const, text: 'Share your GPS location or pick a supported city.' },
  { icon: 'analytics' as const, text: 'We match the nearest live readings — PM2.5, PM10, gases, and weather.' },
  { icon: 'shield-checkmark' as const, text: 'Our trained model scores the respiratory risk in seconds.' },
];

const RECOMMENDATIONS = [
  'People with asthma, COPD, or other respiratory conditions should keep quick-relief medication on hand during Moderate or High risk periods.',
  'Limit strenuous outdoor activity and prefer early morning or indoor exercise when air quality is poor.',
  'Ventilate indoor spaces when outdoor AQI is Low, and keep windows closed while pollution is High.',
  'Children, older adults, and pregnant women are more sensitive to poor air quality — check readings before outdoor plans.',
];

export default function PredictScreen() {
  const [cities, setCities] = useState<CityOut[]>([]);
  const [city, setCity] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const geo = useGeolocation();
  const router = useRouter();

  useEffect(() => {
    getCities()
      .then((res) => setCities(res.data.cities))
      .catch((err) => setError(err.message));
  }, []);

  const submit = async () => {
    setSubmitting(true);
    setError('');
    try {
      const payload = city ? { city } : geo.coords ?? {};
      const { data } = await predictByLocation(payload);
      await saveLastPrediction(data);
      router.push({ pathname: '/result/[id]', params: { id: String(data.prediction_id) } });
    } catch (err: any) {
      setError(err?.response?.data?.detail?.error || err?.message || 'Prediction failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Screen>
      <PageHeader title="Predict by location" subtitle="Use GPS or choose a supported city from the national dataset." />

      <Panel>
        <Text style={styles.sectionTitle}>How it works</Text>
        <View style={styles.stepList}>
          {STEPS.map((step, i) => (
            <View key={i} style={styles.stepRow}>
              <View style={styles.stepIcon}>
                <Ionicons name={step.icon} size={16} color={Brand.primary} />
              </View>
              <Text style={styles.stepText}>{step.text}</Text>
            </View>
          ))}
        </View>
      </Panel>

      <ErrorBanner message={error || geo.error} />
      <Panel>
        <AppButton
          label={geo.loading ? 'Detecting…' : 'Use my location'}
          onPress={geo.detect}
          disabled={geo.loading}
        />
        {geo.coords ? (
          <Text style={styles.muted}>
            Detected: {geo.coords.latitude.toFixed(4)}, {geo.coords.longitude.toFixed(4)}
          </Text>
        ) : null}
        <Text style={styles.divider}>or</Text>
        <CitySelect cities={cities} value={city} onChange={setCity} />
        <AppButton
          label={submitting ? 'Preparing readings…' : 'Get risk prediction'}
          variant="primary"
          onPress={submit}
          disabled={submitting || (!city && !geo.coords)}
          loading={submitting}
        />
        {submitting ? <LoadingSpinner label="Running model prediction" /> : null}
      </Panel>

      <Panel>
        <Text style={styles.sectionTitle}>Health recommendations</Text>
        <View style={styles.recList}>
          {RECOMMENDATIONS.map((tip, i) => (
            <Text key={i} style={styles.recItem}>
              • {tip}
            </Text>
          ))}
        </View>
      </Panel>
    </Screen>
  );
}

const styles = StyleSheet.create({
  muted: {
    color: Brand.muted,
  },
  divider: {
    textAlign: 'center',
    color: Brand.divider,
    fontSize: 13,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '800',
    color: Brand.text,
  },
  stepList: {
    gap: 12,
  },
  stepRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 10,
  },
  stepIcon: {
    width: 30,
    height: 30,
    borderRadius: 10,
    backgroundColor: '#e8f8ef',
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 1,
  },
  stepText: {
    flex: 1,
    color: Brand.muted,
    lineHeight: 19,
  },
  recList: {
    gap: 8,
  },
  recItem: {
    color: Brand.muted,
    lineHeight: 20,
  },
});

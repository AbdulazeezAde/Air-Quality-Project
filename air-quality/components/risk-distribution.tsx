import { StyleSheet, Text, View } from 'react-native';

import { Brand } from '@/constants/theme';

const ORDER: (keyof typeof Brand.risk)[] = ['Low', 'Moderate', 'High'];

export function RiskDistribution({ distribution }: { distribution: Record<string, number> }) {
  const total = ORDER.reduce((sum, key) => sum + (distribution[key] ?? 0), 0);

  return (
    <View style={styles.wrap}>
      {ORDER.map((key) => {
        const count = distribution[key] ?? 0;
        const pct = total > 0 ? Math.round((count / total) * 100) : 0;
        const palette = Brand.risk[key];
        return (
          <View key={key} style={styles.row}>
            <View style={styles.labelRow}>
              <View style={[styles.dot, { backgroundColor: palette.text }]} />
              <Text style={styles.label}>{key}</Text>
              <Text style={styles.count}>
                {count} · {pct}%
              </Text>
            </View>
            <View style={styles.track}>
              <View style={[styles.fill, { width: `${pct}%`, backgroundColor: palette.text }]} />
            </View>
          </View>
        );
      })}
      {total === 0 ? <Text style={styles.empty}>No predictions saved yet.</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    gap: 14,
  },
  row: {
    gap: 6,
  },
  labelRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  label: {
    flex: 1,
    fontWeight: '700',
    color: Brand.text,
  },
  count: {
    color: Brand.mutedLight,
    fontSize: 12,
  },
  track: {
    height: 10,
    borderRadius: 5,
    backgroundColor: '#eef2f0',
    overflow: 'hidden',
  },
  fill: {
    height: '100%',
    borderRadius: 5,
  },
  empty: {
    color: Brand.mutedLight,
    textAlign: 'center',
  },
});

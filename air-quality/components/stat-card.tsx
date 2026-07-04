import { StyleSheet, Text, View } from 'react-native';

import { Brand } from '@/constants/theme';

export function StatCard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <View style={styles.card}>
      <Text style={styles.label}>{label}</Text>
      <Text style={styles.value} numberOfLines={2} adjustsFontSizeToFit>
        {value}
      </Text>
      {sub ? <Text style={styles.sub}>{sub}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    flexGrow: 1,
    flexBasis: '47%',
    backgroundColor: Brand.surface,
    borderRadius: Brand.radius.sm,
    borderWidth: 1,
    borderColor: Brand.border,
    padding: 16,
  },
  label: {
    color: Brand.mutedLight,
    fontSize: 13,
  },
  value: {
    marginTop: 8,
    fontSize: 22,
    fontWeight: '800',
    color: '#102826',
  },
  sub: {
    marginTop: 4,
    color: Brand.mutedLight,
    fontSize: 12,
  },
});

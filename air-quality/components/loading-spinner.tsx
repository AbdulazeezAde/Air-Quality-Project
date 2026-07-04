import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';

import { Brand } from '@/constants/theme';

export function LoadingSpinner({ label = 'Loading…' }: { label?: string }) {
  return (
    <View style={styles.row}>
      <ActivityIndicator color={Brand.primary} />
      <Text style={styles.label}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    paddingVertical: 8,
  },
  label: {
    color: Brand.muted,
  },
});

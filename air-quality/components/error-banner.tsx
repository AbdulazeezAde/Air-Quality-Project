import { StyleSheet, Text } from 'react-native';

import { Brand } from '@/constants/theme';

export function ErrorBanner({ message }: { message?: string | null }) {
  if (!message) return null;
  return <Text style={styles.banner}>{message}</Text>;
}

const styles = StyleSheet.create({
  banner: {
    backgroundColor: Brand.error.bg,
    color: Brand.error.text,
    borderWidth: 1,
    borderColor: Brand.error.border,
    borderRadius: Brand.radius.sm,
    paddingVertical: 12,
    paddingHorizontal: 14,
    overflow: 'hidden',
  },
});

import { StyleSheet, View, type ViewProps } from 'react-native';

import { Brand } from '@/constants/theme';

export function Panel({ style, ...rest }: ViewProps) {
  return <View style={[styles.panel, style]} {...rest} />;
}

const styles = StyleSheet.create({
  panel: {
    backgroundColor: Brand.surface,
    borderWidth: 1,
    borderColor: Brand.border,
    borderRadius: Brand.radius.sm,
    padding: 18,
    gap: 12,
  },
});

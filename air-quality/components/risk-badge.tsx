import { StyleSheet, Text, View } from 'react-native';

import { Brand } from '@/constants/theme';

type RiskName = 'Low' | 'Moderate' | 'High' | string | undefined;

export function RiskBadge({ risk }: { risk: RiskName }) {
  const palette = (risk && Brand.risk[risk as keyof typeof Brand.risk]) || {
    bg: '#eef2f0',
    text: '#3a4a47',
    border: '#cbd5d1',
  };
  return (
    <View style={[styles.badge, { backgroundColor: palette.bg, borderColor: palette.border }]}>
      <Text style={[styles.text, { color: palette.text }]}>{risk || 'Unknown'}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    alignSelf: 'flex-start',
    borderRadius: Brand.radius.pill,
    borderWidth: 1,
    paddingVertical: 6,
    paddingHorizontal: 12,
  },
  text: {
    fontSize: 13,
    fontWeight: '800',
  },
});

import { DefaultTheme, ThemeProvider } from '@react-navigation/native';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import 'react-native-reanimated';

import { Brand } from '@/constants/theme';

export const unstable_settings = {
  anchor: '(tabs)',
};

const RespiCheckTheme = {
  ...DefaultTheme,
  colors: {
    ...DefaultTheme.colors,
    primary: Brand.primary,
    background: Brand.background,
    card: Brand.sidebar,
    text: '#ffffff',
    border: Brand.border,
    notification: Brand.primary,
  },
};

export default function RootLayout() {
  return (
    <ThemeProvider value={RespiCheckTheme}>
      <Stack>
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen
          name="result/[id]"
          options={{
            headerShown: true,
            headerStyle: { backgroundColor: Brand.sidebar },
            headerTintColor: '#ffffff',
            headerTitleStyle: { fontWeight: '700' },
          }}
        />
      </Stack>
      <StatusBar style="dark" />
    </ThemeProvider>
  );
}

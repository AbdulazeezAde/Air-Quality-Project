/**
 * RespiCheck Nigeria brand palette — mirrors frontend/src/styles.css so the
 * mobile app feels like the same product as the web dashboard.
 */

import { Platform } from 'react-native';

const tintColorLight = '#16835f';
const tintColorDark = '#44b78b';

export const Colors = {
  light: {
    text: '#17202a',
    background: '#f4f7f6',
    tint: tintColorLight,
    icon: '#687977',
    tabIconDefault: '#8a9895',
    tabIconSelected: tintColorLight,
  },
  dark: {
    text: '#eef4f2',
    background: '#0c211f',
    tint: tintColorDark,
    icon: '#9fb8b2',
    tabIconDefault: '#7f9994',
    tabIconSelected: tintColorDark,
  },
};

// Brand tokens taken 1:1 from the web app's styles.css so both platforms
// share the exact same look and feel.
export const Brand = {
  background: '#f4f7f6',
  surface: '#ffffff',
  text: '#17202a',
  muted: '#61716f',
  mutedLight: '#74827f',
  sidebar: '#0f2f2e',
  sidebarActive: '#1c4a47',
  sidebarText: '#d9ece8',
  mark: '#44b78b',
  primary: '#16835f',
  primaryText: '#ffffff',
  buttonBg: '#e5eeeb',
  buttonText: '#123330',
  border: '#dfe8e5',
  divider: '#72817e',
  error: {
    bg: '#fff1f1',
    text: '#9f1c1c',
    border: '#ffc9c9',
  },
  risk: {
    Low: { bg: '#e8f8ef', text: '#166534', border: '#86efac' },
    Moderate: { bg: '#fff4df', text: '#9a5800', border: '#f4c36b' },
    High: { bg: '#feecec', text: '#b42318', border: '#f5a3a0' },
  },
  radius: {
    sm: 8,
    md: 14,
    lg: 22,
    pill: 999,
  },
};

export const Fonts = Platform.select({
  ios: {
    sans: 'system-ui',
    serif: 'ui-serif',
    rounded: 'ui-rounded',
    mono: 'ui-monospace',
  },
  default: {
    sans: 'normal',
    serif: 'serif',
    rounded: 'normal',
    mono: 'monospace',
  },
  web: {
    sans: "Inter, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
    serif: "Georgia, 'Times New Roman', serif",
    rounded: "'SF Pro Rounded', 'Hiragino Maru Gothic ProN', Meiryo, 'MS PGothic', sans-serif",
    mono: "SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', 'Courier New', monospace",
  },
});

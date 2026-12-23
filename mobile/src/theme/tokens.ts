/**
 * Design tokens — the single source of truth for colors, spacing, type and shape.
 * Components must use these instead of hard-coded values.
 */

const palette = {
  ink950: '#0B0F14',
  ink900: '#111821',
  ink800: '#1A2430',
  ink700: '#263343',
  ink500: '#5B6B7F',
  ink300: '#A3B0C0',
  ink100: '#E6EBF1',
  ink50: '#F4F6F9',
  white: '#FFFFFF',
  blue500: '#2E7CF6',
  blue400: '#5B9BFF',
  green500: '#1FA971',
  amber500: '#E8A317',
  red500: '#E5484D',
} as const;

export type ColorTokens = {
  background: string;
  surface: string;
  surfaceRaised: string;
  border: string;
  text: string;
  textMuted: string;
  primary: string;
  onPrimary: string;
  success: string;
  warning: string;
  danger: string;
  /** Used for anything estimated (e.g. GPS mileage) so it never looks "confirmed". */
  estimated: string;
  tabInactive: string;
};

export const lightColors: ColorTokens = {
  background: palette.ink50,
  surface: palette.white,
  surfaceRaised: palette.white,
  border: palette.ink100,
  text: palette.ink950,
  textMuted: palette.ink500,
  primary: palette.blue500,
  onPrimary: palette.white,
  success: palette.green500,
  warning: palette.amber500,
  danger: palette.red500,
  estimated: palette.ink500,
  tabInactive: palette.ink300,
};

export const darkColors: ColorTokens = {
  background: palette.ink950,
  surface: palette.ink900,
  surfaceRaised: palette.ink800,
  border: palette.ink700,
  text: palette.ink50,
  textMuted: palette.ink300,
  primary: palette.blue400,
  onPrimary: palette.ink950,
  success: palette.green500,
  warning: palette.amber500,
  danger: palette.red500,
  estimated: palette.ink300,
  tabInactive: palette.ink500,
};

export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 } as const;

export const radius = { sm: 8, md: 12, lg: 16, pill: 999 } as const;

export const typography = {
  display: { fontSize: 28, lineHeight: 34, fontWeight: '700' },
  title: { fontSize: 20, lineHeight: 26, fontWeight: '700' },
  subtitle: { fontSize: 16, lineHeight: 22, fontWeight: '600' },
  body: { fontSize: 15, lineHeight: 21, fontWeight: '400' },
  caption: { fontSize: 13, lineHeight: 18, fontWeight: '400' },
  label: { fontSize: 12, lineHeight: 16, fontWeight: '600', letterSpacing: 0.4 },
} as const;

export type TypographyVariant = keyof typeof typography;

export type Theme = {
  dark: boolean;
  colors: ColorTokens;
  spacing: typeof spacing;
  radius: typeof radius;
  typography: typeof typography;
};

export const lightTheme: Theme = { dark: false, colors: lightColors, spacing, radius, typography };
export const darkTheme: Theme = { dark: true, colors: darkColors, spacing, radius, typography };

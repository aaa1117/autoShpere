import { Text, type TextProps } from 'react-native';

import { type TypographyVariant, useTheme } from '@/theme';

type Props = TextProps & {
  variant?: TypographyVariant;
  tone?: 'default' | 'muted' | 'primary' | 'danger' | 'estimated';
};

export function AppText({ variant = 'body', tone = 'default', style, ...rest }: Props) {
  const { colors, typography } = useTheme();
  const color = {
    default: colors.text,
    muted: colors.textMuted,
    primary: colors.primary,
    danger: colors.danger,
    estimated: colors.estimated,
  }[tone];
  return <Text style={[typography[variant], { color }, style]} {...rest} />;
}

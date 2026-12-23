import { View } from 'react-native';

import { useTheme } from '@/theme';

import { AppText } from './AppText';

export type BadgeStatus = 'ok' | 'dueSoon' | 'overdue' | 'estimated' | 'info';

export function StatusBadge({ status, label }: { status: BadgeStatus; label: string }) {
  const { colors, radius, spacing } = useTheme();
  const color = {
    ok: colors.success,
    dueSoon: colors.warning,
    overdue: colors.danger,
    estimated: colors.estimated,
    info: colors.primary,
  }[status];
  return (
    <View
      style={{
        alignSelf: 'flex-start',
        flexDirection: 'row',
        alignItems: 'center',
        gap: spacing.xs,
        paddingHorizontal: spacing.sm,
        paddingVertical: 2,
        borderRadius: radius.pill,
        borderWidth: 1,
        borderColor: color,
      }}
    >
      <View style={{ width: 6, height: 6, borderRadius: 3, backgroundColor: color }} />
      <AppText variant="label" style={{ color }}>
        {label}
      </AppText>
    </View>
  );
}

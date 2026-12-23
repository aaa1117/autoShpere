import { Ionicons } from '@expo/vector-icons';
import type { ComponentProps } from 'react';
import { View } from 'react-native';

import { useTheme } from '@/theme';

import { AppText } from './AppText';
import { Button } from './Button';
import { Card } from './Card';

type Props = {
  icon: ComponentProps<typeof Ionicons>['name'];
  title: string;
  message: string;
  actionLabel?: string;
  onAction?: () => void;
};

export function EmptyState({ icon, title, message, actionLabel, onAction }: Props) {
  const { colors, spacing } = useTheme();
  return (
    <Card style={{ alignItems: 'center', paddingVertical: spacing.xxl }}>
      <Ionicons name={icon} size={40} color={colors.primary} />
      <View style={{ alignItems: 'center', gap: spacing.xs }}>
        <AppText variant="subtitle">{title}</AppText>
        <AppText tone="muted" style={{ textAlign: 'center' }}>
          {message}
        </AppText>
      </View>
      {actionLabel && onAction ? (
        <Button label={actionLabel} onPress={onAction} style={{ marginTop: spacing.sm }} />
      ) : null}
    </Card>
  );
}

import { Ionicons } from '@expo/vector-icons';
import type { ComponentProps } from 'react';
import { View } from 'react-native';

import { AppText, Card, Screen } from '@/components';
import { useTheme } from '@/theme';

type Action = {
  icon: ComponentProps<typeof Ionicons>['name'];
  title: string;
  description: string;
  stage: number;
};

const QUICK_ACTIONS: Action[] = [
  { icon: 'speedometer-outline', title: 'Odometer reading', description: 'Enter what your dashboard shows', stage: 4 },
  { icon: 'build-outline', title: 'Service or repair', description: 'Oil change, tyres, brakes…', stage: 5 },
  { icon: 'wallet-outline', title: 'Expense', description: 'Fuel, Salik, parking, insurance…', stage: 6 },
  { icon: 'alarm-outline', title: 'Reminder', description: 'By date or by kilometres', stage: 7 },
];

export default function AddScreen() {
  const { colors, spacing } = useTheme();
  return (
    <Screen title="Add" subtitle="What would you like to record?">
      {QUICK_ACTIONS.map((action) => (
        <Card key={action.title} style={{ opacity: 0.6 }} accessibilityLabel={action.title}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.md }}>
            <Ionicons name={action.icon} size={28} color={colors.primary} />
            <View style={{ flex: 1 }}>
              <AppText variant="subtitle">{action.title}</AppText>
              <AppText variant="caption" tone="muted">
                {action.description}
              </AppText>
            </View>
            <AppText variant="label" tone="muted">
              STAGE {action.stage}
            </AppText>
          </View>
        </Card>
      ))}
    </Screen>
  );
}

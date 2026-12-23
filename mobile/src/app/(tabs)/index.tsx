import { router } from 'expo-router';
import { View } from 'react-native';

import { AppText, Card, EmptyState, Screen, StatusBadge } from '@/components';
import { formatKm } from '@/lib/format';
import { useTheme } from '@/theme';

export default function HomeScreen() {
  const { spacing } = useTheme();
  return (
    <Screen title="AutoSphere" subtitle="Your cars, service and costs in one place.">
      <EmptyState
        icon="car-sport-outline"
        title="Add your first car"
        message="Track mileage, maintenance and expenses for each of your vehicles."
        actionLabel="Add a car"
        onAction={() => router.navigate('/cars')}
      />

      {/* Design-system preview: how a vehicle summary will look (Stage 4). */}
      <Card accessibilityLabel="Example vehicle card">
        <AppText variant="label" tone="muted">
          PREVIEW · EXAMPLE CAR
        </AppText>
        <AppText variant="title">Toyota Land Cruiser</AppText>
        <View style={{ gap: spacing.xs }}>
          <AppText>Odometer {formatKm(84200)}</AppText>
          <AppText tone="estimated">Estimated now {formatKm(84950, { estimated: true })}</AppText>
        </View>
        <View style={{ flexDirection: 'row', gap: spacing.sm, flexWrap: 'wrap' }}>
          <StatusBadge status="dueSoon" label="OIL CHANGE IN 300 KM" />
          <StatusBadge status="ok" label="INSURANCE OK" />
        </View>
      </Card>
    </Screen>
  );
}

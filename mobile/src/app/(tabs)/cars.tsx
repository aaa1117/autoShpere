import { EmptyState, Screen } from '@/components';

export default function CarsScreen() {
  return (
    <Screen title="My Cars">
      <EmptyState
        icon="car-outline"
        title="No cars yet"
        message="Adding vehicles arrives in Stage 3."
      />
    </Screen>
  );
}

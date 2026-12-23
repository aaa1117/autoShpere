import { EmptyState, Screen } from '@/components';

export default function ServiceScreen() {
  return (
    <Screen title="Service" subtitle="Maintenance history and upcoming reminders.">
      <EmptyState
        icon="construct-outline"
        title="No service records yet"
        message="Maintenance records arrive in Stage 5, reminders in Stage 7."
      />
    </Screen>
  );
}

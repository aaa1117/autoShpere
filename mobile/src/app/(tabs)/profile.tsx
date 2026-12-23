import { useEffect, useState } from 'react';
import { View } from 'react-native';

import { ApiError } from '@/api/client';
import { getReadiness } from '@/api/health';
import { AppText, Button, Card, Screen, StatusBadge } from '@/components';
import { useDeviceCapabilities } from '@/features/device/useDeviceCapabilities';
import { config } from '@/lib/config';
import { useTheme } from '@/theme';

type ServerState = { kind: 'checking' } | { kind: 'ok' } | { kind: 'error'; message: string };

async function loadServerState(): Promise<ServerState> {
  try {
    const health = await getReadiness();
    return health.status === 'ok' ? { kind: 'ok' } : { kind: 'error', message: 'Database unavailable' };
  } catch (e) {
    return { kind: 'error', message: e instanceof ApiError ? e.message : 'Unexpected error' };
  }
}

export default function ProfileScreen() {
  const { spacing } = useTheme();
  const [server, setServer] = useState<ServerState>({ kind: 'checking' });
  const { capabilities, trackingMode } = useDeviceCapabilities();

  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true; // ignore results that arrive after leaving the screen
    loadServerState().then((next) => {
      if (active) setServer(next);
    });
    return () => {
      active = false;
    };
  }, [attempt]);

  const check = () => {
    setServer({ kind: 'checking' });
    setAttempt((n) => n + 1);
  };

  return (
    <Screen title="Profile" subtitle="Sign-in arrives in Stage 2.">
      <Card>
        <AppText variant="subtitle">Server connection</AppText>
        <AppText variant="caption" tone="muted">
          {config.apiUrl}
        </AppText>
        {server.kind === 'checking' && <StatusBadge status="info" label="CHECKING…" />}
        {server.kind === 'ok' && <StatusBadge status="ok" label="CONNECTED" />}
        {server.kind === 'error' && (
          <View style={{ gap: spacing.xs }}>
            <StatusBadge status="overdue" label="NOT CONNECTED" />
            <AppText variant="caption" tone="muted">
              {server.message}
            </AppText>
          </View>
        )}
        <Button label="Check again" variant="secondary" onPress={check} />
      </Card>

      <Card>
        <AppText variant="subtitle">Mileage tracking on this phone</AppText>
        <StatusBadge
          status={trackingMode === 'automatic-capable' ? 'ok' : 'estimated'}
          label={trackingMode === 'automatic-capable' ? 'AUTOMATIC POSSIBLE' : 'MANUAL ONLY'}
        />
        <AppText variant="caption" tone="muted">
          {capabilities
            ? `${capabilities.manufacturer} ${capabilities.model} · Android API ${capabilities.androidSdkInt} · Google Play Services: ${capabilities.googlePlayServices ? 'yes' : 'no'}`
            : 'Native tracking module not available in this build.'}
        </AppText>
      </Card>
    </Screen>
  );
}

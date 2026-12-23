import type { DeviceCapabilities, TrackingMode } from './DriveDetect.types';

/** Lowest Android version we will support for automatic tracking (Android 10). */
export const MIN_SDK_FOR_AUTO_TRACKING = 29;

/**
 * Decide whether automatic trip detection may be offered on this device.
 * Pure function — easy to unit test without a phone.
 */
export function resolveTrackingMode(caps: DeviceCapabilities | null): TrackingMode {
  if (!caps) return 'manual-only';
  if (!caps.googlePlayServices) return 'manual-only';
  if (caps.androidSdkInt < MIN_SDK_FOR_AUTO_TRACKING) return 'manual-only';
  return 'automatic-capable';
}

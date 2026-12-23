import DriveDetect from './src/DriveDetectModule';
import type { DeviceCapabilities } from './src/DriveDetect.types';

export * from './src/DriveDetect.types';
export { resolveTrackingMode, MIN_SDK_FOR_AUTO_TRACKING } from './src/trackingMode';

/** Device capabilities, or `null` if the native module isn't available (iOS, tests, Expo Go). */
export function getCapabilities(): DeviceCapabilities | null {
  return DriveDetect?.getCapabilities() ?? null;
}

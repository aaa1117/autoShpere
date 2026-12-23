import { NativeModule, requireOptionalNativeModule } from 'expo';

import type { DeviceCapabilities } from './DriveDetect.types';

declare class DriveDetectNativeModule extends NativeModule {
  getCapabilities(): DeviceCapabilities;
}

/**
 * `null` when the native code isn't in the running binary
 * (iOS for now, Expo Go, web, or unit tests).
 */
export default requireOptionalNativeModule<DriveDetectNativeModule>('DriveDetect');

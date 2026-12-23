/** What the phone can do, as reported by the native Android module. */
export type DeviceCapabilities = {
  androidSdkInt: number;
  manufacturer: string;
  model: string;
  /** False on e.g. Huawei phones without Google services → manual mileage only. */
  googlePlayServices: boolean;
};

/**
 * - `automatic-capable`: automatic trip detection can be offered (Stage 9+).
 * - `manual-only`: the user enters odometer readings themselves.
 */
export type TrackingMode = 'automatic-capable' | 'manual-only';

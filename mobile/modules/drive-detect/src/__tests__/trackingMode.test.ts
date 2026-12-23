import type { DeviceCapabilities } from '../DriveDetect.types';
import { resolveTrackingMode } from '../trackingMode';

const pixel: DeviceCapabilities = {
  androidSdkInt: 35,
  manufacturer: 'Google',
  model: 'Pixel 9',
  googlePlayServices: true,
};

describe('resolveTrackingMode', () => {
  it('offers automatic tracking on a modern phone with Google Play Services', () => {
    expect(resolveTrackingMode(pixel)).toBe('automatic-capable');
  });
  it('is manual-only without Google Play Services (e.g. recent Huawei)', () => {
    expect(resolveTrackingMode({ ...pixel, manufacturer: 'HUAWEI', googlePlayServices: false })).toBe(
      'manual-only',
    );
  });
  it('is manual-only below Android 10', () => {
    expect(resolveTrackingMode({ ...pixel, androidSdkInt: 28 })).toBe('manual-only');
  });
  it('is manual-only when the native module is unavailable', () => {
    expect(resolveTrackingMode(null)).toBe('manual-only');
  });
});

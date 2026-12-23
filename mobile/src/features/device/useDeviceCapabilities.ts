import { getCapabilities, resolveTrackingMode } from 'drive-detect';
import { useMemo } from 'react';

/** Reads native device capabilities once and derives the mileage tracking mode. */
export function useDeviceCapabilities() {
  return useMemo(() => {
    let capabilities = null;
    try {
      capabilities = getCapabilities();
    } catch {
      capabilities = null;
    }
    return { capabilities, trackingMode: resolveTrackingMode(capabilities) };
  }, []);
}

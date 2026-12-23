/**
 * Runtime configuration. EXPO_PUBLIC_* variables are embedded into the app at build
 * time — never put secrets in them.
 */
export const config = {
  apiUrl: (process.env.EXPO_PUBLIC_API_URL ?? 'http://10.0.2.2:8000').replace(/\/+$/, ''),
} as const;

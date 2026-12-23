import { apiRequest } from './client';

export type Health = { status: 'ok' | 'unavailable'; database: 'ok' | 'unavailable' | null };

export const getReadiness = () => apiRequest<Health>('/health/ready', { timeoutMs: 5_000 });

/**
 * Display formatting. Internal units: kilometres and money in minor units (fils).
 */

const kmFormatter = new Intl.NumberFormat('en-AE', { maximumFractionDigits: 0 });

/** 84200 → "84,200 km"; estimated values get "≈" so they never look confirmed. */
export function formatKm(km: number, options: { estimated?: boolean } = {}): string {
  const text = `${kmFormatter.format(Math.round(km))} km`;
  return options.estimated ? `≈ ${text}` : text;
}

/** 12550 (fils) → "AED 125.50". Amounts are integers in minor units to avoid rounding errors. */
export function formatMoney(minorUnits: number, currency = 'AED'): string {
  if (!Number.isInteger(minorUnits)) {
    throw new Error('Money must be an integer number of minor units');
  }
  const major = minorUnits / 100;
  const amount = new Intl.NumberFormat('en-AE', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(major);
  return `${currency} ${amount}`;
}

/** Converts user input like "125.5" to minor units (12550). Returns null if invalid. */
export function parseMoneyInput(input: string): number | null {
  const cleaned = input.replace(/,/g, '').trim();
  if (!/^\d+(\.\d{1,2})?$/.test(cleaned)) return null;
  const [whole, fraction = ''] = cleaned.split('.');
  return Number(whole) * 100 + Number(fraction.padEnd(2, '0'));
}

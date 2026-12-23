import { formatKm, formatMoney, parseMoneyInput } from '../format';

describe('formatKm', () => {
  it('formats confirmed kilometres with separators', () => {
    expect(formatKm(84200)).toBe('84,200 km');
  });
  it('marks estimated values so they never look confirmed', () => {
    expect(formatKm(84950.4, { estimated: true })).toBe('≈ 84,950 km');
  });
});

describe('formatMoney', () => {
  it('formats fils as AED', () => {
    expect(formatMoney(12550)).toBe('AED 125.50');
    expect(formatMoney(0)).toBe('AED 0.00');
  });
  it('rejects non-integer minor units', () => {
    expect(() => formatMoney(10.5)).toThrow();
  });
});

describe('parseMoneyInput', () => {
  it.each([
    ['125', 12500],
    ['125.5', 12550],
    ['125.05', 12505],
    ['1,250.00', 125000],
    [' 7 ', 700],
  ])('parses %p', (input, expected) => {
    expect(parseMoneyInput(input)).toBe(expected);
  });
  it.each(['', 'abc', '-5', '1.234', '1.2.3'])('rejects %p', (input) => {
    expect(parseMoneyInput(input)).toBeNull();
  });
});

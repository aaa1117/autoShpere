import { fireEvent, render, screen } from '@testing-library/react-native';

import { Button, StatusBadge, TextField } from '@/components';

describe('design system components', () => {
  it('Button calls onPress', async () => {
    const onPress = jest.fn();
    await render(<Button label="Save" onPress={onPress} />);
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it('disabled Button does not call onPress', async () => {
    const onPress = jest.fn();
    await render(<Button label="Save" onPress={onPress} disabled />);
    await fireEvent.press(screen.getByRole('button', { name: 'Save' }));
    expect(onPress).not.toHaveBeenCalled();
  });

  it('TextField shows the error instead of the hint', async () => {
    await render(<TextField label="Odometer" hint="As shown on your dashboard" error="Must be a number" />);
    expect(screen.getByText('Must be a number')).toBeTruthy();
    expect(screen.queryByText('As shown on your dashboard')).toBeNull();
  });

  it('StatusBadge renders its label', async () => {
    await render(<StatusBadge status="dueSoon" label="OIL CHANGE DUE" />);
    expect(screen.getByText('OIL CHANGE DUE')).toBeTruthy();
  });
});

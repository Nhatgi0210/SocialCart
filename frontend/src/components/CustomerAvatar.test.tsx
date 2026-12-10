import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';
import type { Customer } from '../services/inbox';
import { CustomerAvatar } from './CustomerAvatar';

const customer: Customer = {
  id: '550e8400-e29b-41d4-a716-000000000001',
  name: 'Lan',
  platform: 'FACEBOOK',
  platform_user_id: 'test-sender',
  platform_account_id: 'test-page',
  avatar_url: null,
  created_at: '2026-12-06T00:00:00Z',
};

it.each([
  ['đặng Minh', 'Đ'],
  ['[Demo] Lan', 'L'],
  ['', '?'],
])('uses the fallback for customer name "%s" without an avatar', (name, fallback) => {
  render(<CustomerAvatar customer={{ ...customer, name }} />);

  expect(screen.getByText(fallback)).toBeVisible();
});

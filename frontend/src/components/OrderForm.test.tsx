import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import MockAdapter from 'axios-mock-adapter';
import { expect, it, vi } from 'vitest';
import { api } from '../services/api';
import type { Conversation, PageResult } from '../services/inbox';
import type { Product } from '../services/products';
import { OrderForm } from './OrderForm';

const createdAt = '2026-12-06T00:00:00Z';
const conversation: Conversation = {
  id: '550e8400-e29b-41d4-a716-000000000001',
  customer: {
    id: '550e8400-e29b-41d4-a716-000000000002',
    name: 'Lan',
    platform: 'FACEBOOK',
    platform_user_id: 'test-sender',
    platform_account_id: 'test-page',
    created_at: createdAt,
  },
  platform: 'FACEBOOK',
  status: 'IN_PROGRESS',
  ai_status: 'SELLER_HANDLING',
  is_read: true,
  version: 1,
  last_message_at: createdAt,
  last_message_preview: 'Mình muốn đặt áo.',
  created_at: createdAt,
};

const productId = '550e8400-e29b-41d4-a716-000000000003';
const catalog: PageResult<Product> = {
  success: true,
  data: [{
    id: productId,
    name: 'Áo thun',
    description: '',
    image_url: null,
    status: 'ACTIVE',
    total_stock: 10,
    variants: [{
      id: '550e8400-e29b-41d4-a716-000000000004',
      product_id: productId,
      name: 'M',
      price: 150_000,
      stock: 10,
      low_stock_threshold: 0,
      version: 1,
    }],
    created_at: createdAt,
  }],
  meta: { page: 1, limit: 20, total: 1 },
};

it('keeps the draft open and ready to retry when creating an order fails', async () => {
  const mock = new MockAdapter(api);
  mock.onGet('/products').reply(200, catalog);
  mock.onPost('/orders').reply(503, {
    success: false,
    error: { code: 'SERVICE_UNAVAILABLE', message: 'Upstream unavailable' },
  });

  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const user = userEvent.setup();
  const onClose = vi.fn();
  const onSaved = vi.fn();
  const view = render(
    <QueryClientProvider client={client}>
      <OrderForm conversation={conversation} onClose={onClose} onSaved={onSaved} />
    </QueryClientProvider>,
  );

  try {
    const recipient = screen.getByRole('textbox', { name: 'Người nhận' });
    await user.clear(recipient);
    await user.type(recipient, 'Lan Nguyễn');
    await user.type(screen.getByRole('textbox', { name: 'Số điện thoại' }), '0901234567');
    await user.type(screen.getByRole('textbox', { name: 'Địa chỉ giao hàng' }), '12 Đường Hoa');
    await user.type(screen.getByRole('textbox', { name: 'Ghi chú' }), 'Giao sau 17 giờ');

    await user.type(screen.getByRole('combobox', { name: 'Tìm sản phẩm để thêm biến thể' }), 'Áo');
    await user.click(await screen.findByRole('option', { name: /Áo thun · M/ }));
    const quantity = screen.getByRole('spinbutton', { name: 'Số lượng Áo thun · M' });
    await user.clear(quantity);
    await user.type(quantity, '2');
    await user.click(screen.getByRole('button', { name: 'Tạo đơn chờ' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Upstream unavailable');
    expect(screen.getByRole('dialog', { name: 'Tạo đơn hàng thủ công' })).toBeVisible();
    expect(screen.getByRole('textbox', { name: 'Người nhận' })).toHaveValue('Lan Nguyễn');
    expect(screen.getByRole('textbox', { name: 'Số điện thoại' })).toHaveValue('0901234567');
    expect(screen.getByRole('textbox', { name: 'Địa chỉ giao hàng' })).toHaveValue('12 Đường Hoa');
    expect(screen.getByRole('textbox', { name: 'Ghi chú' })).toHaveValue('Giao sau 17 giờ');
    expect(screen.getByRole('spinbutton', { name: 'Số lượng Áo thun · M' })).toHaveValue(2);
    expect(screen.getByRole('button', { name: 'Tạo đơn chờ' })).toBeEnabled();
    expect(onClose).not.toHaveBeenCalled();
    expect(onSaved).not.toHaveBeenCalled();
  } finally {
    view.unmount();
    client.clear();
    mock.restore();
  }
});

import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ThemeProvider } from '@mui/material';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, useLocation, useRoutes } from 'react-router-dom';
import MockAdapter from 'axios-mock-adapter';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { routes } from '../router';
import { api } from '../services/api';
import { eventConsumer, useRealtime } from '../socket/realtime';
import { useSession } from '../stores/session';
import { tokenData } from '../test/fixtures';
import { theme } from '../theme';

let mock: MockAdapter;
let client: QueryClient;

const sampleStats = {
  date: '2026-12-06',
  timezone: 'Asia/Ho_Chi_Minh' as const,
  new_conversations_today: 5,
  needs_seller: 2,
  unprocessed_conversations: 7,
  pending_orders: 3,
  low_stock_variants: 4,
};

function LocationProbe() {
  const location = useLocation();
  const content = useRoutes(routes);
  return <>
    <output aria-label="Test location">{location.pathname + location.search}</output>
    {content}
  </>;
}

function mount(initialPath = '/dashboard') {
  return render(
    <QueryClientProvider client={client}>
      <ThemeProvider theme={theme}>
        <MemoryRouter initialEntries={[initialPath]} future={{ v7_relativeSplatPath: true, v7_startTransition: true }}>
          <LocationProbe />
        </MemoryRouter>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  useSession.getState().accept(tokenData);
  useRealtime.setState({ status: 'connected' });
  mock = new MockAdapter(api);
  mock.onGet('/conversations').reply(200, { success: true, data: [], meta: { page: 1, limit: 1, total: 0 } });
  mock.onGet('/orders').reply(200, { success: true, data: [], meta: { page: 1, limit: 20, total: 0 } });
  mock.onGet('/products').reply(200, { success: true, data: [], meta: { page: 1, limit: 10, total: 0 } });
  client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
});

afterEach(() => {
  mock.restore();
  client.clear();
  useSession.getState().clear();
  useRealtime.setState({ status: 'connecting' });
});

describe('DashboardPage (DASH-01)', () => {
  it('renders stats from API with Vietnam date and handles loading/error/retry', async () => {
    mock.onGet('/dashboard/stats').replyOnce(503);
    mock.onGet('/dashboard/stats').reply(200, { success: true, data: sampleStats });

    mount();
    expect(screen.getByRole('status', { name: 'Đang tải dữ liệu' })).toBeVisible();
    expect(await screen.findByRole('alert')).toHaveTextContent('Chưa tải được dữ liệu.');

    await userEvent.click(screen.getByRole('button', { name: 'Thử lại' }));
    expect(await screen.findByText('Ngày thống kê: 2026-12-06 (Asia/Ho_Chi_Minh)')).toBeVisible();
    expect(screen.getByRole('link', { name: /Hội thoại mới hôm nay: 5/ })).toBeVisible();
    expect(screen.getByRole('link', { name: /Cần xử lý: 2/ })).toBeVisible();
    expect(screen.getByRole('link', { name: /Hội thoại chưa xử lý: 7/ })).toBeVisible();
    expect(screen.getByRole('link', { name: /Đơn chờ xác nhận: 3/ })).toBeVisible();
    expect(screen.getByRole('link', { name: /Sản phẩm sắp \/ hết hàng: 4/ })).toBeVisible();
  });

  it('displays all five zero counts without warning badges', async () => {
    mock.onGet('/dashboard/stats').reply(200, {
      success: true,
      data: {
        ...sampleStats,
        new_conversations_today: 0,
        needs_seller: 0,
        unprocessed_conversations: 0,
        pending_orders: 0,
        low_stock_variants: 0,
      },
    });

    mount();

    const cards = await screen.findAllByRole('link', { name: /: 0\b/ });
    expect(cards).toHaveLength(5);
    for (const card of cards) {
      expect(within(card).getByText('0')).toBeVisible();
    }
    expect(screen.queryByText('Cần tiếp quản')).not.toBeInTheDocument();
    expect(screen.queryByText('Cần nhập kho')).not.toBeInTheDocument();
  });

  it.each([
    [/Hội thoại mới hôm nay: 5/, '/inbox?status=NEW'],
    [/Cần xử lý: 2/, '/inbox?ai_status=NEEDS_SELLER'],
    [/Đơn chờ xác nhận: 3/, '/orders?status=PENDING'],
    [/Sản phẩm sắp \/ hết hàng: 4/, '/products?low_stock=true'],
  ])('navigates from card %s to %s with query filter', async (linkName, expectedUrl) => {
    mock.onGet('/dashboard/stats').reply(200, { success: true, data: sampleStats });
    mount();
    const card = await screen.findByRole('link', { name: linkName });
    await userEvent.click(card);
    await waitFor(() => expect(screen.getByLabelText('Test location')).toHaveTextContent(expectedUrl));
  });

  it('auto-refreshes stats on realtime events and shows offline/reconnect banner', async () => {
    let stats = { ...sampleStats };
    mock.onGet('/dashboard/stats').reply(() => [200, { success: true, data: stats }]);
    mount();
    expect(await screen.findByRole('link', { name: /Đơn chờ xác nhận: 3/ })).toBeVisible();

    const consumer = eventConsumer(client);
    stats = { ...stats, pending_orders: 9 };
    act(() => {
      consumer.receive('order:created', {
        schema_version: 1,
        event_type: 'order:created',
        event_id: '550e8400-e29b-41d4-a716-446655440010',
        occurred_at: '2026-12-06T01:00:00Z',
        data: {
          order_id: '550e8400-e29b-41d4-a716-446655440011',
          conversation_id: '550e8400-e29b-41d4-a716-446655440012',
          version: 1,
        },
      });
    });
    expect(await screen.findByRole('link', { name: /Đơn chờ xác nhận: 9/ })).toBeVisible();

    stats = { ...stats, low_stock_variants: 6 };
    act(() => {
      consumer.receive('dashboard:stats:updated', {
        schema_version: 1,
        event_type: 'dashboard:stats:updated',
        event_id: '550e8400-e29b-41d4-a716-446655440013',
        occurred_at: '2026-12-06T01:01:00Z',
        data: { changed_at: '2026-12-06T01:01:00Z' },
      });
    });
    expect(await screen.findByRole('link', { name: /Sản phẩm sắp \/ hết hàng: 6/ })).toBeVisible();

    stats = { ...stats, new_conversations_today: 8 };
    act(() => {
      consumer.receive('message:new', {
        schema_version: 1,
        event_type: 'message:new',
        event_id: '550e8400-e29b-41d4-a716-446655440014',
        occurred_at: '2026-12-06T01:02:00Z',
        data: {
          conversation_id: '550e8400-e29b-41d4-a716-446655440012',
          message_id: '550e8400-e29b-41d4-a716-446655440015',
        },
      });
    });
    expect(await screen.findByRole('link', { name: /Hội thoại mới hôm nay: 8/ })).toBeVisible();

    act(() => useRealtime.setState({ status: 'offline' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Mất kết nối cập nhật trực tiếp');
    act(() => useRealtime.setState({ status: 'connected' }));
    await waitFor(() => expect(screen.queryByText(/Mất kết nối cập nhật trực tiếp/)).not.toBeInTheDocument());
  });
});

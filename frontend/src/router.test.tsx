import { StrictMode } from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ThemeProvider } from '@mui/material';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, useLocation, useRoutes } from 'react-router-dom';
import MockAdapter from 'axios-mock-adapter';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { routes } from './router';
import { theme } from './theme';
import { useSession } from './stores/session';
import { api, authTransport } from './services/api';
import { tokenData } from './test/fixtures';

let auth: MockAdapter;
let business: MockAdapter;
let client: QueryClient;
beforeEach(() => {
  useSession.getState().clear();
  auth = new MockAdapter(authTransport);
  business = new MockAdapter(api);
  business.onGet('/conversations').reply(200, { success: true, data: [], meta: { page: 1, limit: 1, total: 0 } });
  business.onGet('/dashboard/stats').reply(200, {
    success: true,
    data: {
      date: '2026-12-06',
      timezone: 'Asia/Ho_Chi_Minh',
      new_conversations_today: 2,
      needs_seller: 1,
      unprocessed_conversations: 3,
      pending_orders: 4,
      low_stock_variants: 1,
    },
  });
  client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
});
afterEach(() => { auth.restore(); business.restore(); client.clear(); });

function open(path: string) {
  render(<StrictMode><QueryClientProvider client={client}><ThemeProvider theme={theme}>
    <MemoryRouter initialEntries={[path]} future={{ v7_relativeSplatPath: true, v7_startTransition: true }}>
      <RouteView />
    </MemoryRouter>
  </ThemeProvider></QueryClientProvider></StrictMode>);
}

function RouteView() {
  const content = useRoutes(routes);
  const location = useLocation();
  return <><output aria-label="Test pathname">{location.pathname}</output>{content}</>;
}

describe('Auth shell (simulated HTTP)', () => {
  it.each(['/dashboard', '/inbox', '/customers/123', '/orders/123', '/settings'])('protects direct navigation to %s', async (path) => {
    open(path);
    expect(await screen.findByRole('heading', { name: 'Chào mừng trở lại' })).toBeVisible();
    expect(screen.getByLabelText('Test pathname')).toHaveTextContent('/login');
    expect(screen.queryByRole('navigation')).not.toBeInTheDocument();
  });

  it('renders loading then redirects to login when no refresh cookie exists', async () => {
    useSession.setState({ status: 'initializing' });
    auth.onPost('/auth/refresh').reply(401);
    open('/inbox');
    expect(screen.getByRole('progressbar', { name: 'Đang kiểm tra phiên đăng nhập' })).toBeVisible();
    expect(await screen.findByRole('heading', { name: 'Chào mừng trở lại' })).toBeVisible();
    expect(auth.history.post).toHaveLength(1);
  });

  it('offers recovery after bootstrap failure and never exposes protected content', async () => {
    useSession.setState({ status: 'initializing' });
    auth.onPost('/auth/refresh').replyOnce(503);
    auth.onPost('/auth/refresh').reply(401);
    open('/dashboard');
    expect(await screen.findByRole('alert')).toHaveTextContent('Chưa thể kiểm tra phiên');
    expect(screen.queryByRole('navigation')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Thử lại' }));
    expect(await screen.findByRole('heading', { name: 'Chào mừng trở lại' })).toBeVisible();
  });

  it('validates inline, retains email on rejection, and prevents duplicate submits', async () => {
    open('/login');
    const user = userEvent.setup();
    await user.click(screen.getByRole('button', { name: 'Đăng nhập' }));
    expect(screen.getByText('Nhập địa chỉ email hợp lệ.')).toBeVisible();
    expect(screen.getByText('Nhập mật khẩu của bạn.')).toBeVisible();
    expect(auth.history.post).toHaveLength(0);
    await user.type(screen.getByRole('textbox', { name: /Email/ }), tokenData.user.email);
    await user.type(screen.getByLabelText(/Mật khẩu/), 'wrong-test-password');
    let reject!: (value: [number]) => void;
    auth.onPost('/auth/login').reply(() => new Promise((resolve) => { reject = resolve; }));
    await user.dblClick(screen.getByRole('button', { name: 'Đăng nhập' }));
    expect(screen.getByRole('button', { name: 'Đang đăng nhập…' })).toBeDisabled();
    expect(auth.history.post).toHaveLength(1);
    reject([401]);
    expect(await screen.findByRole('alert')).toHaveTextContent('Email hoặc mật khẩu không đúng.');
    expect(screen.getByRole('textbox', { name: /Email/ })).toHaveValue(tokenData.user.email);
  });

  it('opens the seller shell after login and leaves it after successful logout', async () => {
    auth.onPost('/auth/login').reply(200, { success: true, data: tokenData });
    auth.onPost('/auth/logout').reply(204);
    open('/login');
    const user = userEvent.setup();
    await user.type(screen.getByRole('textbox', { name: /Email/ }), tokenData.user.email);
    await user.type(screen.getByLabelText(/Mật khẩu/), 'test-only{Enter}');
    expect(await screen.findByRole('heading', { name: 'Tổng quan' })).toBeVisible();
    expect(screen.getByLabelText('Test pathname')).toHaveTextContent('/dashboard');
    expect(screen.getByText(/Chủ shop thử nghiệm/)).toBeVisible();
    expect(await screen.findByText('Hội thoại mới hôm nay')).toBeVisible();
    expect(screen.getByText('Đơn chờ xác nhận')).toBeVisible();
    await user.click(await screen.findByRole('button', { name: 'Đăng xuất' }));
    expect(screen.getByRole('dialog')).toHaveTextContent('Bạn có chắc muốn đăng xuất?');
    expect(auth.history.post.filter((r) => r.url === '/auth/logout')).toHaveLength(0);
    await user.click(screen.getByRole('button', { name: 'Ở lại' }));
    expect(useSession.getState().status).toBe('authenticated');
    await user.click(await screen.findByRole('button', { name: 'Đăng xuất' }));
    await user.click(screen.getByRole('button', { name: 'Xác nhận đăng xuất' }));
    await waitFor(() => expect(screen.getByLabelText('Test pathname')).toHaveTextContent('/login'));
    expect(useSession.getState().accessToken).toBeNull();
  });
});

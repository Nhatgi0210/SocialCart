import { api } from './api';
import type { Result } from './inbox';

export interface DashboardStats {
  date: string;
  timezone: 'Asia/Ho_Chi_Minh';
  new_conversations_today: number;
  needs_seller: number;
  unprocessed_conversations: number;
  pending_orders: number;
  low_stock_variants: number;
}

export async function getDashboardStats(signal?: AbortSignal) {
  return (await api.get<Result<DashboardStats>>('/dashboard/stats', { signal })).data.data;
}

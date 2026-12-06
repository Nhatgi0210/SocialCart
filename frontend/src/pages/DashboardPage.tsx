import { Box, CardActionArea, Chip, Paper, Stack, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { InboxQueryState } from '../components/InboxQueryState';
import { getDashboardStats, type DashboardStats } from '../services/dashboard';

interface MetricCard {
  key: keyof Pick<
    DashboardStats,
    'new_conversations_today' | 'needs_seller' | 'unprocessed_conversations' | 'pending_orders' | 'low_stock_variants'
  >;
  label: string;
  helper: string;
  to: string;
  alertColor?: 'warning' | 'error';
  alertText?: string;
}

const cards: MetricCard[] = [
  {
    key: 'new_conversations_today',
    label: 'Hội thoại mới hôm nay',
    helper: 'Xem các hội thoại mới',
    to: '/inbox?status=NEW',
  },
  {
    key: 'needs_seller',
    label: 'Cần xử lý',
    helper: 'Hội thoại đang chờ người bán tiếp quản',
    to: '/inbox?ai_status=NEEDS_SELLER',
    alertColor: 'warning',
    alertText: 'Cần tiếp quản',
  },
  {
    key: 'unprocessed_conversations',
    label: 'Hội thoại chưa xử lý',
    helper: 'Gồm hội thoại mới và đang xử lý',
    to: '/inbox?status=IN_PROGRESS',
  },
  {
    key: 'pending_orders',
    label: 'Đơn chờ xác nhận',
    helper: 'Xem danh sách đơn chờ xác nhận',
    to: '/orders?status=PENDING',
  },
  {
    key: 'low_stock_variants',
    label: 'Sản phẩm sắp / hết hàng',
    helper: 'Biến thể có tồn kho từ ngưỡng cảnh báo trở xuống',
    to: '/products?low_stock=true',
    alertColor: 'error',
    alertText: 'Cần nhập kho',
  },
];

export function DashboardPage() {
  const query = useQuery({
    queryKey: ['dashboard', 'stats'],
    queryFn: ({ signal }) => getDashboardStats(signal),
  });
  const stats = query.data;

  return <Stack spacing={3}>
    <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} alignItems={{ sm: 'baseline' }} justifyContent="space-between">
      <Typography component="h1" variant="h1">Tổng quan</Typography>
      {stats && <Typography variant="body2" color="text.secondary">
        Ngày thống kê: {stats.date} ({stats.timezone})
      </Typography>}
    </Stack>
    <InboxQueryState pending={query.isPending} error={query.isError} retry={() => void query.refetch()} />
    {stats && !query.isError && <Box
      sx={{
        display: 'grid',
        gap: 2,
        gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))', lg: 'repeat(3, minmax(0, 1fr))' },
      }}
    >
      {cards.map((card) => {
        const value = stats[card.key];
        const hasAlert = Boolean(card.alertColor && value > 0);
        return <Paper
          key={card.key}
          variant="outlined"
          sx={{
            borderColor: hasAlert ? `${card.alertColor}.main` : 'divider',
            overflow: 'hidden',
          }}
        >
          <CardActionArea
            component={Link}
            to={card.to}
            aria-label={`${card.label}: ${value}. ${card.helper}`}
            sx={{ p: 3, height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'flex-start', justifyContent: 'space-between', gap: 2 }}
          >
            <Stack direction="row" spacing={1} alignItems="center" justifyContent="space-between" width="100%">
              <Typography component="h2" variant="body1" fontWeight={600} color="text.primary">
                {card.label}
              </Typography>
              {hasAlert && card.alertText && <Chip size="small" color={card.alertColor} label={card.alertText} />}
            </Stack>
            <Typography variant="h3" component="p" fontWeight={700} color={hasAlert ? `${card.alertColor}.main` : 'primary.dark'}>
              {value}
            </Typography>
            <Typography variant="body2" color="text.secondary">{card.helper}</Typography>
          </CardActionArea>
        </Paper>;
      })}
    </Box>}
  </Stack>;
}

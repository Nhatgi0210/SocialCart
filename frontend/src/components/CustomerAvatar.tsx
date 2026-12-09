import { Avatar, type SxProps, type Theme } from '@mui/material';
import type { Customer } from '../services/inbox';

export function CustomerAvatar({ customer, size = 32, sx }: { customer: Customer; size?: number; sx?: SxProps<Theme> }) {
  const initial = customer.name.replace(/^\[Demo\]\s*/, '').slice(0, 1).toUpperCase() || '?';
  return <Avatar
    aria-hidden="true"
    src={customer.avatar_url || undefined}
    imgProps={{ referrerPolicy: 'no-referrer' }}
    sx={[{ width: size, height: size, fontSize: Math.round(size * 0.44) }, ...(Array.isArray(sx) ? sx : sx ? [sx] : [])]}
  >
    {initial}
  </Avatar>;
}

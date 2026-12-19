import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'
import { useToken } from '@/shared/session'

/** The logged-in user. */
export function useMe() {
  const token = useToken()
  return useQuery({
    queryKey: ['me', token],
    queryFn: () => unwrap(api.GET('/api/me')),
    enabled: token !== null,
    staleTime: Infinity,
  })
}

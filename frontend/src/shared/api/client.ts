import createClient from 'openapi-fetch'
import { getToken, setToken } from '@/shared/session'
import type { components, paths } from './schema'

export type Role = components['schemas']['RoleEnum']
type ErrorBody = components['schemas']['Error']

/** A refusal from the server. `message` is safe to show to the user. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly field?: string
  readonly options: ErrorBody['options']

  constructor(status: number, body: ErrorBody) {
    super(body.message)
    this.status = status
    this.code = body.code
    this.field = body.field
    this.options = body.options
  }
}

const UNREACHABLE: ErrorBody = {
  code: 'UNREACHABLE',
  message: "We can't reach FirstGear. Check your connection and try again.",
  options: [],
}

export const api = createClient<paths>()

api.use({
  onRequest({ request }) {
    const token = getToken()
    if (token) request.headers.set('Authorization', `Bearer ${token}`)
    return request
  },
  onResponse({ request, response }) {
    // Only if it was this login that expired, not one that has been replaced since.
    const sent = request.headers.get('Authorization')
    if (response.status === 401 && sent && sent === `Bearer ${getToken()}`) setToken(null)
  },
})

/** The data of a call made with `api`, or an ApiError thrown. Use it in every query and mutation. */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: ErrorBody; response: Response }>,
): Promise<T> {
  let result
  try {
    result = await call
  } catch {
    throw new ApiError(0, UNREACHABLE)
  }
  const { data, error, response } = result
  if (!response.ok) {
    // Something in between, such as a proxy, may answer without our error shape.
    throw new ApiError(response.status, error?.code ? error : UNREACHABLE)
  }
  return data as T
}

import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { RouterProvider } from 'react-router/dom'
import '@/app/index.css'
import { router } from '@/app/routes'
import { ApiError } from '@/shared/api/client'
import { onTokenChange } from '@/shared/session'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // A refusal won't change by asking again. A lost connection might.
      retry: (failures, error) =>
        failures < 2 && !(error instanceof ApiError && error.status >= 400 && error.status < 500),
    },
  },
})

// Never show one person's data to the next person to log in.
onTokenChange(() => queryClient.clear())

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
)

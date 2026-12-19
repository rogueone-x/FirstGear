import { CarFront, IdCard, Wallet } from 'lucide-react'
import type { components } from '@/shared/api/schema'

export function Tracks({ tracks }: { tracks: components['schemas']['Tracks'] }) {
  return <span className="grid gap-2 text-sm">
    <span className="flex items-center gap-2"><CarFront aria-hidden className="size-4 shrink-0 text-muted-foreground" /><b className="font-medium">Training:</b> <span className="text-muted-foreground">{tracks.training}</span></span>
    <span className="flex items-center gap-2"><IdCard aria-hidden className="size-4 shrink-0 text-muted-foreground" /><b className="font-medium">Licence:</b> <span className="text-muted-foreground">{tracks.licence}</span></span>
    <span className="flex items-center gap-2"><Wallet aria-hidden className="size-4 shrink-0 text-muted-foreground" /><b className="font-medium">Payment:</b> <span className="text-muted-foreground">{tracks.payment}</span></span>
  </span>
}

import type { components } from '@/shared/api/schema'

export function Tracks({ tracks }: { tracks: components['schemas']['Tracks'] }) {
  return <span className="grid gap-1 text-sm">
    <span><b>Training:</b> {tracks.training}</span>
    <span><b>Licence:</b> {tracks.licence}</span>
    <span><b>Payment:</b> {tracks.payment}</span>
  </span>
}

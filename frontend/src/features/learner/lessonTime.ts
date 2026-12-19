const dateFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', weekday: 'short', day: 'numeric', month: 'short', year: 'numeric',
})
const timeFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', hour: 'numeric', minute: '2-digit', hour12: true,
})

export function lessonTime(startsAt: string, endsAt: string) {
  const start = new Date(startsAt)
  return `${dateFormat.format(start)} · ${timeFormat.format(start)}–${timeFormat.format(new Date(endsAt))}`
}

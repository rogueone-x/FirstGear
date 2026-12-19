/** Every date and time on screen is the school's own: India Standard Time, whatever the device says. */
const timeZone = 'Asia/Kolkata'
const formatter = (options: Intl.DateTimeFormatOptions) => {
  const format = new Intl.DateTimeFormat('en-IN', { timeZone, ...options })
  return (value: string | Date) => format.format(new Date(value))
}

export const clockTime = formatter({ hour: 'numeric', minute: '2-digit', hour12: true })
export const shortDay = formatter({ weekday: 'short', day: 'numeric', month: 'short' })
export const longDay = formatter({ weekday: 'long', day: 'numeric', month: 'long' })
const fullDate = formatter({ day: 'numeric', month: 'long', year: 'numeric' })
const monthYear = formatter({ month: 'long', year: 'numeric' })
const isoFormat = new Intl.DateTimeFormat('en-CA', { timeZone })

/** The school's date of an instant, as YYYY-MM-DD. */
export const isoDay = (value: string | Date) => isoFormat.format(new Date(value))
/** An instant within a YYYY-MM-DD date, for the formatters above. */
export const noon = (date: string) => `${date}T12:00:00+05:30`
export const dateText = (date: string) => fullDate(noon(date))
export const monthText = (month: string) => monthYear(noon(`${month}-01`))
export const timeRange = (start: string, end: string) => `${clockTime(start)}–${clockTime(end)}`
export const dayAndTime = (value: string) => `${shortDay(value)}, ${clockTime(value)}`

export function addDays(date: string, days: number) {
  const moved = new Date(`${date}T00:00:00Z`)
  moved.setUTCDate(moved.getUTCDate() + days)
  return moved.toISOString().slice(0, 10)
}

export const isDate = (value: string | null): value is string =>
  value !== null && /^\d{4}-\d{2}-\d{2}$/.test(value) && !Number.isNaN(Date.parse(value))
  && new Date(value).toISOString().startsWith(value)
export const isMonth = (value: string | null): value is string =>
  value !== null && /^\d{4}-(0[1-9]|1[0-2])$/.test(value)

const currency = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })
export const money = (paise: number) => currency.format(paise / 100)

/** Whole paise from an amount typed in rupees, or null. It never rounds. */
export function paise(value: string) {
  const match = /^(\d+)(?:\.(\d{1,2}))?$/.exec(value.trim())
  if (!match) return null
  const amount = Number(match[1]) * 100 + Number((match[2] ?? '').padEnd(2, '0'))
  return amount > 0 && amount <= 2_147_483_647 ? amount : null
}

export const count = (number: number, one: string, many = `${one}s`) => `${number} ${number === 1 ? one : many}`
export const hoursText = (minutes: number) => [
  minutes >= 60 && `${Math.floor(minutes / 60)} h`, (minutes % 60 > 0 || minutes < 60) && `${minutes % 60} min`,
].filter(Boolean).join(' ')
export const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

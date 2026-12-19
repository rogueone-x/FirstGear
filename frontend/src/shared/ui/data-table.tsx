import type { ReactNode } from 'react'

export type Column = { name: string; numeric?: boolean; plain?: boolean }

/** A table that turns into labelled rows on a narrow screen. Its roles survive that change of layout. */
export function DataTable({ label, columns, rows }: {
  label: string
  columns: Column[]
  rows: { key: string; cells: ReactNode[] }[]
}) {
  return (
    <table role="table" aria-label={label} className="w-full border-y text-left max-md:block">
      <thead role="rowgroup" className="max-md:sr-only"><tr role="row">
        {columns.map(({ name, numeric }) => <th key={name} role="columnheader" scope="col"
          className={`px-2 py-2 text-[.8125rem] font-medium text-muted-foreground ${numeric ? 'text-right' : ''}`}>{name}</th>)}
      </tr></thead>
      <tbody role="rowgroup" className="max-md:block">{rows.map(({ key, cells }) => (
        <tr key={key} role="row" className="border-t hover:bg-muted/50 max-md:grid max-md:gap-0.5 max-md:py-2 print:break-inside-avoid">
          {cells.map((cell, index) => {
            const { name, numeric, plain } = columns[index]
            return <td key={name} role="cell" className={`px-2 py-1 align-middle wrap-anywhere tabular-nums max-md:flex max-md:gap-2 ${numeric ? 'md:text-right' : ''}`}>
              {!plain && <span aria-hidden className="w-28 shrink-0 text-[.8125rem] leading-[1.375rem] text-muted-foreground md:hidden">{name}</span>}
              <span className="min-w-0">{cell}</span>
            </td>
          })}
        </tr>
      ))}</tbody>
    </table>
  )
}

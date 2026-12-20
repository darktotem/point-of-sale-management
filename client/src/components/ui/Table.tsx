import type { ReactNode } from 'react'
import { useRubberBand } from '@/hooks/useRubberBand'

export interface Column<T> {
  key: string
  header: string
  cell: (row: T) => ReactNode
  align?: 'left' | 'right'
}

interface TableProps<T> {
  columns: Column<T>[]
  rows: T[]
  rowKey: (row: T) => string | number
  empty?: ReactNode
}

export function Table<T>({ columns, rows, rowKey, empty = 'Nothing to show.' }: TableProps<T>) {
  const { scroller, track } = useRubberBand<HTMLDivElement, HTMLTableElement>()

  if (rows.length === 0) return <p className="table-empty">{empty}</p>

  return (
    <div className="table-wrap" ref={scroller}>
      <table className="table rubber" ref={track}>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key} className={column.align === 'right' ? 'align-right' : undefined}>
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={rowKey(row)}>
              {columns.map((column) => (
                <td key={column.key} className={column.align === 'right' ? 'align-right' : undefined}>
                  {column.cell(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

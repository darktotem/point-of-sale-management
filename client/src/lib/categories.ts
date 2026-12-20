import type { Category } from '@/api/types'

/** Flat, sorted options with the path as the label: "Bakery › Bread". */
export function categoryOptions(categories: Category[]): { id: number; label: string }[] {
  const byId = new Map(categories.map((c) => [c.id, c]))
  function label(category: Category): string {
    const parent = category.parent_id === null ? undefined : byId.get(category.parent_id)
    return parent ? `${label(parent)} › ${category.name}` : category.name
  }
  return categories.map((c) => ({ id: c.id, label: label(c) })).sort((a, b) => a.label.localeCompare(b.label))
}

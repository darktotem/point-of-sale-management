import { useState, type FormEvent } from 'react'
import { CategoryPicker } from '@/components/common/CategoryPicker'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { errorMessage } from '@/lib/errors'
import { useCreateCategory } from '../hooks/useCategories'
import { useToast } from '@/components/ui/toast-context'

export function CategoryForm({ onDone }: { onDone: () => void }) {
  const [name, setName] = useState('')
  const [parentId, setParentId] = useState<number | null>(null)
  const mutation = useCreateCategory()
  const toast = useToast()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate({ name: name.trim(), parent_id: parentId }, {
      onSuccess: () => {
        toast.success('Category added')
        onDone()
      },
    })
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <Input label="Category name" value={name} onChange={(e) => setName(e.target.value)} required maxLength={100} autoFocus />
      <CategoryPicker label="Inside (optional)" noneLabel="Top level" value={parentId} onChange={setParentId} />
      {mutation.error && <Alert>{errorMessage(mutation.error)}</Alert>}
      <div className="actions">
        <Button variant="secondary" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" loading={mutation.isPending} disabled={!name.trim()}>
          Add category
        </Button>
      </div>
    </form>
  )
}

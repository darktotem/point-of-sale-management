import { useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { stockApi } from '@/api/stock.api'
import type { Batch } from '@/api/types'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Modal } from '@/components/ui/Modal'
import { Select } from '@/components/ui/Select'
import { errorMessage } from '@/lib/errors'
import { useToast } from '@/components/ui/toast-context'

interface WriteOffDialogProps {
  batch: Batch | null
  onClose: () => void
}

export function WriteOffDialog({ batch, onClose }: WriteOffDialogProps) {
  return (
    <Modal open={batch !== null} onClose={onClose} title="Write off stock">
      {batch && <WriteOffForm key={batch.id} batch={batch} onClose={onClose} />}
    </Modal>
  )
}

function WriteOffForm({ batch, onClose }: { batch: Batch; onClose: () => void }) {
  const queryClient = useQueryClient()
  const toast = useToast()
  const [quantity, setQuantity] = useState(String(batch.quantity))
  const [kind, setKind] = useState<'expired' | 'damaged'>(batch.tier === 'red' ? 'expired' : 'damaged')
  const [reason, setReason] = useState('')

  const mutation = useMutation({
    mutationFn: stockApi.writeOff,
    onSuccess: async () => {
      await Promise.all([queryClient.invalidateQueries({ queryKey: ['stock'] }), queryClient.invalidateQueries({ queryKey: ['reports'] })])
      toast.success('Stock written off')
      onClose()
    },
  })

  const units = Number(quantity)
  const valid = Number.isInteger(units) && units >= 1 && units <= batch.quantity

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate({ batch_id: batch.id, quantity: units, kind, reason: reason.trim() || undefined })
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <p>
        <strong>{batch.product_name}</strong>
        <br />
        <span className="muted">
          {batch.quantity} in this batch{batch.expiry_date ? `, expires ${batch.expiry_date}` : ''}
        </span>
      </p>
      <div className="form-row">
        <Input
          label="Quantity to remove"
          type="number"
          min={1}
          max={batch.quantity}
          value={quantity}
          onChange={(event) => setQuantity(event.target.value)}
          error={valid ? undefined : `Enter a number from 1 to ${batch.quantity}`}
        />
        <Select label="Why" value={kind} onChange={(event) => setKind(event.target.value as 'expired' | 'damaged')}>
          <option value="expired">Expired</option>
          <option value="damaged">Damaged</option>
        </Select>
      </div>
      <Input label="Note (optional)" value={reason} maxLength={255} onChange={(event) => setReason(event.target.value)} />
      {mutation.error && <Alert>{errorMessage(mutation.error)}</Alert>}
      <div className="actions">
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
        <Button type="submit" variant="danger" loading={mutation.isPending} disabled={!valid}>
          Write off
        </Button>
      </div>
    </form>
  )
}

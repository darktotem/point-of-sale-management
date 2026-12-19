import { useState } from 'react'
import type { Branch } from '@/api/types'
import { PageHeader } from '@/components/common/PageHeader'
import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Modal } from '@/components/ui/Modal'
import { Spinner } from '@/components/ui/Spinner'
import { Table, type Column } from '@/components/ui/Table'
import { errorMessage } from '@/lib/errors'
import { BranchForm } from './components/BranchForm'
import { useBranches } from './hooks/useAdmin'

export function AdminBranchesPage() {
  const [editing, setEditing] = useState<Branch | 'new' | null>(null)
  const { data, isPending, error } = useBranches()

  const columns: Column<Branch>[] = [
    { key: 'name', header: 'Name', cell: (b) => b.name },
    { key: 'location', header: 'Location', cell: (b) => b.location ?? '—' },
    { key: 'status', header: 'Status', cell: (b) => <Badge tone={b.is_active ? 'green' : 'neutral'}>{b.is_active ? 'Active' : 'Inactive'}</Badge> },
    {
      key: 'edit',
      header: '',
      align: 'right',
      cell: (b) => (
        <Button variant="secondary" className="btn-small" onClick={() => setEditing(b)}>
          Edit
        </Button>
      ),
    },
  ]

  return (
    <div className="stack">
      <PageHeader title="Branches">
        <Button onClick={() => setEditing('new')}>Add branch</Button>
      </PageHeader>
      {error && <Alert>{errorMessage(error)}</Alert>}
      {isPending ? (
        <Spinner />
      ) : (
        data && (
          <Card flush>
            <Table columns={columns} rows={data} rowKey={(b) => b.id} />
          </Card>
        )
      )}
      <Modal open={editing !== null} onClose={() => setEditing(null)} title={editing === 'new' ? 'Add branch' : 'Edit branch'}>
        {editing !== null && <BranchForm branch={editing === 'new' ? null : editing} onDone={() => setEditing(null)} />}
      </Modal>
    </div>
  )
}

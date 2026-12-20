import { useState } from 'react'
import { Plus } from 'lucide-react'
import type { User } from '@/api/types'
import { PageHeader } from '@/components/common/PageHeader'
import { Pagination } from '@/components/common/Pagination'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Modal } from '@/components/ui/Modal'
import { Spinner } from '@/components/ui/Spinner'
import { Table, type Column } from '@/components/ui/Table'
import { errorMessage } from '@/lib/errors'
import { ROLE_LABELS } from '@/lib/roles'
import { UserForm } from './components/UserForm'
import { useUsers } from './hooks/useAdmin'

export function StaffPage() {
  const [page, setPage] = useState(1)
  const [editing, setEditing] = useState<User | 'new' | null>(null)
  const { data, isPending, error } = useUsers(page)

  const columns: Column<User>[] = [
    { key: 'name', header: 'Name', cell: (u) => u.name },
    { key: 'email', header: 'Email', cell: (u) => u.email },
    { key: 'role', header: 'Role', cell: (u) => ROLE_LABELS[u.role] },
    { key: 'branch', header: 'Branch', cell: (u) => u.branch_name ?? 'All branches' },
    { key: 'status', header: 'Status', cell: (u) => (u.is_active ? 'Active' : <span className="muted-inline">Inactive</span>) },
    {
      key: 'edit',
      header: '',
      align: 'right',
      cell: (u) => (
        <Button variant="secondary" className="btn-small" onClick={() => setEditing(u)}>
          Edit
        </Button>
      ),
    },
  ]

  return (
    <div className="stack">
      <PageHeader title="Staff">
        <Button onClick={() => setEditing('new')}>
          <Plus className="icon" /> Add staff
        </Button>
      </PageHeader>
      {error && <Alert>{errorMessage(error)}</Alert>}
      {isPending ? (
        <Spinner />
      ) : (
        data && (
          <Card flush>
            <Table columns={columns} rows={data.items} rowKey={(u) => u.id} />
            <Pagination page={data.page} pages={data.pages} onChange={setPage} />
          </Card>
        )
      )}
      <Modal open={editing !== null} onClose={() => setEditing(null)} title={editing === 'new' ? 'Add staff' : 'Edit staff'}>
        {editing !== null && <UserForm user={editing === 'new' ? null : editing} onDone={() => setEditing(null)} />}
      </Modal>
    </div>
  )
}

import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { QRCodeSVG } from 'qrcode.react'
import { authApi } from '@/api/auth.api'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { PageHeader } from '@/components/common/PageHeader'
import { errorMessage } from '@/lib/errors'
import { ROLE, ROLE_LABELS } from '@/lib/roles'
import { useAuth } from './useAuth'
import { useToast } from '@/components/ui/toast-context'

export function AccountPage() {
  const { user, refresh } = useAuth()
  const toast = useToast()
  const [setup, setSetup] = useState<{ secret: string; otpauth_uri: string } | null>(null)

  const mutation = useMutation({
    mutationFn: authApi.setupTotp,
    onSuccess: (data) => {
      setSetup(data)
      toast.info('Scan the code, then keep the secret somewhere safe. It is shown once.')
    },
  })

  if (!user) return null
  const isApprover = user.role === ROLE.SUPERVISOR || user.role === ROLE.GM

  return (
    <div className="stack">
      <PageHeader title="My account" />

      <Card>
        <div className="stack">
          <div className="kv">
            <span className="muted">Name</span>
            <span>{user.name}</span>
          </div>
          <div className="kv">
            <span className="muted">Email</span>
            <span>{user.email}</span>
          </div>
          <div className="kv">
            <span className="muted">Role</span>
            <span>{ROLE_LABELS[user.role]}</span>
          </div>
          <div className="kv">
            <span className="muted">Branch</span>
            <span>{user.branch_name ?? 'All branches'}</span>
          </div>
        </div>
      </Card>

      {isApprover && (
        <Card>
          <div className="stack">
            <h2>Authenticator</h2>
            <p className="muted">
              Lets you approve a void at the till by reading out a 6-digit code from your phone, without typing your password there.
            </p>

            {setup ? (
              <>
                <Alert tone="success">Scan this with an authenticator app (Google Authenticator, Microsoft Authenticator, Authy). It is shown only once.</Alert>
                <div style={{ background: '#fff', padding: 16, width: 'fit-content', borderRadius: 8 }}>
                  <QRCodeSVG value={setup.otpauth_uri} size={184} />
                </div>
                <p className="text-sm">
                  Can't scan? Enter this key by hand: <strong>{setup.secret}</strong>
                </p>
                <div className="actions">
                  <Button
                    onClick={async () => {
                      await refresh()
                      setSetup(null)
                    }}
                  >
                    I've added it
                  </Button>
                </div>
              </>
            ) : user.has_totp ? (
              <Alert tone="success">Your authenticator is set up. If you lose your phone, ask the general manager to reset it.</Alert>
            ) : (
              <>
                {mutation.error && <Alert>{errorMessage(mutation.error)}</Alert>}
                <div>
                  <Button loading={mutation.isPending} onClick={() => mutation.mutate()}>
                    Set up authenticator
                  </Button>
                </div>
              </>
            )}
          </div>
        </Card>
      )}
    </div>
  )
}

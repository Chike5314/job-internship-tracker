import { useEffect, useRef } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError } from '@/api/errors'
import { Spinner } from '@/ui/Spinner'
import { useAcceptTeamInvitation } from '@/features/company/useCompany'
import { useAuth } from '@/auth/AuthProvider'

export function TeamInvitationAcceptPage() {
  const { token = '' } = useParams<{ token: string }>()
  const { status } = useAuth()
  const navigate = useNavigate()
  const accept = useAcceptTeamInvitation(token)
  const started = useRef(false)

  useEffect(() => {
    if (status === 'loading') return
    if (status === 'anonymous') {
      navigate(`/sign-in?next=${encodeURIComponent(`/team-invitations/${token}/accept`)}`, { replace: true })
      return
    }
    if (!started.current) {
      started.current = true
      accept.mutate()
    }
  }, [status, token, accept, navigate])

  if (accept.isPending || status === 'loading') {
    return <Spinner label="Accepting invitation" />
  }
  if (accept.isError) {
    return (
      <main>
        <p className="t-heading-sm">This invitation could not be accepted</p>
        <p className="t-body-sm">
          {accept.error instanceof ApiError ? accept.error.message : 'The invitation is invalid or expired.'}
        </p>
        <Link to="/dashboard">Return to dashboard</Link>
      </main>
    )
  }
  if (accept.isSuccess) {
    return (
      <main>
        <p className="t-heading-sm">You joined the company team</p>
        <Link to="/company">Open company</Link>
      </main>
    )
  }
  return null
}

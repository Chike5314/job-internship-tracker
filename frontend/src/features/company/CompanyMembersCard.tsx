import { useState, type FormEvent } from 'react'
import { Button } from '@/ui/Button'
import { Field } from '@/ui/Field'
import { Input } from '@/ui/Input'
import { Select } from '@/ui/Select'
import {
  useCompanyRole,
  useChangeCompanyMember,
  useCompanyMembers,
  useInviteCompanyMember,
  useRemoveCompanyMember,
} from './useCompany'
import styles from './CompanyProfilePage.module.css'

export function CompanyMembersCard() {
  const role = useCompanyRole()
  const members = useCompanyMembers()
  const invite = useInviteCompanyMember()
  const changeRole = useChangeCompanyMember()
  const remove = useRemoveCompanyMember()
  const [email, setEmail] = useState('')
  const [stateRole, setStateRole] = useState<'OWNER' | 'RECRUITER' | 'VIEWER'>('RECRUITER')
  const canManage = role === 'OWNER'
  if (!canManage) return null

  async function onInvite(event: FormEvent) {
    event.preventDefault()
    await invite.mutateAsync({ email: email.trim(), role: stateRole })
    setEmail('')
  }

  return (
    <section className={['glass-dense', styles.status].join(' ')}>
      <p className="t-heading-sm">Team members</p>
      <form onSubmit={onInvite}>
        <Field label="Email">
          {(props) => <Input {...props} type="email" value={email} onChange={(event) => setEmail(event.target.value)} />}
        </Field>
        <Field label="Role">
          {(props) => (
            <Select
              {...props}
              value={stateRole}
              onChange={(event) => setStateRole(event.target.value as 'OWNER' | 'RECRUITER' | 'VIEWER')}
              options={[
                { value: 'OWNER', label: 'Owner' },
                { value: 'RECRUITER', label: 'Recruiter' },
                { value: 'VIEWER', label: 'Viewer' },
              ]}
            />
          )}
        </Field>
        <Button type="submit" variant="primary" loading={invite.isPending}>Send invitation</Button>
      </form>
      {members.data?.members.map((member) => (
        <div key={member.userId} style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <span>{member.invitedEmail}</span>
          <Select
            aria-label="Member role"
            value={member.role}
            onChange={(event) =>
              changeRole.mutate({
                userId: member.userId,
                role: event.target.value as 'OWNER' | 'RECRUITER' | 'VIEWER',
              })
            }
            options={[
              { value: 'OWNER', label: 'Owner' },
              { value: 'RECRUITER', label: 'Recruiter' },
              { value: 'VIEWER', label: 'Viewer' },
            ]}
          />
          <Button variant="secondary" loading={remove.isPending} onClick={() => remove.mutate(member.userId)}>
            Remove
          </Button>
        </div>
      ))}
    </section>
  )
}

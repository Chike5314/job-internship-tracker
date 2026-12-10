import { Link } from 'react-router-dom'
import { PageHeader } from '@/ui/PageHeader'
import { Skeleton } from '@/ui/Skeleton'
import { ErrorState } from '@/ui/ErrorState'
import { ProfileForm } from './ProfileForm'
import { TranscriptCard } from './TranscriptCard'
import { useProfile } from './useProfile'
import { ConsentToggle } from './ConsentToggle'

export function ProfilePage() {
  const { data, isLoading, isError } = useProfile()

  return (
    <div>
      <PageHeader title="Profile" />
      {isLoading && <Skeleton height={320} radius="var(--radius-xl)" />}
      {isError && <ErrorState body="Could not load your profile." />}
      {data && (
        <div style={{ display: 'grid', gap: 'var(--space-5)' }}>
          <ProfileForm profile={data.profile} />
          <section className="glass-soft" style={{ padding: 'var(--space-4)' }}>
            <h2 className="t-title-sm">Your choices</h2>
            {([
              ['discoverable', 'Discoverable by companies', 'Allow companies to find your profile.'],
              ['representedByPartner', 'Represented by a talent partner', 'Allow a talent partner to represent you.'],
              ['aiScoring', 'AI application scoring', 'Allow AI to score how your applications match postings.'],
            ] as const).map(([field, label, description]) => (
              <ConsentToggle key={field} field={field} defaultValue={data.profile.consents[field]} label={label} description={description} />
            ))}
          </section>
          <TranscriptCard profile={data.profile} />
          <div className="glass-soft" style={{ padding: 'var(--space-4)' }}>
            <p className="t-body-sm">
              {data.profile.cvCount} {data.profile.cvCount === 1 ? 'CV' : 'CVs'} uploaded
            </p>
            <Link to="/profile/cvs" className="t-body-sm" style={{ color: 'var(--color-text-link)', textDecoration: 'underline' }}>
              Manage CVs
            </Link>
          </div>
        </div>
      )}
    </div>
  )
}

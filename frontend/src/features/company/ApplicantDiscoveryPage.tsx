import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { discoverApplicants } from '@/api/profile'
import { PageHeader } from '@/ui/PageHeader'
import { Input } from '@/ui/Input'

export function ApplicantDiscoveryPage() {
  const [skill, setSkill] = useState('')
  const [city, setCity] = useState('')
  const { data, isLoading, isError } = useQuery({
    queryKey: ['applicant-discovery', skill, city],
    queryFn: () => discoverApplicants({ skill, city }),
  })

  return (
    <main>
      <PageHeader title="Discover applicants" />
      <p className="t-body-sm">Profiles appear here only when the applicant has chosen to be discoverable.</p>
      <div style={{ display: 'flex', gap: 'var(--space-3)', marginBlock: 'var(--space-4)' }}>
        <label>Skill <Input value={skill} onChange={(event) => setSkill(event.target.value)} /></label>
        <label>City <Input value={city} onChange={(event) => setCity(event.target.value)} /></label>
      </div>
      {isLoading && <p>Searching profiles…</p>}
      {isError && <p role="alert">Applicant discovery is unavailable for this account.</p>}
      {data?.applicants.map((person) => (
        <article key={person.applicantId} className="glass-soft" style={{ padding: 'var(--space-4)', marginBlock: 'var(--space-2)' }}>
          <h2 className="t-title-sm">{person.fullName || 'Applicant'}</h2>
          {person.fieldOfStudy && <p>{person.fieldOfStudy}</p>}
          <p>{person.skills.join(', ') || 'No skills listed'}</p>
          {person.city && <p>{person.city}</p>}
        </article>
      ))}
      {data?.count === 0 && <p>No applicants match those filters.</p>}
    </main>
  )
}

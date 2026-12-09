import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  completePartnerVerificationUpload,
  createPartnerVerificationUpload,
  getMyPartner,
  getPartnerVerificationDownloadUrl,
  listPartnerVerificationItems,
  registerPartner,
  type PartnerDocumentType,
  type PartnerType,
  type PartnerVerificationItem,
} from '@/api/partners'
import { putToPresignedUrl, resolveContentType } from '@/api/uploads'
import { useAuth } from '@/auth/AuthProvider'
import { Button } from '@/ui/Button'
import { Field } from '@/ui/Field'
import { FileDrop, type FileDropStatus } from '@/ui/FileDrop'
import { Input } from '@/ui/Input'
import { Select } from '@/ui/Select'
import { Skeleton } from '@/ui/Skeleton'
import { PageHeader } from '@/ui/PageHeader'
import styles from './PartnerVerificationPage.module.css'

const DOCUMENTS: Record<PartnerType, { value: PartnerDocumentType; label: string }[]> = {
  AGENCY: [
    { value: 'RCCM_CERTIFICATE', label: 'RCCM certificate' },
    { value: 'NIU_ATTESTATION', label: 'NIU attestation' },
    { value: 'NIU_TAXPAYER_CARD', label: 'NIU taxpayer card' },
    { value: 'ADDRESS_LOCATION_PLAN', label: 'Address location plan' },
    { value: 'ADDRESS_LEASE', label: 'Address lease' },
    { value: 'ADDRESS_ENEO_BILL', label: 'ENEO bill' },
    { value: 'ADDRESS_CAMWATER_BILL', label: 'Camwater bill' },
  ],
  INDEPENDENT_RECRUITER: [
    { value: 'PROFESSIONAL_REFERENCE', label: 'Professional reference' },
  ],
  PLACEMENT_OFFICE: [
    { value: 'INSTITUTIONAL_LETTER', label: 'Institutional letter' },
  ],
}

const ITEM_LABELS: Partial<Record<PartnerDocumentType, string>> = Object.fromEntries(
  Object.values(DOCUMENTS).flat().map(({ value, label }) => [value, label]),
)

const PARTNER_TYPES: { value: PartnerType; label: string }[] = [
  { value: 'INDEPENDENT_RECRUITER', label: 'Independent recruiter' },
  { value: 'AGENCY', label: 'Recruitment agency' },
  { value: 'PLACEMENT_OFFICE', label: 'University placement office' },
]

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : 'The request could not be completed. Try again.'
}

export function PartnerVerificationPage() {
  const { identity } = useAuth()
  const queryClient = useQueryClient()
  const partner = useQuery({
    queryKey: ['partner', 'mine'],
    queryFn: getMyPartner,
  })
  const [documentType, setDocumentType] = useState<PartnerDocumentType>('PROFESSIONAL_REFERENCE')
  const [uploadStatus, setUploadStatus] = useState<FileDropStatus>({ kind: 'idle' })
  const [error, setError] = useState('')

  const create = useMutation({
    mutationFn: registerPartner,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['partner', 'mine'] }),
  })
  const current = partner.data?.partner
  const options = current ? DOCUMENTS[current.partnerType] : []
  const selectedDocumentType = options.some((option) => option.value === documentType)
    ? documentType
    : options[0]?.value ?? documentType
  const items = useQuery({
    queryKey: ['partner', current?.partnerId ?? '', 'verification-items'],
    queryFn: () => listPartnerVerificationItems(current!.partnerId),
    enabled: Boolean(current),
  })

  async function uploadFile(file: File) {
    if (!current) return
    setError('')
    setUploadStatus({ kind: 'uploading', fileName: file.name, progress: 0 })
    try {
      const contentType = resolveContentType(file)
      const url = await createPartnerVerificationUpload(current.partnerId, {
        documentType: selectedDocumentType,
        fileName: file.name,
        contentType,
        fileSize: file.size,
      })
      await putToPresignedUrl(url.uploadUrl, file, contentType)
      await completePartnerVerificationUpload(current.partnerId, url.itemId)
      await queryClient.invalidateQueries({
        queryKey: ['partner', current.partnerId, 'verification-items'],
      })
      setUploadStatus({ kind: 'done', fileName: file.name })
    } catch (caught) {
      setError(messageOf(caught))
      setUploadStatus({ kind: 'failed', fileName: file.name, message: messageOf(caught) })
    }
  }

  async function openItem(item: PartnerVerificationItem) {
    if (!current) return
    try {
      const { downloadUrl } = await getPartnerVerificationDownloadUrl(current.partnerId, item.itemId)
      window.open(downloadUrl, '_blank', 'noopener,noreferrer')
    } catch (caught) {
      setError(messageOf(caught))
    }
  }

  if (partner.isPending) return <Skeleton height={320} radius="var(--radius-lg)" />
  if (partner.isError) return <p role="alert" className={styles.error}>{messageOf(partner.error)}</p>

  if (!current) {
    return (
      <div className={styles.page}>
        <PageHeader title="Talent partner registration">
          <p className={styles.subtitle}>Register your organisation or professional practice.</p>
        </PageHeader>
        <RegistrationForm
          email={identity?.email ?? ''}
          pending={create.isPending}
          error={create.isError ? messageOf(create.error) : ''}
          onSubmit={(details) => create.mutate(details)}
        />
      </div>
    )
  }

  const canUpload = current.verificationStatus === 'PENDING_VERIFICATION' ||
    current.verificationStatus === 'REJECTED'

  return (
    <div className={styles.page}>
      <PageHeader title="Partner verification">
        <p className={styles.subtitle}>{current.displayName} · {current.contactEmail}</p>
      </PageHeader>
      <section className={['glass-dense', styles.card].join(' ')}>
        <p className={styles.status}>Status: {current.verificationStatus.replaceAll('_', ' ')}</p>
        <p className={styles.pending}>
          Document pre-screening: pending. Findings appear here when the extraction service is available.
        </p>
        {current.partnerType === 'INDEPENDENT_RECRUITER' && (
          <p className={styles.help}>An administrator completes the identity checklist during review.</p>
        )}
        {canUpload && (
          <>
            <Field label="Evidence type">
              {(props) => (
                <Select
                  {...props}
                  value={selectedDocumentType}
                  options={options}
                  onChange={(event) => setDocumentType(event.target.value as PartnerDocumentType)}
                />
              )}
            </Field>
            <FileDrop
              accept=".pdf,.doc,.docx,.jpg,.jpeg,.png"
              help="PDF, DOC, DOCX, JPG or PNG, up to 10 MB."
              status={uploadStatus}
              onSelect={(file) => void uploadFile(file)}
            />
          </>
        )}
        {error && <p role="alert" className={styles.error}>{error}</p>}
        {items.isPending && <p className={styles.help}>Loading submitted verification items.</p>}
        {items.isError && <p role="alert" className={styles.error}>{messageOf(items.error)}</p>}
        {items.data && (
          <ul className={styles.items}>
            {items.data.items.map((item) => (
              <li key={item.itemId} className={styles.item}>
                <div>
                  <strong>
                    {item.itemType === 'IDENTITY_CHECK'
                      ? 'Identity check'
                      : item.documentType
                        ? ITEM_LABELS[item.documentType] ?? item.documentType
                        : 'Verification item'}
                  </strong>
                  <span>{item.fileName ?? 'Admin checklist item'}</span>
                  {item.reviewDecision && (
                    <span>
                      {item.reviewDecision === 'APPROVED' ? 'Approved' : 'Needs attention'}
                      {item.reviewNote ? `: ${item.reviewNote}` : ''}
                    </span>
                  )}
                  {item.preScreenStatus === 'NOT_RUN' && <span>Pre-screen pending</span>}
                </div>
                {item.fileName && item.itemStatus === 'SUBMITTED' && (
                  <Button variant="secondary" onClick={() => void openItem(item)}>Open</Button>
                )}
              </li>
            ))}
          </ul>
        )}
        <p className={styles.help}>
          Verification is required before you can act as a talent partner.
        </p>
      </section>
    </div>
  )
}

function RegistrationForm({
  email,
  pending,
  error,
  onSubmit,
}: {
  email: string
  pending: boolean
  error: string
  onSubmit: (details: {
    partnerType: PartnerType
    displayName: string
    rccmNumber?: string
    niu?: string
  }) => void
}) {
  const [partnerType, setPartnerType] = useState<PartnerType>('INDEPENDENT_RECRUITER')
  const [displayName, setDisplayName] = useState('')
  const [rccmNumber, setRccmNumber] = useState('')
  const [niu, setNiu] = useState('')
  const [problem, setProblem] = useState('')

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!displayName.trim() || (partnerType === 'AGENCY' && (!rccmNumber.trim() || !niu.trim()))) {
      setProblem('Complete the required partner details.')
      return
    }
    setProblem('')
    onSubmit({
      partnerType,
      displayName,
      rccmNumber: rccmNumber || undefined,
      niu: niu || undefined,
    })
  }

  return (
    <form className={['glass-dense', styles.card, styles.form].join(' ')} onSubmit={submit}>
      <Field label="Partner type">
        {(props) => (
          <Select
            {...props}
            value={partnerType}
            options={PARTNER_TYPES}
            onChange={(event) => setPartnerType(event.target.value as PartnerType)}
          />
        )}
      </Field>
      <Field label="Professional or organisation name">
        {(props) => (
          <Input {...props} value={displayName} onChange={(event) => setDisplayName(event.target.value)} />
        )}
      </Field>
      <Field label="Account email">
        {(props) => <Input {...props} value={email} readOnly />}
      </Field>
      {partnerType === 'AGENCY' && (
        <>
          <Field label="RCCM number">
            {(props) => <Input {...props} value={rccmNumber} onChange={(event) => setRccmNumber(event.target.value)} />}
          </Field>
          <Field label="NIU">
            {(props) => <Input {...props} value={niu} onChange={(event) => setNiu(event.target.value)} />}
          </Field>
        </>
      )}
      {(problem || error) && <p role="alert" className={styles.error}>{problem || error}</p>}
      <Button type="submit" variant="primary" loading={pending}>Register for verification</Button>
    </form>
  )
}

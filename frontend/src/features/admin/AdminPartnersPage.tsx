import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import { listAdminPartners, listPartnerVerificationItems, reviewPartner, getPartnerVerificationDownloadUrl, type PartnerItemDecision, type PartnerVerificationItem, type TalentPartner } from '@/api/partners'
import { VERIFICATION_STATUSES, type VerificationStatus } from '@/api/enums'
import { Button } from '@/ui/Button'
import { ErrorState } from '@/ui/ErrorState'
import { Skeleton } from '@/ui/Skeleton'
import { Textarea } from '@/ui/Textarea'
import { formatDateShort } from '@/lib/formatDate'
import styles from './AdminPartnersPage.module.css'

const LABELS: Record<VerificationStatus, string> = {
  PENDING_VERIFICATION: 'Pending',
  VERIFIED: 'Verified',
  REJECTED: 'Rejected',
  SUSPENDED: 'Suspended',
}

const ITEM_LABELS: Record<string, string> = {
  RCCM_CERTIFICATE: 'RCCM certificate',
  NIU_ATTESTATION: 'NIU attestation',
  NIU_TAXPAYER_CARD: 'NIU taxpayer card',
  ADDRESS_LOCATION_PLAN: 'Address location plan',
  ADDRESS_LEASE: 'Address lease',
  ADDRESS_ENEO_BILL: 'ENEO bill',
  ADDRESS_CAMWATER_BILL: 'Camwater bill',
  PROFESSIONAL_REFERENCE: 'Professional reference',
  INSTITUTIONAL_LETTER: 'Institutional letter',
}

function isStatus(value: string | null): value is VerificationStatus {
  return value !== null && VERIFICATION_STATUSES.includes(value as VerificationStatus)
}

export function AdminPartnersPage() {
  const [params, setParams] = useSearchParams()
  const requestedStatus = params.get('status')
  const status: VerificationStatus = isStatus(requestedStatus)
    ? requestedStatus
    : 'PENDING_VERIFICATION'
  const pending = useQuery({
    queryKey: ['admin', 'partners', 'PENDING_VERIFICATION'],
    queryFn: () => listAdminPartners('PENDING_VERIFICATION'),
  })
  const verified = useQuery({
    queryKey: ['admin', 'partners', 'VERIFIED'],
    queryFn: () => listAdminPartners('VERIFIED'),
  })
  const rejected = useQuery({
    queryKey: ['admin', 'partners', 'REJECTED'],
    queryFn: () => listAdminPartners('REJECTED'),
  })
  const suspended = useQuery({
    queryKey: ['admin', 'partners', 'SUSPENDED'],
    queryFn: () => listAdminPartners('SUSPENDED'),
  })
  const queries: Record<VerificationStatus, typeof pending> = {
    PENDING_VERIFICATION: pending,
    VERIFIED: verified,
    REJECTED: rejected,
    SUSPENDED: suspended,
  }
  const selected = params.get('partner')
  const allPartners = VERIFICATION_STATUSES.flatMap(
    (key) => queries[key].data?.partners ?? [],
  )
  const activePartner = allPartners.find((partner) => partner.partnerId === selected)
  const currentQuery = queries[status]
  const queueLoading = VERIFICATION_STATUSES.some((key) => queries[key].isPending)

  function chooseStatus(next: VerificationStatus) {
    setParams((current) => {
      const copy = new URLSearchParams(current)
      copy.set('status', next)
      return copy
    }, { replace: true })
  }

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>Talent partners</h1>
          <p className={styles.subtitle}>Review partner evidence and record an outcome for each item.</p>
        </div>
      </header>
      <section className={['glass-soft', styles.panel].join(' ')}>
        <div className={styles.tabs} role="tablist" aria-label="Partner verification status">
          {VERIFICATION_STATUSES.map((key) => (
            <button
              type="button"
              role="tab"
              aria-selected={status === key}
              key={key}
              className={[styles.tab, status === key ? styles.tabActive : ''].join(' ')}
              onClick={() => chooseStatus(key)}
            >
              {LABELS[key]}
            </button>
          ))}
        </div>
        {currentQuery.isPending ? (
          <div className={styles.loading}><Skeleton height={60} /><Skeleton height={60} /></div>
        ) : currentQuery.isError ? (
          <ErrorState />
        ) : currentQuery.data.partners.length === 0 ? (
          <p className={styles.empty}>No talent partners are in this list.</p>
        ) : (
          <ul className={styles.list}>
            {currentQuery.data.partners.map((partner) => (
              <li key={partner.partnerId}>
                <button
                  type="button"
                  className={styles.row}
                  onClick={() => setParams((current) => {
                    const copy = new URLSearchParams(current)
                    copy.set('partner', partner.partnerId)
                    return copy
                  })}
                >
                  <span className={styles.rowName}>{partner.displayName}</span>
                  <span>{partner.partnerType.replaceAll('_', ' ')}</span>
                  <span>{partner.contactEmail}</span>
                  <span>{LABELS[partner.verificationStatus]}</span>
                  <span>{formatDateShort(partner.createdAt)}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
      {selected && (
        <PartnerReviewDrawer
          key={selected}
          partner={activePartner}
          loading={queueLoading}
          onClose={() => setParams((current) => {
            const copy = new URLSearchParams(current)
            copy.delete('partner')
            return copy
          }, { replace: true })}
        />
      )}
    </div>
  )
}

function PartnerReviewDrawer({
  partner,
  loading,
  onClose,
}: {
  partner?: TalentPartner
  loading: boolean
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const [target, setTarget] = useState<VerificationStatus | null>(null)
  const [note, setNote] = useState('')
  const [itemDecisions, setItemDecisions] = useState<Record<string, { decision?: 'APPROVED' | 'REJECTED'; note: string }>>({})
  const [problem, setProblem] = useState('')
  const [fileUrl, setFileUrl] = useState<{ itemId: string; url: string } | null>(null)
  const [loadingFile, setLoadingFile] = useState<string | null>(null)
  const items = useQuery({
    queryKey: ['admin', 'partner-items', partner?.partnerId ?? ''],
    queryFn: () => listPartnerVerificationItems(partner!.partnerId),
    enabled: Boolean(partner),
  })

  async function showFile(item: PartnerVerificationItem) {
    if (!partner) return
    setLoadingFile(item.itemId)
    setProblem('')
    try {
      const response = await getPartnerVerificationDownloadUrl(partner.partnerId, item.itemId)
      setFileUrl({ itemId: item.itemId, url: response.downloadUrl })
    } catch (error) {
      setProblem(error instanceof Error ? error.message : 'The verification file could not be opened.')
    } finally {
      setLoadingFile(null)
    }
  }

  function submit() {
    if (!partner || !target) return
    if ((target === 'REJECTED' || target === 'SUSPENDED') && !note.trim()) {
      setProblem('Add a reason for this decision.')
      return
    }
    let decisions: PartnerItemDecision[] | undefined
    if (target === 'VERIFIED' || target === 'REJECTED') {
      if (items.isPending || items.isError) {
        setProblem('Verification items are not ready. Reload and try again.')
        return
      }
      decisions = []
      for (const item of items.data.items) {
        const draft = itemDecisions[item.itemId]
        if (!draft?.decision) {
          setProblem('Record a decision for every verification item.')
          return
        }
        decisions.push({
          itemId: item.itemId,
          decision: draft.decision,
          note: draft.note.trim() || undefined,
        })
      }
      if (target === 'VERIFIED' && decisions.some((item) => item.decision !== 'APPROVED')) {
        setProblem('Approve every verification item before approving the partner.')
        return
      }
    }
    void reviewPartner(partner.partnerId, {
      verificationStatus: target,
      note: note.trim() || undefined,
      itemDecisions: decisions,
    }).then(async () => {
      await queryClient.invalidateQueries({ queryKey: ['admin', 'partners'] })
      await queryClient.invalidateQueries({ queryKey: ['admin', 'partner-items', partner.partnerId] })
      setTarget(null)
      setNote('')
      setItemDecisions({})
      setProblem('')
    }).catch((error: unknown) => {
      setProblem(error instanceof Error ? error.message : 'That decision could not be saved.')
    })
  }

  const itemsData = items.data?.items ?? []
  const activeItem = itemsData.find((item) => item.itemId === fileUrl?.itemId)

  return (
    <div className={styles.scrim} role="presentation" onMouseDown={(event) => {
      if (event.target === event.currentTarget) onClose()
    }}>
      <aside className={styles.drawer} role="dialog" aria-modal="true" aria-label="Talent partner review">
        <div className={styles.drawerHead}>
          <div>
            <p className={styles.kicker}>VERIFICATION REVIEW</p>
            {loading ? (
              <Skeleton height={28} width={220} />
            ) : !partner ? (
              <p role="alert">This partner is not available in the selected verification lists.</p>
            ) : (
              <>
                <h2 className={styles.drawerTitle}>{partner.displayName}</h2>
                <p className={styles.subtitle}>{partner.partnerType.replaceAll('_', ' ')} · {partner.contactEmail}</p>
              </>
            )}
          </div>
          <button type="button" className={styles.close} onClick={onClose} aria-label="Close review">×</button>
        </div>
        {partner && (
          <>
            <div className={styles.screening}>
              <strong>Document pre-screening: {partner.preScreenStatus ?? 'NOT_RUN'}</strong>
              {partner.preScreenFindings?.length ? (
                partner.preScreenFindings.map((finding) => <span key={finding}>{finding}</span>)
              ) : (
                <span>No pre-screen findings have been recorded.</span>
              )}
            </div>
            <section className={styles.evidence} aria-label="Submitted verification items">
              <h3>SUBMITTED EVIDENCE AND CHECKLIST</h3>
              {items.isPending ? (
                <Skeleton height={100} />
              ) : items.isError ? (
                <p role="alert">Verification items could not be loaded.</p>
              ) : itemsData.length === 0 ? (
                <p>No verification items have been submitted.</p>
              ) : (
                <ul className={styles.items}>
                  {itemsData.map((item) => {
                    const draft = itemDecisions[item.itemId]
                    const decision = target ? draft?.decision : item.reviewDecision
                    const reviewNote = target ? draft?.note : item.reviewNote
                    return (
                      <li key={item.itemId} className={styles.item}>
                        <div className={styles.itemTop}>
                          <div>
                            <strong>
                              {item.itemType === 'IDENTITY_CHECK'
                                ? 'Identity check'
                                : ITEM_LABELS[item.documentType ?? ''] ?? item.documentType}
                            </strong>
                            <span>{item.fileName ?? 'Admin checklist item'}</span>
                            <span>Pre-screen: {item.preScreenStatus ?? 'NOT_RUN'}</span>
                            {item.preScreenFindings?.map((finding) => (
                              <span key={finding}>{finding}</span>
                            ))}
                          </div>
                          {item.fileName && (
                            <Button variant="secondary" loading={loadingFile === item.itemId} onClick={() => void showFile(item)}>
                              View
                            </Button>
                          )}
                        </div>
                        {target && (target === 'VERIFIED' || target === 'REJECTED') ? (
                          <div className={styles.review}>
                            <div className={styles.decisions}>
                              {(['APPROVED', 'REJECTED'] as const).map((choice) => (
                                <button
                                  key={choice}
                                  type="button"
                                  aria-pressed={decision === choice}
                                  className={decision === choice ? styles.selected : ''}
                                  onClick={() => setItemDecisions((current) => ({
                                    ...current,
                                    [item.itemId]: { note: current[item.itemId]?.note ?? '', decision: choice },
                                  }))}
                                >
                                  {choice === 'APPROVED' ? 'Approve item' : 'Reject item'}
                                </button>
                              ))}
                            </div>
                            <label className={styles.noteLabel}>
                              Item note (optional)
                              <Textarea
                                rows={2}
                                maxLength={500}
                                value={reviewNote ?? ''}
                                onChange={(event) => setItemDecisions((current) => ({
                                  ...current,
                                  [item.itemId]: {
                                    note: event.target.value,
                                    decision: current[item.itemId]?.decision,
                                  },
                                }))}
                              />
                            </label>
                          </div>
                        ) : item.reviewDecision ? (
                          <p className={styles.itemStatus}>
                            {item.reviewDecision} by {item.reviewedBy} on {item.reviewedAt ? formatDateShort(item.reviewedAt) : 'recorded'}
                            {item.reviewNote ? ` · ${item.reviewNote}` : ''}
                          </p>
                        ) : null}
                      </li>
                    )
                  })}
                </ul>
              )}
              {activeItem && fileUrl && (
                <div className={styles.preview}>
                  <strong>{activeItem.fileName}</strong>
                  <a href={fileUrl.url} target="_blank" rel="noreferrer">Open file</a>
                  {activeItem.contentType === 'application/pdf' && (
                    <iframe src={fileUrl.url} title={activeItem.fileName} />
                  )}
                  {activeItem.contentType?.startsWith('image/') && (
                    <img src={fileUrl.url} alt={activeItem.fileName} />
                  )}
                </div>
              )}
            </section>
            {target && (
              <div className={styles.decisionPanel}>
                <label className={styles.noteLabel}>
                  {target === 'REJECTED' || target === 'SUSPENDED' ? 'Reason' : 'Note (optional)'}
                  <Textarea rows={3} maxLength={500} value={note} onChange={(event) => setNote(event.target.value)} />
                </label>
                {problem && <p className={styles.error} role="alert">{problem}</p>}
                <div className={styles.actions}>
                  <Button variant="primary" onClick={submit}>Submit decision</Button>
                  <Button variant="secondary" onClick={() => setTarget(null)}>Cancel</Button>
                </div>
              </div>
            )}
            {!target && (
              <div className={styles.actions}>
                {(partner.verificationStatus === 'PENDING_VERIFICATION' || partner.verificationStatus === 'REJECTED') && (
                  <>
                    <Button variant="primary" onClick={() => setTarget('VERIFIED')}>Approve partner</Button>
                    {partner.verificationStatus === 'PENDING_VERIFICATION' && (
                      <Button variant="secondary" onClick={() => setTarget('REJECTED')}>Reject partner</Button>
                    )}
                  </>
                )}
              </div>
            )}
          </>
        )}
      </aside>
    </div>
  )
}

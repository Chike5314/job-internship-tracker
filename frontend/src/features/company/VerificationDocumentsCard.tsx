import { useState } from 'react'
import {
  getVerificationDocumentDownloadUrl,
  type VerificationDocumentType,
} from '@/api/company'
import { Button } from '@/ui/Button'
import { Field } from '@/ui/Field'
import { FileDrop, type FileDropStatus } from '@/ui/FileDrop'
import { Select } from '@/ui/Select'
import { formatDate } from '@/lib/formatDate'
import { useUploadVerificationDocument, useVerificationDocuments } from './useCompany'
import styles from './VerificationDocumentsCard.module.css'

const DOCUMENT_TYPES: { value: VerificationDocumentType; label: string }[] = [
  { value: 'RCCM_CERTIFICATE', label: 'RCCM certificate' },
  { value: 'NIU_ATTESTATION', label: 'NIU attestation' },
  { value: 'NIU_TAXPAYER_CARD', label: 'NIU taxpayer card' },
  { value: 'ADDRESS_LOCATION_PLAN', label: 'Address location plan' },
  { value: 'ADDRESS_LEASE', label: 'Address lease' },
  { value: 'ADDRESS_ENEO_BILL', label: 'ENEO bill' },
  { value: 'ADDRESS_CAMWATER_BILL', label: 'Camwater bill' },
]

const DOCUMENT_LABELS = Object.fromEntries(
  DOCUMENT_TYPES.map(({ value, label }) => [value, label]),
) as Record<VerificationDocumentType, string>

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : 'The request could not be completed. Try again.'
}

export function VerificationDocumentsCard({ companyId }: { companyId: string }) {
  const documents = useVerificationDocuments()
  const upload = useUploadVerificationDocument()
  const [documentType, setDocumentType] =
    useState<VerificationDocumentType>('RCCM_CERTIFICATE')
  const [uploadStatus, setUploadStatus] = useState<FileDropStatus>({ kind: 'idle' })
  const [downloadLinks, setDownloadLinks] = useState<Record<string, string>>({})
  const [downloadingId, setDownloadingId] = useState<string>()
  const [error, setError] = useState<string>()

  async function onSelect(file: File) {
    setError(undefined)
    setUploadStatus({ kind: 'uploading', fileName: file.name, progress: 0 })
    try {
      await upload.mutateAsync({ documentType, file })
      setUploadStatus({ kind: 'done', fileName: file.name })
    } catch (caught) {
      setUploadStatus({
        kind: 'failed',
        fileName: file.name,
        message: messageOf(caught),
      })
    }
  }

  async function prepareDownload(documentId: string) {
    setError(undefined)
    setDownloadingId(documentId)
    try {
      const { downloadUrl } = await getVerificationDocumentDownloadUrl(companyId, documentId)
      setDownloadLinks((current) => ({ ...current, [documentId]: downloadUrl }))
    } catch (caught) {
      setError(messageOf(caught))
    } finally {
      setDownloadingId(undefined)
    }
  }

  return (
    <section className={['glass-dense', styles.card].join(' ')}>
      <div className={styles.heading}>
        <h2 className="t-heading-sm">Company verification documents</h2>
        <p className="t-body-sm">
          Upload an RCCM certificate, an NIU attestation or taxpayer card, and address evidence.
          Accepted files are PDF, DOC, DOCX, JPG or PNG, up to 10 MB.
        </p>
      </div>

      <Field label="Document type">
        {(props) => (
          <Select
            {...props}
            value={documentType}
            onChange={(event) => setDocumentType(event.target.value as VerificationDocumentType)}
            options={DOCUMENT_TYPES}
          />
        )}
      </Field>

      <FileDrop
        accept=".pdf,.doc,.docx,.jpg,.jpeg,.png"
        help="Choose the evidence type above before uploading."
        status={uploadStatus}
        onSelect={(file) => void onSelect(file)}
      />

      {error && <p className={styles.error} role="alert">{error}</p>}

      {documents.isPending && <p className="t-body-sm">Loading uploaded documents.</p>}
      {documents.isError && (
        <p className={styles.error} role="alert">
          {messageOf(documents.error)}
        </p>
      )}
      {documents.data && documents.data.documents.length === 0 && (
        <p className="t-body-sm">No verification documents have been uploaded yet.</p>
      )}
      {documents.data && documents.data.documents.length > 0 && (
        <ul className={styles.list}>
          {documents.data.documents.map((document) => (
            <li className={styles.row} key={document.documentId}>
              <div className={styles.details}>
                <span className="t-body-sm">{DOCUMENT_LABELS[document.documentType]}</span>
                <span className="t-caption">{document.fileName}</span>
                {document.uploadedAt && (
                  <span className="t-caption">Uploaded {formatDate(document.uploadedAt)}</span>
                )}
              </div>
              {downloadLinks[document.documentId] ? (
                <a
                  className={styles.link}
                  href={downloadLinks[document.documentId]}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open file
                </a>
              ) : (
                <Button
                  variant="secondary"
                  loading={downloadingId === document.documentId}
                  onClick={() => void prepareDownload(document.documentId)}
                >
                  Get download link
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

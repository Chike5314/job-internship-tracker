import { http } from './http'
import type { VerificationStatus } from './enums'

export type PartnerType = 'INDEPENDENT_RECRUITER' | 'AGENCY' | 'PLACEMENT_OFFICE'
export type PartnerDocumentType =
  | 'RCCM_CERTIFICATE'
  | 'NIU_ATTESTATION'
  | 'NIU_TAXPAYER_CARD'
  | 'ADDRESS_LOCATION_PLAN'
  | 'ADDRESS_LEASE'
  | 'ADDRESS_ENEO_BILL'
  | 'ADDRESS_CAMWATER_BILL'
  | 'PROFESSIONAL_REFERENCE'
  | 'INSTITUTIONAL_LETTER'

export interface TalentPartner {
  partnerId: string
  partnerType: PartnerType
  displayName: string
  contactEmail: string
  verificationStatus: VerificationStatus
  preScreenStatus: 'NOT_RUN'
  preScreenFindings: string[]
  createdAt: string
  verifiedAt?: string
  verifiedBy?: string
  reviewedAt?: string
  reviewedBy?: string
  moderationNote?: string
  moderationHistory?: {
    from: string
    to: string
    by: string
    timestamp: string
    note?: string
    itemDecisions?: { itemId: string; decision: 'APPROVED' | 'REJECTED'; note?: string }[]
  }[]
}

export interface PartnerVerificationItem {
  itemId: string
  itemType: 'DOCUMENT' | 'IDENTITY_CHECK'
  documentType?: PartnerDocumentType
  fileName?: string
  contentType?: string
  fileSize?: number
  itemStatus: 'PENDING_UPLOAD' | 'SUBMITTED'
  preScreenStatus: 'NOT_RUN'
  preScreenFindings: string[]
  uploadedAt?: string
  reviewDecision?: 'APPROVED' | 'REJECTED'
  reviewNote?: string
  reviewedBy?: string
  reviewedAt?: string
}

export interface PartnerItemDecision {
  itemId: string
  decision: 'APPROVED' | 'REJECTED'
  note?: string
}

export function getMyPartner(): Promise<{ partner: TalentPartner | null }> {
  return http.get('/partners/mine')
}

export function registerPartner(params: {
  partnerType: PartnerType
  displayName: string
  rccmNumber?: string
  niu?: string
}): Promise<{ partner: TalentPartner }> {
  return http.post('/partners', { body: params })
}

export function listPartnerVerificationItems(
  partnerId: string,
): Promise<{ partnerId: string; items: PartnerVerificationItem[] }> {
  return http.get(`/partners/${partnerId}/verification-items`)
}

export function createPartnerVerificationUpload(
  partnerId: string,
  params: {
    documentType: PartnerDocumentType
    fileName: string
    contentType: string
    fileSize: number
  },
): Promise<{ itemId: string; uploadUrl: string; expiresInSeconds: number }> {
  return http.post(`/partners/${partnerId}/verification-items`, { body: params })
}

export function completePartnerVerificationUpload(
  partnerId: string,
  itemId: string,
): Promise<{ item: PartnerVerificationItem }> {
  return http.post(`/partners/${partnerId}/verification-items/${itemId}/complete`)
}

export function getPartnerVerificationDownloadUrl(
  partnerId: string,
  itemId: string,
): Promise<{ downloadUrl: string; expiresInSeconds: number }> {
  return http.get(`/partners/${partnerId}/verification-items/${itemId}/download-url`)
}

export function listAdminPartners(
  status: VerificationStatus,
): Promise<{ status: VerificationStatus; count: number; partners: TalentPartner[] }> {
  return http.get('/admin/partners', { query: { status } })
}

export function reviewPartner(
  partnerId: string,
  params: {
    verificationStatus: VerificationStatus
    note?: string
    itemDecisions?: PartnerItemDecision[]
  },
): Promise<{ partner: TalentPartner }> {
  return http.patch(`/admin/partners/${partnerId}/status`, { body: params })
}

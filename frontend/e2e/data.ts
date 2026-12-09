// The world the browser tests run in: one verified company with two published
// postings and a draft, one applicant with two applications, and one company
// waiting for verification. Shapes follow src/api/types.ts, which follows the
// handlers, so a change there that breaks a page shows up here.

const NOW = '2026-12-09T09:00:00Z'
const LATER = '2027-01-15T10:00:00Z'

export const company = {
  companyId: 'co_mountainview',
  companyName: 'Mountainview Labs',
  verificationStatus: 'VERIFIED',
  companyWebsiteUrl: 'https://mountainview.example.com',
  contactEmail: 'hiring@mountainview.example.com',
  createdAt: '2026-11-01T09:00:00Z',
  verifiedAt: '2026-11-02T09:00:00Z',
  verifiedBy: 'admin_chike',
}

export const pendingCompany = {
  companyId: 'co_sunrise',
  companyName: 'Sunrise Logistics',
  verificationStatus: 'PENDING_VERIFICATION',
  companyWebsiteUrl: 'https://sunrise.example.com',
  contactEmail: 'jobs@sunrise.example.com',
  createdAt: '2026-12-08T09:00:00Z',
}

const cvRequirement = { key: 'cv', label: 'CV or resume', kind: 'FILE', required: true }
const linksRequirement = { key: 'portfolio', label: 'Portfolio links', kind: 'TEXT', required: false }

const posting = <T extends object>(fields: T) => ({
  companyId: company.companyId,
  companyName: company.companyName,
  postingStatus: 'PUBLISHED',
  documentRequirements: [cvRequirement, linksRequirement],
  createdAt: '2026-12-01T09:00:00Z',
  isOpen: true,
  country: 'Cameroon',
  ...fields,
})

export const jobs = [
  posting({
    jobId: 'job_backend',
    title: 'Backend Engineering Intern',
    description: 'Build serverless APIs with Python and AWS.',
    opportunityType: 'PROFESSIONAL_INTERNSHIP',
    workModality: 'REMOTE',
    applicationDeadline: '2027-01-31T23:59:59Z',
    city: 'Buea',
    skills: ['Python', 'AWS'],
  }),
  posting({
    jobId: 'job_designer',
    title: 'Product Designer',
    description: 'Design the tools recruiters use every day.',
    opportunityType: 'FULL_TIME_JOB',
    workModality: 'HYBRID',
    city: 'Douala',
    createdAt: '2026-12-02T09:00:00Z',
  }),
  // Nobody has applied here yet, so the apply form opens on it.
  posting({
    jobId: 'job_support',
    title: 'Customer Support Associate',
    description: 'Help applicants and companies get the most out of Offerline.',
    opportunityType: 'FULL_TIME_JOB',
    workModality: 'REMOTE',
    createdAt: '2026-11-28T09:00:00Z',
  }),
]

export const draftJob = posting({
  jobId: 'job_data',
  title: 'Data Analyst',
  description: 'Turn hiring data into decisions.',
  opportunityType: 'FULL_TIME_JOB',
  workModality: 'ONSITE',
  postingStatus: 'DRAFT',
  isOpen: false,
  city: 'Yaounde',
})

export const applicant = {
  userId: 'app_amara',
  email: 'amara.nwosu@example.com',
  role: 'APPLICANT',
  fullName: 'Amara Nwosu',
  createdAt: '2026-11-20T09:00:00Z',
  cvCount: 1,
  phone: '+237 600 000 000',
  skills: ['Python', 'SQL'],
  academicInfo: { schoolName: 'University of Buea', fieldOfStudy: 'Computer Engineering', degreeLevel: 'BACHELORS' },
}

export const cvs = [
  {
    cvId: 'cv_1',
    label: 'Engineering CV',
    s3Key: 'cvs/app_amara/cv_1.pdf',
    uploadedAt: '2026-11-21T09:00:00Z',
    downloadUrl: 'https://files.e2e.test/cv_1.pdf',
  },
]

const history = (...entries: [string, string][]) =>
  entries.map(([status, timestamp]) => ({ status, timestamp, changedBy: 'system' }))

export const myApplications = [
  {
    applicationId: 'appl_backend',
    jobId: 'job_backend',
    jobTitle: 'Backend Engineering Intern',
    companyName: company.companyName,
    opportunityType: 'PROFESSIONAL_INTERNSHIP',
    status: 'INTERVIEW_SCHEDULED',
    appliedAt: '2026-12-03T09:00:00Z',
    canEdit: false,
    isFinal: false,
  },
  {
    applicationId: 'appl_designer',
    jobId: 'job_designer',
    jobTitle: 'Product Designer',
    companyName: company.companyName,
    opportunityType: 'FULL_TIME_JOB',
    status: 'SUBMITTED',
    appliedAt: '2026-12-08T09:00:00Z',
    canEdit: true,
    isFinal: false,
  },
]

const interview = {
  interviewId: 'int_1',
  scheduledAt: LATER,
  durationMinutes: 45,
  mode: 'ONLINE',
  locationOrLink: 'https://meet.e2e.test/backend',
  state: 'PROPOSED',
  proposedBy: company.companyId,
  proposedAt: NOW,
  sequence: 1,
  round: 1,
  roundLabel: 'Technical',
}

export const applicationDetails: Record<string, unknown> = {
  appl_backend: {
    ...myApplications[0],
    statusHistory: history(['SUBMITTED', '2026-12-03T09:00:00Z'], ['UNDER_REVIEW', '2026-12-04T09:00:00Z'], ['INTERVIEW_SCHEDULED', NOW]),
    answers: {},
    interviews: [interview],
    documentUrls: { cv: 'https://files.e2e.test/cv_1.pdf' },
    documentRequirements: [cvRequirement, linksRequirement],
  },
  appl_designer: {
    ...myApplications[1],
    statusHistory: history(['SUBMITTED', '2026-12-08T09:00:00Z']),
    answers: { portfolio: 'https://amara.example.com' },
    interviews: [],
    documentUrls: { cv: 'https://files.e2e.test/cv_1.pdf' },
    documentRequirements: [cvRequirement, linksRequirement],
  },
}

export const notifications = [
  {
    userId: 'app_amara',
    createdAt: NOW,
    notificationId: 'n_1',
    type: 'INTERVIEW_SCHEDULED',
    message: 'Mountainview Labs proposed an interview for Backend Engineering Intern.',
    read: false,
    expiresAt: 1830000000,
    link: '/applications/appl_backend',
  },
]

const pipelineRow = (fields: Record<string, unknown>) => ({
  applicantId: 'app_amara',
  applicantName: 'Amara Nwosu',
  applicantEmail: 'amara.nwosu@example.com',
  appliedAt: '2026-12-03T09:00:00Z',
  statusChangedAt: NOW,
  isFinal: false,
  interviewCount: 0,
  ...fields,
})

export const pipeline = [
  pipelineRow({ applicationId: 'appl_backend', status: 'INTERVIEW_SCHEDULED', interviewCount: 1, nextInterview: { scheduledAt: LATER, state: 'PROPOSED', round: 1, roundLabel: 'Technical' } }),
  pipelineRow({ applicationId: 'appl_diego', applicantId: 'app_diego', applicantName: 'Diego Santos', applicantEmail: 'diego.santos@example.com', status: 'SUBMITTED' }),
]

const funnel = {
  SUBMITTED: 2,
  UNDER_REVIEW: 1,
  INTERVIEW_SCHEDULED: 1,
  OFFER_EXTENDED: 0,
  OFFER_ACCEPTED: 0,
  OFFER_DECLINED: 0,
  REJECTED: 0,
  WITHDRAWN: 0,
}

export const companyAnalytics = {
  companyId: company.companyId,
  postings: 3,
  totalApplications: 2,
  funnel,
  offerAcceptanceRate: null,
  byOpportunityType: { PROFESSIONAL_INTERNSHIP: 2 },
  perPosting: [
    { jobId: 'job_backend', title: 'Backend Engineering Intern', postingStatus: 'PUBLISHED', applications: 2, newApplications: 1 },
    { jobId: 'job_designer', title: 'Product Designer', postingStatus: 'PUBLISHED', applications: 0, newApplications: 0 },
  ],
}

export const jobAnalytics = {
  jobId: 'job_backend',
  title: 'Backend Engineering Intern',
  totalApplications: 2,
  funnel,
  applicantsPerOffer: null,
  averageHoursInStage: {},
}

export const companyInterviews = [
  {
    applicationId: 'appl_backend',
    jobId: 'job_backend',
    jobTitle: 'Backend Engineering Intern',
    applicantId: 'app_amara',
    applicantName: 'Amara Nwosu',
    status: 'INTERVIEW_SCHEDULED',
    scheduledAt: LATER,
    durationMinutes: 45,
    mode: 'ONLINE',
    locationOrLink: 'https://meet.e2e.test/backend',
    interviewState: 'PROPOSED',
    round: 1,
    roundLabel: 'Technical',
  },
]

export const companyApplicants = [
  {
    applicantId: 'app_amara',
    fullName: 'Amara Nwosu',
    email: 'amara.nwosu@example.com',
    skills: ['Python', 'SQL'],
    applicationCount: 1,
    firstAppliedAt: '2026-12-03T09:00:00Z',
    lastActivityAt: NOW,
    furthestStatus: 'INTERVIEW_SCHEDULED',
    isActive: true,
    awaitingReview: 0,
    awaitingTheirReply: 1,
    applications: [
      {
        applicationId: 'appl_backend',
        jobId: 'job_backend',
        jobTitle: 'Backend Engineering Intern',
        status: 'INTERVIEW_SCHEDULED',
        appliedAt: '2026-12-03T09:00:00Z',
        statusChangedAt: NOW,
        isFinal: false,
        interviewCount: 1,
        nextInterview: { scheduledAt: LATER, state: 'PROPOSED', round: 1, roundLabel: 'Technical' },
      },
    ],
  },
]

export const adminOverview = {
  approximateCounts: { users: 42, companies: 5, postings: 12, applications: 87 },
  countsAreApproximate: true,
  awaitingVerification: 1,
}

# Offerline Requirements Catalog

Combined functional and non-functional requirement catalog extracted from both governing SRS documents.

# Job and Internship Tracker SRS, Version 1.5

- Google OAuth client credentials exist and federation through Cognito is correctly configured. If this is not available, email and password sign in still works, but requirement FR-1.1 is only partly satisfied.
- Applicant | Not knowing whether a company is real, and not knowing what happened to an application after submitting it. | FR-3.4, FR-4.3, FR-6.2, FR-8.1
- Applicant | Being asked for documents that have nothing to do with the position being applied for. | FR-5.1, FR-5.2
- Recruiter | Postings and pipeline tied to one member of staff who may leave or be unavailable. | FR-3.1, FR-3.2, FR-10.2
- Recruiter | Missing a new application because no one was watching the dashboard. | FR-8.2
- Admin | Unverified or abusive companies reaching applicants. | FR-3.3, FR-3.5, FR-4.6, FR-9.1, FR-9.2
- FR-1.1 | The system shall allow registration and sign in using an email and password pair, and shall additionally offer federated Google sign in to applicants. | Must
- FR-1.2 | The system shall place a self registering individual in the Applicant group and a self registering company in the Recruiter group. | Must
- FR-1.3 | The system shall provision Admin accounts manually, and shall not offer Admin as a self service sign up option. | Must
- FR-1.4 | The system shall protect all non public REST routes using Cognito authorisation, scoped by group membership. | Must
- FR-1.5 | The system shall place the authenticated user identifier and group claims in the request context available to Lambda, so that handlers never trust a user identifier supplied in the request body. | Must
- FR-1.6 | The system shall create the corresponding Users or Companies record the first time an account reaches the API, including applicants arriving through Google federation. | Must
- FR-1.7 | The system shall allow a user to sign out, invalidating the session held by the client. | Should
- FR-2.1 | The system shall maintain a single applicant profile per user containing contact information, a profile picture, skills and optionally a transcript. | Must
- FR-2.2 | The system shall allow an applicant to optionally store academic information, specifically school name, field of study and degree level, on their profile. | Must
- FR-2.3 | The system shall allow one applicant account to apply to any combination of full time, professional internship and academic internship postings without creating an additional account. | Must
- FR-2.4 | The system shall attach a CV to each application individually, so that it can be written for the posting being applied to. | Must
- FR-2.5 | The system shall pre fill an application form with the data already held on the applicant profile, leaving the applicant to supply only what is missing for that posting. | Should
- FR-2.6 | The system shall store every upload as a new object, so that documents already attached to a submitted application remain as they were submitted. | Must
- FR-2.7 | The system shall retain every CV an applicant uploads, with an optional label defaulting to the file name, and shall offer the ten most recent for reuse on later applications. | Must
- FR-3.1 | The system shall register each recruiter account as a company, holding its name, contact email, HTTPS website URL, office address and Google Maps URL. | Must
- FR-3.2 | The system shall treat the recruiter account as the owner of every posting it creates and of every application made to those postings. | Must
- FR-3.3 | The system shall place a newly registered recruiter account into a PENDING_VERIFICATION status. | Must
- FR-3.4 | The system shall require admin approval of a company before any posting created under that company can be published to applicants. | Must
- FR-3.5 | The system shall allow an admin to suspend a previously verified account, which shall immediately unpublish that account active postings. | Must
- FR-3.6 | The system shall validate that a submitted company website URL is a well formed HTTPS URL before accepting it. | Must
- FR-3.7 | The system shall notify the account by email when its verification request is approved or rejected. | Should
- FR-3.8 | The system shall allow a verified account to update its own details, returning it to PENDING_VERIFICATION only if the company name or website URL changes. | Could
- FR-4.1 | The system shall allow a recruiter or owner to create a draft posting classified as FULL_TIME_JOB, PROFESSIONAL_INTERNSHIP or ACADEMIC_INTERNSHIP. | Must
- FR-4.2 | The system shall require each posting to specify a workModality of ONSITE, HYBRID or REMOTE. | Must
- FR-4.3 | The system shall display the owning company verified website URL and Google Maps URL alongside any posting marked ONSITE or HYBRID. | Must
- FR-4.4 | The system shall support a posting lifecycle of DRAFT, PUBLISHED, CLOSED and EXPIRED. | Must
- FR-4.5 | The system shall allow a posting to specify an applicationDeadline and shall automatically transition the posting to EXPIRED once that deadline has passed. | Must
- FR-4.6 | The system shall prevent a posting from reaching PUBLISHED status while its owning company is not in VERIFIED status. | Must
- FR-4.7 | The system shall list PUBLISHED postings to applicants and shall exclude DRAFT, CLOSED and EXPIRED postings from that listing. | Must
- FR-4.8 | The system shall allow the owning recruiter account to edit or close any of its postings. | Must
- FR-4.9 | The system shall reject any attempt by one recruiter account to edit a posting owned by another. | Must
- FR-4.10 | The system shall continue to allow access to an EXPIRED posting for applicants who already applied to it, so their application record remains meaningful. | Should
- FR-4.11 | The system shall allow applicants to filter the posting listing by opportunity type, work modality, city, experience level and salary range, in any combination. | Must
- FR-4.12 | The system shall allow applicants to search the posting listing by keyword, matched against the posting title and the owning company name. | Must
- FR-4.13 | The system shall allow a posting to carry optional details including a salary range with currency and period, whether the salary is disclosed, city and country, experience level, number of openings, start date and required skills. | Must
- FR-4.14 | The system shall allow a recruiter to add further label and value pairs to a posting for details the standard fields do not cover, displayed alongside the posting. | Should
- FR-4.15 | The system shall offer a default set of document requirements when an opportunity type is chosen, and shall allow the recruiter to add, remove or rename them and to mark each as required or optional. | Must
- An application stays editable while it is in SUBMITTED. Because FR-5.3 forbids a second application to the same posting, an applicant who spots a mistake has no other route, so an edit window is a necessity rather than a convenience. Editing covers the attached documents and the free text. It never covers which posting the application targets, since that would be a different application altogether.
- FR-5.1 | The system shall render the application form required fields and attachments from the documentRequirements set on the target posting. | Must
- FR-5.2 | The system shall reject an application submission that omits any document the target posting marks as required. | Must
- FR-5.3 | The system shall prevent an applicant from submitting more than one application to the same posting. | Must
- FR-5.4 | The system shall upload all applicant documents to S3 using presigned URLs, without routing file contents through Lambda. | Must
- FR-5.5 | The system shall issue presigned upload URLs that expire within fifteen minutes of being generated. | Must
- FR-5.6 | The system shall reject an application to a posting that is not in PUBLISHED status. | Must
- FR-5.7 | The system shall reject an application submitted after the posting applicationDeadline has passed. | Must
- FR-5.8 | The system shall restrict uploaded documents to PDF, DOC, DOCX for documents and JPEG or PNG for images, and shall reject files above ten megabytes. | Should
- FR-5.9 | The system shall place every accepted submission on an SQS queue for processing, returning acknowledgement to the applicant without waiting for that processing to finish. | Must
- FR-5.10 | The system shall ask for a CV on every application, allowing the applicant to upload a new file or reuse an earlier one. | Must
- FR-5.11 | The system shall collect the cover letter and any authorisation letter with each application rather than from the profile, since both are written for a specific posting. | Must
- FR-5.12 | The system shall record on each application the exact document keys submitted with it, so that a recruiter always reviews the documents as they were submitted. | Must
- FR-5.13 | The system shall allow an applicant to change the documents and free text on their own application while it remains in SUBMITTED status. | Must
- FR-5.14 | The system shall refuse any change to an application from UNDER_REVIEW onward, and shall state the reason for the refusal. | Must
- FR-5.15 | The system shall record the time of the most recent edit on an application and display it to the recruiter reviewing it. | Should
- FR-6.1 | The system shall support the status values SUBMITTED, UNDER_REVIEW, INTERVIEW_SCHEDULED, OFFER_EXTENDED, OFFER_ACCEPTED, OFFER_DECLINED, REJECTED and WITHDRAWN for every application. | Must
- FR-6.2 | The system shall record every status change as an entry in a statusHistory list capturing the new status, the actor who made the change, an optional note and a timestamp. | Must
- FR-6.3 | The system shall allow an applicant to withdraw their own application at any point before it reaches a final status. | Must
- FR-6.4 | The system shall allow a recruiter account to transition an application through UNDER_REVIEW, INTERVIEW_SCHEDULED, OFFER_EXTENDED and REJECTED. | Must
- FR-6.5 | The system shall allow only the applicant who owns an application to move it to OFFER_ACCEPTED or OFFER_DECLINED, and only from OFFER_EXTENDED. | Must
- FR-6.6 | The system shall reject any status transition that is not permitted by the state model in Appendix A. | Must
- FR-6.10 | The system shall transition an application from SUBMITTED to UNDER_REVIEW automatically the first time a recruiter opens its detail view. | Must
- FR-6.7 | The system shall allow an applicant to view all of their own applications and the current status of each. | Must
- FR-6.8 | The system shall allow a recruiter account to view all applications submitted to its own postings. | Must
- FR-6.9 | The system shall prevent a recruiter account from viewing applications submitted to a posting it does not own. | Must
- FR-7.1 | The system shall store all applicant and company documents in a single private S3 bucket organised by prefix, for example cvs/, transcripts/ and authorization-letters/. | Must
- FR-7.2 | The system shall grant document access only through time limited presigned URLs. | Must
- FR-7.3 | The system shall block all public access on the document bucket and shall enable server side encryption at rest. | Must
- FR-7.5 | The system shall issue a download presigned URL only to an actor entitled to that document, meaning the owning applicant, a recruiter at the owning company, or an admin. | Must
- FR-8.1 | The system shall send an email notification through Amazon SES to an applicant on every status change to their application. | Must
- FR-8.2 | The system shall send an alert through Amazon SNS to the recruiter account that owns the posting when a new application is submitted to it. | Must
- FR-8.3 | The system shall buffer incoming application submissions through an SQS queue with an attached dead letter queue for failed processing. | Must
- FR-8.4 | The system shall retry a failed submission message up to three times before moving it to the dead letter queue. | Must
- FR-8.5 | The system shall include the posting title, the company name and the new status in every applicant notification email. | Should
- FR-8.6 | The system shall not fail an application submission because a notification could not be delivered. | Must
- Creating a company means creating an account, because a recruiter account and a company are the same record and that record is keyed on the account identifier. The admin supplies the company details, the platform creates the account and sends the contact address a temporary password, and the account arrives already verified unless the admin chooses to send it through the queue instead. Admin accounts themselves are still provisioned by hand under FR-1.3, and nothing in this section can create one.
- FR-9.1 | The system shall allow an admin to review and either approve or reject a pending company verification request. | Must
- FR-9.2 | The system shall allow an admin to suspend a company or an individual posting found to violate platform policy. | Must
- FR-9.3 | The system shall allow an admin to list all companies filtered by verification status. | Must
- FR-9.4 | The system shall record the admin who performed a verification or suspension action, together with a timestamp. | Should
- FR-9.5 | The system shall allow an admin to view platform level counts of users, companies, postings and applications, which may be approximate. | Could
- FR-9.6 | The system shall allow an admin to create a recruiter account on behalf of a company, recording the admin who created it and sending the contact address a temporary password. | Should
- FR-9.7 | The system shall allow an admin creating a company to mark it verified at the point of creation or to place it in the verification queue. | Should
- FR-9.8 | The system shall append every verification and suspension decision to a history on the company rather than replacing the previous decision. | Should
- FR-9.9 | The system shall not allow any account to be placed in the Admin group through the API. | Must
- FR-10.1 | The system shall display, for a single posting, a count of applicants at each status in the pipeline, presented as a funnel. | Must
- FR-10.2 | The system shall display at account level aggregate figures across all of that account postings, including total applicants over a period, offer acceptance rate and distribution of applicants by opportunityType. | Must
- FR-10.3 | The system shall compute an applicant to offer ratio per posting, to help a company identify postings attracting a poor match of candidates. | Should
- FR-10.4 | The system shall derive time in stage and funnel figures from the statusHistory recorded on each application, computed on read for the MVP. | Must
- FR-10.5 | The system shall scope every analytics view to the postings owned by the requesting recruiter account. | Must
- FR-11.1 | The system shall validate every request payload against the expected schema before performing any write. | Must
- FR-11.2 | The system shall return error responses in a single consistent JSON shape carrying a machine readable code and a human readable message. | Must
- FR-11.3 | The system shall never expose internal identifiers, stack traces or AWS resource names in an error returned to a client. | Must
- FR-11.4 | The system shall log every rejected request with enough context to diagnose it, without logging the contents of uploaded documents. | Must
- FR-12.1 | The system shall record an in application notification for every event that concerns a user, including application status changes, new applications to their postings, verification outcomes and interview invitations. | Must
- FR-12.2 | The system shall display an unread count and allow a user to mark one notification, or all of them, as read. | Must
- FR-12.3 | The system shall write notifications independently of email delivery, so that a failure in one channel leaves the other unaffected. | Must
- FR-12.4 | The system shall expire notifications automatically ninety days after they are created. | Should
- FR-12.5 | The system shall show a user only their own notifications. | Must
- FR-13.1 | The system shall allow a recruiter to schedule an interview on an application, recording the date and time, the duration, a mode of ONSITE or ONLINE, and either an address or a meeting link. | Must
- FR-13.2 | The system shall move the application to INTERVIEW_SCHEDULED when an interview is recorded against it. | Must
- FR-13.3 | The system shall email both parties an invitation carrying an iCalendar attachment, so the interview can be added to any calendar application. | Must
- FR-13.4 | The system shall allow the applicant to confirm or decline a scheduled interview. | Must
- FR-13.5 | The system shall allow the recruiter to reschedule or cancel an interview, reissuing the invitation on each change. | Must
- FR-13.6 | The system shall append each scheduled interview to a list on the application, so that rescheduling leaves the earlier entries intact. | Should
- FR-13.7 | The system shall reject an interview scheduled for a time already past. | Must
- FR-13.8 | The system shall show a recruiter account every interview scheduled across all of its postings within a requested date range, ordered by time. | Must
- FR-14.1 | The system shall allow a recruiter to apply one status change, with an optional shared note, to up to fifty selected applications on a posting. | Must
- FR-14.2 | The system shall validate each application in a bulk action separately against the state model, and shall report which succeeded and which were refused rather than failing the whole request. | Must
- FR-14.3 | The system shall place the notifications and emails arising from a bulk action on the existing queue, so the request returns without waiting for them. | Must
- FR-14.4 | The system shall record a separate statusHistory entry for each application changed by a bulk action. | Must
- FR-14.5 | The system shall allow a recruiter to export the applications for one posting or for the whole account as a CSV file covering posting, applicant, current status, key dates and status history. | Should
- FR-14.6 | The system shall deliver an export as a time limited presigned download URL rather than as a response body. | Should
- FR-14.7 | The system shall exclude applicant documents from an export, and shall restrict an export to the account that owns the postings it covers. | Must
- UC-01: Applicant registers and signs in
- Requirements | FR-1.1, FR-1.2, FR-1.6
- UC-02: Recruiter registers a company and awaits verification
- Requirements | FR-3.1, FR-3.3, FR-3.4, FR-3.6, FR-3.7, FR-9.1
- UC-03: Recruiter publishes a posting
- Requirements | FR-4.1, FR-4.2, FR-4.4, FR-4.5, FR-4.6
- UC-04: Applicant submits an application
- Requirements | FR-5.1 to FR-5.9, FR-8.2, FR-8.3
- UC-05: Recruiter advances an application through the pipeline
- Requirements | FR-6.2, FR-6.4, FR-6.6, FR-6.8, FR-6.9, FR-7.5, FR-8.1
- UC-06: Applicant responds to an offer
- Requirements | FR-6.5, FR-6.6
- UC-07: Admin suspends a company
- Requirements | FR-3.5, FR-9.2, FR-9.4
- UC-08: Recruiter reviews company analytics
- Requirements | FR-10.1 to FR-10.5
- Two fields on this table, companyId and opportunityType, are copied from the posting at submission time. This is a deliberate denormalisation. Without it, producing the account level analytics in FR-10.2 would need a read of the Jobs table for every application in the result set, which is exactly the kind of cost that is invisible during a demo and painful in production. The copied values are safe to duplicate because neither one ever changes for an existing posting.
- Fetch a user profile by identity | Users partition key userId | FR-2.1, UC-01
- Fetch a company by identifier | Companies partition key companyId | FR-3.1, FR-4.3
- List accounts awaiting verification | Companies VerificationStatusIndex | FR-9.1, FR-9.3
- Fetch a posting by identifier | Jobs partition key jobId | FR-4.7, UC-04
- List all postings of a given opportunity type | Jobs OpportunityTypeIndex | FR-4.11
- List all published postings, newest first | Jobs PostingStatusIndex | FR-4.7
- Filter or keyword match a posting listing | A filter expression applied to the PostingStatusIndex or OpportunityTypeIndex query | FR-4.11, FR-4.12
- List all postings belonging to an account | Jobs CompanyIndex | FR-4.8, FR-10.2
- Fetch a single application | Applications partition key applicationId | FR-6.7
- List every application submitted by an applicant | Applications ApplicantIndex | FR-6.7, UC-04
- List every application submitted to a posting | Applications JobIndex | FR-6.8, FR-10.1
- List a user notifications, newest first | Notifications partition key userId with sort key createdAt | FR-12.1, FR-12.2
- Aggregate applications across an account | Applications JobIndex per posting, using the denormalised companyId to avoid extra reads | FR-10.2, FR-10.5
- List every interview across an account within a date range | Applications CompanyInterviewIndex, ranged on nextInterviewAt | FR-13.8
- The pair of Applicant and Job is unique across Applications, which is the constraint behind FR-5.3.
- Two design points apply across the whole surface. Ownership is always verified inside the handler even after the group check has passed at the gateway, because a group claim proves the caller is a recruiter but not that it is the right one. And identifiers in the path are always checked against the caller token rather than taken on trust, which is what FR-1.5 requires.
- Internal communication between components is asynchronous where it can be. Application submission writes to SQS and returns, and the processing function consumes from the queue on its own schedule. Notification publishing through SNS and SES is likewise decoupled from the request that triggered it, which is what makes FR-8.6 achievable.
- NFR-1.1 | Read endpoints such as listing postings or fetching a profile shall respond within a reasonable interactive time under normal MVP load. | Under 500 ms at the 95th percentile
- NFR-1.2 | Application submission shall acknowledge the applicant without waiting for downstream processing to complete. | Under 1 s at the 95th percentile
- NFR-1.3 | Presigned URL generation shall not be a perceptible delay in the upload flow. | Under 300 ms
- NFR-1.4 | DynamoDB shall use on demand billing so that unpredictable MVP traffic is absorbed without manual capacity planning. | Applies always
- NFR-1.5 | Application ingestion shall be decoupled from processing through SQS so that a burst of submissions does not cause requests to fail. | Applies always
- NFR-1.6 | Queued submissions shall be processed and reflected in the recruiter view without undue delay. | Within 60 s of submission
- NFR-2.1 | All non public API routes shall require a valid Cognito issued token, checked against group membership.
- NFR-2.2 | All document access shall be mediated through time limited presigned S3 URLs. No bucket contents shall be publicly listable or publicly readable.
- NFR-2.3 | Credentials used for document processing shall be stored in AWS Secrets Manager and never in source code, environment variables or the repository.
- NFR-2.4 | Every Lambda function shall be granted only the IAM permissions it actually uses, scoped to the specific tables, queues and bucket prefixes it touches.
- NFR-2.5 | Data shall be encrypted in transit through HTTPS and at rest using AWS managed encryption on S3 and DynamoDB.
- NFR-2.6 | Ownership shall be verified inside every handler that returns or modifies user owned data, independently of the group check performed at the gateway.
- NFR-2.7 | Application logs shall not contain document contents, full tokens or personal data beyond the identifiers needed for diagnosis.
- Time in stage analytics are computed on read from statusHistory for the MVP, as stated in FR-10.4. If this becomes costly, a dedicated analytics events table populated through a DynamoDB stream could precompute the figures.
- Trigger to revisit | If an analytics response exceeds the NFR-1.1 target, or if a single company exceeds roughly a thousand applications.
- This is the authoritative state model referenced by FR-6.6. It becomes the state machine diagram listed in Appendix D.
- 3.1 Authentication | UC-01 | persistence_stack.py, application_stack.py | auth_service, identity_service
- 3.2 Applicant profile | UC-01, UC-04 | persistence_stack.py, application_stack.py | auth_service
- 3.3 Company management | UC-02, UC-07 | persistence_stack.py, application_stack.py | company_service
- 3.4 Posting management | UC-03 | persistence_stack.py, application_stack.py | jobs_service
- 3.5 Application submission | UC-04 | application_stack.py, persistence_stack.py | application_service
- 3.6 Status tracking | UC-05, UC-06 | persistence_stack.py, application_stack.py | application_service
- 3.7 Document storage | UC-04, UC-05 | persistence_stack.py | auth_service, application_service
- 3.8 Notifications | UC-04, UC-05 | application_stack.py | notification_service, processor_service
- 3.9 Admin moderation | UC-02, UC-07 | application_stack.py | company_service
- 3.10 Analytics | UC-08 | application_stack.py | jobs_service
- 3.13 Interview scheduling | UC-05 | application_stack.py | application_service, notification_service
- 3.14 Bulk actions and export | UC-08 | application_stack.py | jobs_service
- Activity diagram | The company verification flow from registration through admin decision to first published posting. | UC-02 and UC-03

# Offerline SRS, Version 2.0

- Google OAuth client credentials exist and federation through Cognito is correctly configured. If this is not available, email and password sign in still works, but requirement FR-1.1 is only partly satisfied. Repeat Google sign in requires the user pool email attribute to be mutable, which FR-1.8 states.
- Applicant | Not knowing whether a company is real, and not knowing what happened to an application after submitting it. | FR-3.4, FR-4.3, FR-6.2, FR-8.1
- Applicant | Being asked for documents that have nothing to do with the position being applied for. | FR-5.1, FR-5.2
- Company | Postings and pipeline tied to one member of staff who may leave or be unavailable, and no record of who did what. | FR-3.2, FR-15.1 to FR-15.6
- Company | Missing a new application because no one was watching the dashboard. | FR-8.2
- Company | Reading many CVs to find the few that fit. | FR-17.7, FR-18.1, FR-18.2, FR-10.6
- Talent partner | Introductions made over WhatsApp leave no record and no credit. | FR-19.5, FR-19.6, FR-19.12
- University | Placing students and receiving a trustworthy evaluation at the end. | FR-19.1, FR-22.3, FR-22.6
- Applicant | Personal data used or shared without their say. | NFR-8.1 to NFR-8.7, FR-18.6, FR-21.1
- Admin | Unverified or abusive companies reaching applicants. | FR-3.3, FR-3.5, FR-4.6, FR-9.1, FR-9.2, FR-16.1 to FR-16.5, FR-18.9
- FR-1.1 | The system shall allow registration and sign in using an email and password pair, and shall additionally offer federated Google sign in to applicants. | Must
- FR-1.2 | The system shall place a self registering individual in the Applicants group, a person who registers or joins a company in the Recruiters group, and a registering talent partner in the TalentPartners group. | Must
- FR-1.3 | The system shall provision Admin accounts manually, and shall not offer Admin as a self service sign up option. | Must
- FR-1.4 | The system shall protect all non public REST routes using Cognito authorisation, scoped by group membership. | Must
- FR-1.5 | The system shall place the authenticated user identifier and group claims in the request context available to Lambda, so that handlers never trust a user identifier supplied in the request body. | Must
- FR-1.6 | The system shall create the corresponding Users record the first time an account reaches the API, including applicants arriving through Google federation, and the Companies or Partners record when a company or talent partner registers. | Must
- FR-1.7 | The system shall allow a user to sign out, invalidating the session held by the client. | Should
- FR-1.8 | The system shall allow a returning Google user to sign in any number of times, updating the mapped email and name on each sign in. Phase 1. | Must
- FR-1.9 | The system shall show each person the areas of every role they hold, and let a person who belongs to several company teams choose which company they are working in. Phase 1. | Must
- FR-1.10 | The system shall move every account in the version 1 Recruiters group into the Companies group, and accept the Companies group on every route that accepted Recruiters. Phase 1. | Must
- FR-2.1 | The system shall maintain a single applicant profile per user containing contact information, a profile picture, skills and optionally a transcript. | Must
- FR-2.2 | The system shall allow an applicant to optionally store academic information, specifically school name, field of study and degree level, on their profile. | Must
- FR-2.3 | The system shall allow one applicant account to apply to any combination of full time, professional internship and academic internship postings without creating an additional account. | Must
- FR-2.4 | The system shall attach a CV to each application individually, so that it can be written for the posting being applied to. | Must
- FR-2.5 | The system shall pre fill an application form with the data already held on the applicant profile, leaving the applicant to supply only what is missing for that posting. | Should
- FR-2.6 | The system shall store every upload as a new object, so that documents already attached to a submitted application remain as they were submitted. | Must
- FR-2.7 | The system shall retain every CV an applicant uploads, with an optional label defaulting to the file name, and shall offer the ten most recent for reuse on later applications. | Must
- FR-2.8 | The system shall add a CV to the reuse list only once its upload has reached storage, and shall add each stored CV once. As built in version 1. | Must
- FR-2.9 | The system shall offer details parsed from a CV as suggestions for the profile, as set out in Section 3.17. Phase 1. | Must
- FR-2.10 | The system shall let an applicant choose English or French and keep that choice on the profile. Phase 2. | Must
- FR-2.11 | The system shall let an applicant control three consents separately on the profile: being discoverable by companies, being represented by a talent partner, and AI scoring of their applications. Phase 1. | Must
- FR-3.1 | The system shall register each company with its name, contact email, HTTPS website URL, office address, Google Maps URL and the registration details in Section 3.16. | Must
- FR-3.2 | The system shall record the company as the owner of every posting its team creates and of every application made to those postings. | Must
- FR-3.3 | The system shall place a newly registered company into a PENDING_VERIFICATION status. | Must
- FR-3.4 | The system shall require admin approval of a company before any posting created under that company can be published to applicants. | Must
- FR-3.5 | The system shall allow an admin to suspend a previously verified company, which shall immediately unpublish its active postings. | Must
- FR-3.6 | The system shall validate that a submitted company website URL is a well formed HTTPS URL before accepting it. | Must
- FR-3.7 | The system shall notify the company's owners by email when its verification request is approved or rejected, giving the reason for a rejection. | Should
- FR-3.8 | The system shall allow the owners of a verified company to update its details, returning it to PENDING_VERIFICATION when the company name, website URL or registration numbers change. | Could
- FR-3.9 | The system shall allow owners to upload a company logo, shown on the company's postings and page. As built in version 1. | Should
- FR-3.10 | The system shall give each verified company a public page with its logo, description, photos, benefits and open postings. Phase 2. | Should
- FR-3.11 | The system shall show on the company page testimonials from completed internships, written by the interns themselves and shown with their consent. Phase 3. | Could
- FR-4.1 | The system shall allow a recruiter or owner at a verified company to create a posting classified as FULL_TIME_JOB, PROFESSIONAL_INTERNSHIP or ACADEMIC_INTERNSHIP. | Must
- FR-4.2 | The system shall require each posting to specify a workModality of ONSITE, HYBRID or REMOTE. | Must
- FR-4.3 | The system shall display the owning company verified website URL and Google Maps URL alongside any posting marked ONSITE or HYBRID. | Must
- FR-4.4 | The system shall support a posting lifecycle of DRAFT, PUBLISHED, CLOSED and EXPIRED. | Must
- FR-4.5 | The system shall allow a posting to specify an applicationDeadline and shall automatically transition the posting to EXPIRED once that deadline has passed. | Must
- FR-4.6 | The system shall prevent a posting from reaching PUBLISHED status while its owning company is not in VERIFIED status. | Must
- FR-4.7 | The system shall list PUBLISHED postings to applicants and shall exclude DRAFT, CLOSED and EXPIRED postings from that listing. | Must
- FR-4.8 | The system shall allow the recruiters and owners of the owning company to edit or close any of its postings. | Must
- FR-4.9 | The system shall reject any attempt by a member of one company to edit a posting owned by another company. | Must
- FR-4.10 | The system shall continue to allow access to an EXPIRED posting for applicants who already applied to it, so their application record remains meaningful. | Should
- FR-4.11 | The system shall allow applicants to filter the posting listing by opportunity type, work modality, city, experience level and salary range, in any combination. | Must
- FR-4.12 | The system shall allow applicants to search the posting listing by keyword, matched against the posting title and the owning company name. | Must
- FR-4.13 | The system shall allow a posting to carry optional details including a salary range with currency and period, whether the salary is disclosed, city and country, experience level, number of openings, start date and required skills. | Must
- FR-4.14 | The system shall allow a recruiter to add further label and value pairs to a posting for details the standard fields do not cover, displayed alongside the posting. | Should
- FR-4.15 | The system shall offer a default set of document requirements when an opportunity type is chosen, and shall allow the recruiter to add, remove or rename them and to mark each as required or optional. | Must
- FR-4.16 | The system shall scan every posting for signs of fraud before it is published, as set out in FR-18.9. Phase 1. | Must
- FR-4.17 | The system shall offer recruiters a drafting assistant that turns short notes into a complete posting, as set out in FR-18.8. Phase 1. | Should
- An application stays editable while it is in SUBMITTED. Because FR-5.3 forbids a second application to the same posting, an applicant who spots a mistake has no other route, so an edit window is a necessity rather than a convenience. Editing covers the attached documents and the free text. It never covers which posting the application targets, since that would be a different application altogether.
- FR-5.1 | The system shall render the application form required fields and attachments from the documentRequirements set on the target posting. | Must
- FR-5.2 | The system shall reject an application submission that omits any document the target posting marks as required. | Must
- FR-5.3 | The system shall prevent an applicant from submitting more than one application to the same posting. | Must
- FR-5.4 | The system shall upload all applicant documents to S3 using presigned URLs, without routing file contents through Lambda. | Must
- FR-5.5 | The system shall issue presigned upload URLs that expire within fifteen minutes of being generated. | Must
- FR-5.6 | The system shall reject an application to a posting that is not in PUBLISHED status. | Must
- FR-5.7 | The system shall reject an application submitted after the posting applicationDeadline has passed. | Must
- FR-5.8 | The system shall restrict uploaded documents to PDF, DOC, DOCX for documents and JPEG or PNG for images, and shall reject files above ten megabytes. | Should
- FR-5.9 | The system shall place every accepted submission on an SQS queue for processing, returning acknowledgement to the applicant without waiting for that processing to finish. | Must
- FR-5.10 | The system shall ask for a CV on every application, allowing the applicant to upload a new file or reuse an earlier one. | Must
- FR-5.11 | The system shall collect the cover letter and any authorisation letter with each application rather than from the profile, since both are written for a specific posting. | Must
- FR-5.12 | The system shall record on each application the exact document keys submitted with it, so that a recruiter always reviews the documents as they were submitted. | Must
- FR-5.13 | The system shall allow an applicant to change the documents and free text on their own application while it remains in SUBMITTED status. | Must
- FR-5.14 | The system shall refuse any change to an application from UNDER_REVIEW onward, and shall state the reason for the refusal. | Must
- FR-5.15 | The system shall record the time of the most recent edit on an application and display it to the recruiter reviewing it. | Should
- FR-5.16 | The system shall accept an application presented by a talent partner once the applicant has confirmed it, applying every rule in this section to it as to any other application. Phase 2. | Must
- FR-6.1 | The system shall support the status values SUBMITTED, UNDER_REVIEW, INTERVIEW_SCHEDULED, OFFER_EXTENDED, OFFER_ACCEPTED, OFFER_DECLINED, REJECTED and WITHDRAWN for every application. | Must
- FR-6.2 | The system shall record every status change as an entry in a statusHistory list capturing the new status, the actor who made the change, an optional note and a timestamp. | Must
- FR-6.3 | The system shall allow an applicant to withdraw their own application at any point before it reaches a final status. | Must
- FR-6.4 | The system shall allow a recruiter or owner to transition an application through UNDER_REVIEW, INTERVIEW_SCHEDULED, OFFER_EXTENDED and REJECTED. | Must
- FR-6.5 | The system shall allow only the applicant who owns an application to move it to OFFER_ACCEPTED or OFFER_DECLINED, and only from OFFER_EXTENDED. | Must
- FR-6.6 | The system shall reject any status transition that is not permitted by the state model in Appendix A. | Must
- FR-6.10 | The system shall transition an application from SUBMITTED to UNDER_REVIEW automatically the first time a recruiter opens its detail view. | Must
- FR-6.7 | The system shall allow an applicant to view all of their own applications and the current status of each. | Must
- FR-6.8 | The system shall allow company team members to view all applications submitted to their company's postings. | Must
- FR-6.9 | The system shall prevent a company team member from viewing applications submitted to a posting another company owns. | Must
- FR-6.11 | The system shall allow a recruiter or owner to reinstate a REJECTED application, returning it to the status it held before the rejection, with UNDER_REVIEW as the earliest. As built in version 1. | Must
- FR-6.12 | The system shall append the reinstatement to statusHistory, keeping the rejection entry, and shall accept one reinstatement when two are attempted at once. As built in version 1. | Must
- FR-6.13 | The system shall tell the applicant, by email and in application, that the decision on their application was withdrawn and it is being read again. As built in version 1. | Must
- FR-6.14 | The system shall allow a recruiter to withdraw an offer that is still open by moving it from OFFER_EXTENDED to REJECTED. As built in version 1. | Should
- FR-6.15 | The system shall generate an offer letter from a company template when an offer is extended, which the applicant accepts or declines in the existing offer flow. Phase 3. | Could
- FR-7.1 | The system shall store all applicant and company documents in a single private S3 bucket organised by prefix, for example cvs/, transcripts/, authorization-letters/, company-verification/, certificates/ and exports/. | Must
- FR-7.2 | The system shall grant document access only through time limited presigned URLs. | Must
- FR-7.3 | The system shall block all public access on the document bucket and shall enable server side encryption at rest. | Must
- FR-7.5 | The system shall issue a download presigned URL only to an actor entitled to that document, meaning the owning applicant, a member of the owning company's team, a talent partner the applicant has shared it with, or an admin. | Must
- FR-8.1 | The system shall send an email notification through Amazon SES to an applicant on every status change to their application. | Must
- FR-8.2 | The system shall send an alert through Amazon SNS to the company that owns the posting when a new application is submitted to it, reaching each team member who has alerts turned on. | Must
- FR-8.3 | The system shall buffer incoming application submissions through an SQS queue with an attached dead letter queue for failed processing. | Must
- FR-8.4 | The system shall retry a failed submission message up to three times before moving it to the dead letter queue. | Must
- FR-8.5 | The system shall include the posting title, the company name and the new status in every applicant notification email. | Should
- FR-8.6 | The system shall not fail an application submission because a notification could not be delivered. | Must
- FR-8.7 | The system shall send notifications and email in the language the recipient chose. Phase 2. | Must
- FR-8.8 | The system shall let a user receive SMS for interview invitations and status changes, using a phone number they verified. Phase 2. | Should
- Creating a company means creating its organisation record and its first owner. The admin supplies the company details, the platform creates the owner's account and sends the contact address a temporary password, and the company arrives already verified unless the admin chooses to send it through the queue instead. Admin accounts themselves are still provisioned by hand under FR-1.3, and nothing in this section can create one.
- FR-9.1 | The system shall allow an admin to review and either approve or reject a pending company verification request. | Must
- FR-9.2 | The system shall allow an admin to suspend a company or an individual posting found to violate platform policy. | Must
- FR-9.3 | The system shall allow an admin to list all companies filtered by verification status. | Must
- FR-9.4 | The system shall record the admin who performed a verification or suspension action, together with a timestamp. | Should
- FR-9.5 | The system shall allow an admin to view platform level counts of users, companies, postings and applications, which may be approximate. | Could
- FR-9.6 | The system shall allow an admin to create a company and its first owner on behalf of an organisation, recording the admin who created it and sending the contact address a temporary password. | Should
- FR-9.7 | The system shall allow an admin creating a company to mark it verified at the point of creation or to place it in the verification queue. | Should
- FR-9.8 | The system shall append every verification and suspension decision to a history on the company rather than replacing the previous decision. | Should
- FR-9.9 | The system shall not allow any account to be placed in the Admin group through the API. | Must
- FR-9.10 | The system shall give admins a verification queue that shows each company's or talent partner's documents in the page, the pre-screen findings and a checklist, and records the decision against each item. Phase 1. | Must
- FR-9.11 | The system shall keep an audit log of every admin action, showing who acted, on what, and when. Phase 1. | Should
- FR-9.12 | The system shall give admins a queue of flagged content, fed by the fraud scan and by reports on postings, messages, portfolio items and talent partners, where each item can be released or removed. Phase 1. | Must
- FR-9.13 | The system shall allow an admin to publish an announcement as an in application banner, an email, or both, to all users or to one user class. Phase 2. | Should
- FR-9.14 | The system shall show admins platform metrics by city, opportunity type and month, including active postings, applications, placements and time spent in the verification queue. Phase 2. | Should
- FR-9.15 | The system shall allow an admin to suspend a talent partner or an applicant account, recording the reason. Phase 2. | Should
- FR-10.1 | The system shall display, for a single posting, a count of applicants at each status in the pipeline, presented as a funnel. | Must
- FR-10.2 | The system shall display at account level aggregate figures across all of that account postings, including total applicants over a period, offer acceptance rate and distribution of applicants by opportunityType. | Must
- FR-10.3 | The system shall compute an applicant to offer ratio per posting, to help a company identify postings attracting a poor match of candidates. | Should
- FR-10.4 | The system shall derive time in stage and funnel figures from the statusHistory recorded on each application, computed on read for the MVP. | Must
- FR-10.5 | The system shall scope every analytics view to the postings owned by the requesting member's company. | Must
- FR-10.6 | The system shall give a company an applicants directory that lists each person once across all its postings, with how far they got, whether they are still in play, whether they have applied before, and who is waiting on whom. As built in version 1. | Should
- FR-10.7 | The system shall show where each application came from, distinguishing direct applications, invitations and talent partner presentations. Phase 2. | Should
- FR-11.1 | The system shall validate every request payload against the expected schema before performing any write. | Must
- FR-11.2 | The system shall return error responses in a single consistent JSON shape carrying a machine readable code and a human readable message. | Must
- FR-11.3 | The system shall never expose internal identifiers, stack traces or AWS resource names in an error returned to a client. | Must
- FR-11.4 | The system shall log every rejected request with enough context to diagnose it, without logging the contents of uploaded documents. | Must
- FR-12.1 | The system shall record an in application notification for every event that concerns a user, including application status changes, new applications to their postings, verification outcomes and interview invitations. | Must
- FR-12.2 | The system shall display an unread count and allow a user to mark one notification, or all of them, as read. | Must
- FR-12.3 | The system shall write notifications independently of email delivery, so that a failure in one channel leaves the other unaffected. | Must
- FR-12.4 | The system shall expire notifications automatically ninety days after they are created. | Should
- FR-12.5 | The system shall show a user only their own notifications. | Must
- FR-13.1 | The system shall allow a recruiter to schedule an interview on an application, recording the date and time, the duration, a mode of ONSITE or ONLINE, and either an address or a meeting link. | Must
- FR-13.2 | The system shall move the application to INTERVIEW_SCHEDULED when its first interview round is recorded. | Must
- FR-13.3 | The system shall email both parties an invitation carrying an iCalendar attachment, so the interview can be added to any calendar application. | Must
- FR-13.4 | The system shall allow the applicant to confirm or decline a scheduled interview. | Must
- FR-13.5 | The system shall allow the recruiter to reschedule or cancel an interview, reissuing the invitation on each change. | Must
- FR-13.6 | The system shall append each scheduled interview to a list on the application, so that rescheduling leaves the earlier entries intact. | Should
- FR-13.7 | The system shall reject an interview scheduled for a time already past. | Must
- FR-13.8 | The system shall show a company team every interview scheduled across all of its postings within a requested date range, ordered by time. | Must
- FR-13.9 | The system shall run interviews in numbered rounds with an optional label, with one round open at a time, and shall record a status history entry for the first round only. As built in version 1. | Must
- FR-13.10 | The system shall list interviews whose time has passed with no outcome recorded, so a company can close each one. As built in version 1. | Must
- FR-13.11 | The system shall let interviewers score a round against criteria the company defines, and compare the scores across candidates. Phase 3. | Should
- FR-13.12 | The system shall let a recruiter offer several time slots for a round and let the applicant choose one. Phase 3. | Could
- FR-14.1 | The system shall allow a recruiter to apply one status change, with an optional shared note, to up to fifty selected applications on a posting. | Must
- FR-14.2 | The system shall validate each application in a bulk action separately against the state model, and shall report which succeeded and which were refused rather than failing the whole request. | Must
- FR-14.3 | The system shall place the notifications and emails arising from a bulk action on the existing queue, so the request returns without waiting for them. | Must
- FR-14.4 | The system shall record a separate statusHistory entry for each application changed by a bulk action. | Must
- FR-14.5 | The system shall allow a recruiter to export the applications for one posting or for the whole account as a CSV file covering posting, applicant, current status, key dates and status history. | Should
- FR-14.6 | The system shall deliver an export as a time limited presigned download URL rather than as a response body. | Should
- FR-14.7 | The system shall exclude applicant documents from an export, and shall restrict an export to the company that owns the postings it covers. | Must
- FR-15.1 | The system shall hold each company as an organisation record with its own identifier, separate from the logins of its team members. | Must | 1
- FR-15.2 | The system shall allow a person to belong to a company team with one of the roles Owner, Recruiter or Viewer. | Must | 1
- FR-15.3 | The system shall allow an owner to invite a person to the team by email, and shall add the person when they accept the invitation and sign in. | Must | 1
- FR-15.4 | The system shall allow an owner to change a member's role or remove a member, ending that member's access to the company at once. | Must | 1
- FR-15.5 | The system shall keep at least one owner on every company at all times. | Must | 1
- FR-15.6 | The system shall record the individual team member who acted on every status history entry, interview, message and export. | Must | 1
- FR-15.7 | The system shall convert each company registered before version 2.0 into an organisation record whose first owner is its original login, keeping its identifier, postings and applications. | Must | 1
- FR-15.8 | The system shall limit Viewers to reading postings, pipelines, applications and analytics. | Must | 1
- FR-15.9 | The system shall let a person belong to more than one company team and switch between them. | Could | 3

## FR-15.3 and FR-15.4 implementation summary

- Owner email invitations are implemented through SES.
- Raw invitation tokens use 32 bytes of cryptographic randomness and are stored
  only as SHA-256 hashes.
- Invitations expire after seven days and are accepted once only.
- Acceptance is tied to the organisation, invited email, and authenticated
  Cognito account.
- Owners can change roles and remove members.
- Removed members and Viewers lose write access on their next protected request.
- The final Owner is protected from removal or demotion.

## FR-1.10 and FR-15.7 implementation summary

- The runtime uses an `Organisations` table. Each migrated organisation keeps
  the source `companyId` as its `organisationId` and retains `companyId` as the
  compatibility identifier used by postings and applications.
- The migration copies every company row so the runtime can read one
  organisation model. It preserves verification statuses and all existing
  posting and application rows. A pre-version-2 login becomes the active
  `OWNER` membership and the organisation's `firstOwnerUserId`.
- Company authorization uses the Cognito `Companies` group. Every user in the
  legacy `Recruiters` group is added to `Companies` and removed from
  `Recruiters`; team roles remain `OWNER`, `RECRUITER` and `VIEWER`.
- `scripts/migrate_legacy_companies.py` is read-only by default. Its dry-run
  report contains before and projected-after counts, identifiers, group
  membership, active Owner counts and posting/application relationships. Apply requires an explicit
  `--apply --confirm-quiesced`, creates each organisation and missing first
  Owner in a DynamoDB transaction, then verifies source rows, links and group
  membership. A mismatch triggers compensating rollback for writes made by the
  run.
- Classification uses an operator-supplied UTC `createdAt` cutoff. Confirm the
  cutoff against the sanitized production snapshot before applying. Automated
  migration tests use multiple company statuses, existing and missing Owner
  memberships, company team accounts, postings, applications, dry-run, rollback
  and repeat execution.
- The production-shaped dry-run is a release gate. It must use a sanitized,
  isolated copy and pass before any production apply. The live production
  migration has not been run.
- FR-16.1 | The system shall ask a registering company for its RCCM number and NIU, with uploaded copies of the RCCM certificate and the NIU attestation or taxpayer card. | Must | 1
- FR-16.2 | The system shall ask a registering company for evidence of its address: a location plan, a lease, or a recent ENEO or Camwater bill. | Must | 1
- FR-16.3 | The system shall store verification documents under the company-verification/ prefix, readable only by admins and the company's owners. | Must | 1
- FR-16.4 | The system shall pre-screen each verification document as it arrives, extracting the company name and registration numbers and flagging any that differ from the registration form. | Should | 1
- FR-16.5 | The system shall mark a company VERIFIED once an admin has reviewed its documents and approved it. | Must | 1
- FR-16.6 | The system shall award the Trusted badge to a verified company that provides a current ACF and whose legal representative's identity an admin has checked. | Should | 2
- FR-16.7 | The system shall record the date of the ACF provided and remove the Trusted badge when the ACF is no longer current. | Should | 2
- FR-16.8 | The system shall apply a separate checklist to universities, associations and public bodies, accepting their own registration or creation documents. | Should | 2
- FR-16.9 | The system shall delete verification documents ninety days after the admin decision, keeping a record of each item checked, by whom and when. | Must | 1
- FR-16.10 | The system shall delete an identity document image as soon as the admin records the identity check. | Must | 2

## FR-16.1 to FR-16.5 and FR-9.10 implementation summary

- New company registrations require RCCM and NIU strings. Each must be
  non-blank and no longer than 100 characters. Format-specific number rules and
  evidence validity periods remain open under SRS decision 8.8.
- Verification evidence types are RCCM certificate, NIU attestation or
  taxpayer card, and address location plan, lease, ENEO bill or Camwater bill.
- Uploads accept matching PDF, DOC, DOCX, JPG, JPEG or PNG MIME types from
  1 byte through 10 MiB.
- The API generates keys as
  `company-verification/<companyId>/<documentType>/<uuid>-<safeFileName>`.
  Presigned PUT URLs bind content type and size and expire after 15 minutes.
- Company owners can upload, list and request a five-minute presigned GET URL.
  Platform Admins can list and read. Recruiters, Viewers and non-members receive
  403; unauthenticated requests receive 401. API responses omit raw S3 keys and
  public object URLs.
- RCCM and NIU are stored on the Companies item. The
  `VerificationDocuments` table stores per-file metadata, upload state and
  retention metadata, with a retention index provisioned by CDK.
- Moto-backed integration tests cover Owner upload and read, Admin read,
  forbidden roles and cross-company access, unauthenticated access, malformed
  registration values, file constraints and generated key scope.
- The Admin verification queue lists company and talent-partner submissions,
  displays each submitted item, shows pre-screen status and findings, and
  provides a checklist for individual item decisions. PDF and image evidence is
  previewed in the page; other accepted file types use a protected presigned
  read URL.
- An Admin records an `APPROVED` or `REJECTED` decision and optional note for
  every submitted item. Item records store `reviewDecision`, `reviewNote`,
  `reviewedBy` and `reviewedAt`; the complete decision set and overall outcome
  are retained in the moderation history.
- Item decisions, retention dates and the company-level `VERIFIED` or
  `REJECTED` decision are written in one DynamoDB transaction. Partner item
  decisions and the overall partner outcome use the same atomic review pattern.
  Approval requires the partner-type checklist and an `APPROVED` decision for
  every submitted item. Company approval requires RCCM, NIU and address
  evidence, with every item approved.
- Company and partner statuses are `PENDING_VERIFICATION`, `VERIFIED`,
  `REJECTED` and `SUSPENDED`. A rejection or suspension requires an overall
  reason. Item-level decisions may include a note. Review records carry
  `reviewedBy` and `reviewedAt`; company and partner review history records the
  Admin, decision, note and timestamp. A rejected account may upload additional
  evidence and receives `VERIFIED` only after a later complete approval review.
- Each company may upload up to 99 verification document records so a decision
  fits within DynamoDB's transaction limit. Independent recruiters complete an
  Admin identity checklist and provide a professional reference; agencies
  provide RCCM, NIU and address evidence; placement offices provide an
  institutional letter.
- Owners and Recruiters may create drafts before verification. Every publishing
  transition requires the company status to be `VERIFIED`; pending and rejected
  companies receive 403 when publishing, including when reopening a closed
  posting.
- Pre-screen status is `NOT_RUN` with an empty findings list until an extraction
  service is connected. The Admin queue displays this state for each item.
- Integration coverage includes company and partner item decisions, audit data,
  Admin-only review, transaction rollback, and Owner and Recruiter publishing
  for pending, rejected and verified companies. Saving drafts remains available
  before verification.

- FR-17.1 | The system shall extract text from each uploaded CV in PDF, DOC or DOCX format and identify skills, education, work experience and languages. | Must | 1
- FR-17.2 | The system shall read scanned and image based CVs through optical character recognition. | Should | 1
- FR-17.3 | The system shall parse each stored CV once and reuse the result for every application that attaches it. | Must | 1
- FR-17.4 | The system shall offer the parsed details to the applicant as suggestions, saving to the profile only those the applicant accepts. | Must | 1
- FR-17.5 | The system shall parse CVs written in English and in French. | Must | 1
- FR-17.6 | The system shall parse in the background, completing the upload without waiting for the result. | Must | 1
- FR-17.7 | The system shall show the recruiter the parsed summary of skills, education and experience on each application. | Should | 1
- FR-18.1 | The system shall give each application a match score from 0 to 100 against its posting, with up to three strengths and three gaps, each tied to a posting field such as skills, experience level or required documents. | Must | 1
- FR-18.2 | The system shall let recruiters sort and filter a pipeline by match score. | Must | 1
- FR-18.3 | The system shall label every AI result in the interface as an AI suggestion. | Must | 1
- FR-18.4 | The system shall change an application's status only on the action of a person. | Must | 1
- FR-18.5 | The system shall send the model the posting and the parsed CV content only, leaving out the applicant's name, gender, age, photograph and school name. | Must | 1
- FR-18.6 | The system shall let an applicant opt out of AI scoring, showing their applications unscored and handling them in every other way as usual. | Must | 1
- FR-18.7 | The system shall record the model identifier, the prompt version and the time with every AI result. | Must | 1
- FR-18.8 | The system shall draft a complete posting from a recruiter's short notes, suggesting the opportunity type and document requirements, for the recruiter to edit before saving. | Should | 1
- FR-18.9 | The system shall scan each posting before publication for signs of fraud, such as fees asked of applicants, contact only through outside messaging apps, or implausible pay, and shall hold a flagged posting in the admin queue until an admin releases it. | Must | 1
- FR-18.10 | The system shall show an applicant, before they submit, how the chosen CV matches the posting and what appears to be missing, keeping submission available throughout. | Should | 2
- FR-18.11 | The system shall suggest interview questions for a scheduled round, drawn from the posting and the applicant's parsed CV. | Could | 2
- FR-18.12 | The system shall draft constructive feedback when an application is rejected, sent only after a recruiter edits or approves it. | Could | 2
- FR-18.13 | The system shall keep every feature available when the AI service is unavailable, showing results as pending until it returns. | Must | 1
- FR-19.1 | The system shall let a talent partner register as an independent recruiter, an agency or a university placement office, and place it in the TalentPartners group. | Must | 2
- FR-19.2 | The system shall verify a talent partner before it can act: company documents for an agency, an identity check and a professional reference for an independent recruiter, and an institutional letter for a placement office. | Must | 2
- FR-19.3 | The system shall let a talent partner invite an applicant to its roster, adding the applicant once they accept, and shall let the applicant leave the roster at any time. | Must | 2
- FR-19.4 | The system shall show a talent partner a roster member's applications only while the applicant chooses to share them. | Must | 2
- FR-19.5 | The system shall let a talent partner present a roster member for a published posting, reaching the company once the applicant confirms. | Must | 2
- FR-19.6 | The system shall show on a presented application which talent partner presented it. | Must | 2
- FR-19.7 | The system shall let a company owner grant a talent partner a mandate for one posting or for all of the company's hiring, and end it at any time. | Must | 2
- FR-19.8 | The system shall let a talent partner with a mandate follow the pipeline of the postings it covers, read only, and present candidates to them. | Must | 2
- FR-19.9 | The system shall let a talent partner with a mandate draft postings for the company, published once a company owner or recruiter approves them. | Should | 3
- FR-19.10 | The system shall let a company block a talent partner from presenting to it. | Must | 2
- FR-19.11 | The system shall keep every applicant facing service free of charge and let an applicant report a talent partner who asks them for payment. | Must | 2
- FR-19.12 | The system shall show a talent partner its placements, time to hire and outcomes by company. | Should | 3
- FR-20.1 | The system shall open a message thread on an application when it reaches UNDER_REVIEW. | Must | 2
- FR-20.2 | The system shall let the applicant and the company team read and post in the thread, and a presenting talent partner where the applicant has agreed. | Must | 2
- FR-20.3 | The system shall deliver a message within two seconds to participants who are online, and through a notification to those who are not. | Should | 2
- FR-20.4 | The system shall accept text messages up to two thousand characters, with links. | Must | 2
- FR-20.5 | The system shall make a thread read only thirty days after the application reaches a final status. | Must | 2
- FR-20.6 | The system shall let any participant report a message to the admin queue. | Must | 2
- FR-20.7 | The system shall let recruiters save message templates and send one message to several applicants on a posting. | Could | 3
- FR-21.1 | The system shall let an applicant mark their profile as open to opportunities, visible to verified companies only, starting switched off. | Must | 2
- FR-21.2 | The system shall let recruiters at verified companies search open profiles by skills, field of study, city, degree level and availability. | Must | 2
- FR-21.3 | The system shall show search results as profile summaries, revealing contact details once the applicant responds to an invitation. | Must | 2
- FR-21.4 | The system shall let a recruiter invite a discovered applicant to apply to a published posting, notifying the applicant in application and by email. | Must | 2
- FR-21.5 | The system shall allow each company up to twenty invitations a day. | Must | 2
- FR-21.6 | The system shall let an applicant decline an invitation and block a company from inviting them again. | Should | 2
- FR-21.7 | The system shall let recruiters keep a talent pool of past applicants who agreed to it, and invite them to later postings. | Should | 3
- FR-22.1 | The system shall create a placement for an internship application when it reaches OFFER_ACCEPTED, holding the start and end dates. | Must | 2
- FR-22.2 | The system shall move a placement through the lifecycle in Appendix A.2. | Must | 2
- FR-22.3 | The system shall let the company record an end of internship evaluation covering attendance, skills, conduct, an overall rating and comments. | Must | 2
- FR-22.4 | The system shall issue a PDF certificate for an evaluated placement, with a unique code and a QR code linking to a public verification page, stored under certificates/. | Must | 2
- FR-22.5 | The system shall show on the public verification page the intern's name, the company, the role, the dates and the issue date. | Must | 2
- FR-22.6 | The system shall let the intern give their university supervisor access to the evaluation. | Should | 2
- FR-22.7 | The system shall let the company revoke a certificate issued in error, after which the verification page shows it as revoked. | Should | 2
- FR-22.8 | The system shall attach a school's own evaluation form to the placement when the school provides one. | Could | 3
- FR-23.1 | The system shall let an applicant add portfolio items to their profile: projects with a title, description and link, code repositories, and certificates as a file or a link. | Should | 3
- FR-23.2 | The system shall show the portfolio to recruiters on the application and in discovery results. | Should | 3
- FR-23.3 | The system shall add each Offerline completion certificate to the intern's portfolio, marked as verified. | Could | 3
- FR-23.4 | The system shall let a recruiter report a portfolio item to the admin queue. | Should | 3
- FR-24.1 | The system shall present the interface in English or French, as each user chooses, remembering the choice. | Must | 2
- FR-24.2 | The system shall write notifications and email in the recipient's chosen language. | Must | 2
- FR-24.3 | The system shall let a recruiter add a second language version of a posting, shown to applicants who chose that language. | Could | 3
- UC-01: Applicant registers and signs in
- Requirements | FR-1.1, FR-1.2, FR-1.6
- UC-02: A person registers a company and awaits verification
- Requirements | FR-3.1, FR-3.3, FR-3.4, FR-3.6, FR-3.7, FR-9.1, FR-9.10, FR-16.1 to FR-16.5
- UC-03: A recruiter publishes a posting
- Requirements | FR-4.1, FR-4.2, FR-4.4, FR-4.5, FR-4.6, FR-18.9
- UC-04: Applicant submits an application
- Requirements | FR-5.1 to FR-5.9, FR-8.2, FR-8.3
- UC-05: A recruiter advances an application through the pipeline
- Requirements | FR-6.2, FR-6.4, FR-6.6, FR-6.8, FR-6.9, FR-7.5, FR-8.1
- UC-06: Applicant responds to an offer
- Requirements | FR-6.5, FR-6.6
- UC-07: An admin suspends a company
- Requirements | FR-3.5, FR-9.2, FR-9.4
- UC-08: A company team member reviews analytics
- Requirements | FR-10.1 to FR-10.5
- UC-09: An owner adds a member to the company team
- Requirements | FR-15.2 to FR-15.5
- UC-10: A recruiter ranks applications with match scores
- Requirements | FR-17.1 to FR-17.7, FR-18.1 to FR-18.7, FR-18.13
- UC-11: A talent partner presents a candidate
- Requirements | FR-5.16, FR-19.3 to FR-19.6, FR-19.10
- UC-12: An owner grants a talent partner a mandate
- Requirements | FR-19.7, FR-19.8
- UC-13: An applicant and a company exchange messages
- Requirements | FR-20.1 to FR-20.6
- UC-14: A recruiter finds an applicant and invites them to apply
- Requirements | FR-21.1 to FR-21.6
- UC-15: A company completes an internship and issues a certificate
- Requirements | FR-22.1 to FR-22.7
- UC-16: A recruiter reinstates a rejected application
- Requirements | FR-6.11 to FR-6.13
- Two fields on this table, companyId and opportunityType, are copied from the posting at submission time. This is a deliberate denormalisation. Without it, producing the account level analytics in FR-10.2 would need a read of the Jobs table for every application in the result set, which is exactly the kind of cost that is invisible during a demo and painful in production. The copied values are safe to duplicate because neither one ever changes for an existing posting.
- Fetch a user profile by identity | Users partition key userId | FR-2.1, UC-01
- Fetch a company by identifier | Companies partition key companyId | FR-3.1, FR-4.3
- List accounts awaiting verification | Companies VerificationStatusIndex | FR-9.1, FR-9.3
- Fetch a posting by identifier | Jobs partition key jobId | FR-4.7, UC-04
- List all postings of a given opportunity type | Jobs OpportunityTypeIndex | FR-4.11
- List all published postings, newest first | Jobs PostingStatusIndex | FR-4.7
- Filter or keyword match a posting listing | A filter expression applied to the PostingStatusIndex or OpportunityTypeIndex query | FR-4.11, FR-4.12
- List all postings belonging to an account | Jobs CompanyIndex | FR-4.8, FR-10.2
- Fetch a single application | Applications partition key applicationId | FR-6.7
- List every application submitted by an applicant | Applications ApplicantIndex | FR-6.7, UC-04
- List every application submitted to a posting | Applications JobIndex | FR-6.8, FR-10.1
- List a user notifications, newest first | Notifications partition key userId with sort key createdAt | FR-12.1, FR-12.2
- Aggregate applications across an account | Applications JobIndex per posting, using the denormalised companyId to avoid extra reads | FR-10.2, FR-10.5
- List every interview across an account within a date range | Applications CompanyInterviewIndex, ranged on nextInterviewAt | FR-13.8
- List a company's team, or a person's companies | Members partition key companyId, or UserMembershipIndex | FR-15.2, FR-1.9
- List talent partners awaiting verification | Partners PartnerVerificationIndex | FR-19.2, FR-9.10
- List a partner's roster, or the partners representing an applicant | Rosters partition key partnerId, or ApplicantRosterIndex | FR-19.3, FR-19.4
- List a company's mandates, or a partner's mandates | Mandates CompanyMandateIndex or PartnerMandateIndex | FR-19.7, FR-19.8
- Count a company's invitations today | Invitations CompanyInvitationIndex ranged on createdAt | FR-21.5
- List an applicant's invitations | Invitations ApplicantInvitationIndex | FR-21.4
- Read a message thread in order | Messages partition key applicationId with its sort key | FR-20.1
- Find a user's open connections | Connections UserConnectionIndex | FR-20.3
- Verify a certificate by its code | Placements CertificateCodeIndex | FR-22.5
- Fetch the analyses of a CV, application or posting | Analyses partition key subjectKey | FR-17.3, FR-18.1
- Search open profiles by skill and city | A skill and city index table maintained from Users, queried by key and filtered | FR-21.2
- The pair of Applicant and Job is unique across Applications, which is the constraint behind FR-5.3.
- Two design points apply across the whole surface. Ownership is always verified inside the handler even after the group check has passed at the gateway, because a group claim proves the caller is a recruiter but not that it is the right one. And identifiers in the path are always checked against the caller token rather than taken on trust, which is what FR-1.5 requires.
- Internal communication between components is asynchronous where it can be. Application submission writes to SQS and returns, and the processing function consumes from the queue on its own schedule. Notification publishing through SNS and SES is likewise decoupled from the request that triggered it, which is what makes FR-8.6 achievable.
- NFR-1.1 | Read endpoints such as listing postings or fetching a profile shall respond within a reasonable interactive time under normal MVP load. | Under 500 ms at the 95th percentile
- NFR-1.2 | Application submission shall acknowledge the applicant without waiting for downstream processing to complete. | Under 1 s at the 95th percentile
- NFR-1.3 | Presigned URL generation shall not be a perceptible delay in the upload flow. | Under 300 ms
- NFR-1.4 | DynamoDB shall use on demand billing so that unpredictable MVP traffic is absorbed without manual capacity planning. | Applies always
- NFR-1.5 | Application ingestion shall be decoupled from processing through SQS so that a burst of submissions does not cause requests to fail. | Applies always
- NFR-1.6 | Queued submissions shall be processed and reflected in the recruiter view without undue delay. | Within 60 s of submission
- NFR-1.7 | A CV parse and match score shall be available to the recruiter soon after submission. | Within 2 minutes of submission
- NFR-1.8 | A message shall reach participants who are online. | Within 2 s
- NFR-1.9 | A talent search shall return results at interactive speed. | Under 1 s for up to 10,000 open profiles
- NFR-2.1 | All non public API routes shall require a valid Cognito issued token, checked against group membership.
- NFR-2.2 | All document access shall be mediated through time limited presigned S3 URLs. No bucket contents shall be publicly listable or publicly readable.
- NFR-2.3 | Credentials used for document processing shall be stored in AWS Secrets Manager and never in source code, environment variables or the repository.
- NFR-2.4 | Every Lambda function shall be granted only the IAM permissions it actually uses, scoped to the specific tables, queues and bucket prefixes it touches.
- NFR-2.5 | Data shall be encrypted in transit through HTTPS and at rest using AWS managed encryption on S3 and DynamoDB.
- NFR-2.6 | Ownership shall be verified inside every handler that returns or modifies user owned data, independently of the group check performed at the gateway.
- NFR-2.7 | Application logs shall not contain document contents, full tokens or personal data beyond the identifiers needed for diagnosis.
- NFR-2.8 | Verification documents shall be readable only by admins and the company's owners, and deleted on the schedule in FR-16.9 and FR-16.10.
- NFR-2.9 | WebSocket connections shall be accepted only with a valid Cognito token, and a message shall be pushed only to participants of its thread.
- NFR-2.10 | Requests to foundation models shall pass through Bedrock Guardrails configured to filter personal data and harmful content.
- NFR-8.1 | The system shall collect explicit consent before collecting personal data, with no option pre-selected, and shall ask separately for discoverability, talent partner representation and AI scoring.
- NFR-8.2 | The system shall collect only the data each feature needs.
- NFR-8.3 | The system shall let a user download their data, correct it, delete their account, and object to profiling by opting out of AI scoring.
- NFR-8.4 | The system shall process production personal data outside Cameroon only once decision 8.5 is settled and any authorisation it requires has been obtained.
- NFR-8.5 | The system shall keep each kind of data for the period in the retention table below, and delete it afterwards.
- NFR-8.6 | The project shall keep a breach response procedure that notifies the regulator and affected users.
- NFR-8.7 | The project shall keep a record of each processing activity, its purpose and its legal basis.
- NFR-9.1 | AI output shall be advisory. Every decision about an application, a company or a talent partner shall be made by a person.
- NFR-9.2 | Before each AI feature is released, it shall be tested for bias across English and French CVs, Cameroonian names and different kinds of school, with the results recorded.
- NFR-9.3 | Every score shall be explained by reasons tied to fields of the posting.
- NFR-9.4 | The model and prompt version behind every result shall be recorded, so a result can be explained later.
- NFR-9.5 | Data sent to a foundation model shall be used only to produce the response to that request.
- NFR-9.6 | When the AI service is unavailable, every workflow shall continue with results shown as pending.
- Status | Decided in version 2.0. Text documents are parsed with a library and scanned ones with Textract, as FR-17.1 and FR-17.2 state.
- Time in stage analytics are computed on read from statusHistory for the MVP, as stated in FR-10.4. If this becomes costly, a dedicated analytics events table populated through a DynamoDB stream could precompute the figures.
- Trigger to revisit | If an analytics response exceeds the NFR-1.1 target, or if a single company exceeds roughly a thousand applications.
- Recommendation | Build the REST routes first, so messaging works with notifications alone, and add the WebSocket API to meet the two second delivery target in FR-20.3.
- FR-18.x AI assistance | Unit test, integration test and the NFR-9.2 bias test | Scores with reasons tied to posting fields, an opted out applicant left unscored, no status change by the AI, a flagged posting held, and every result carrying model and prompt versions.
- This is the authoritative state model referenced by FR-6.6. It becomes the state machine diagram listed in Appendix D.
- Reinstatement is the one way out of REJECTED, and it sits outside this table on purpose. It is a separate operation, available to a recruiter, which returns the application to the stage it had reached before the rejection, UNDER_REVIEW at the earliest, and appends to the history without removing the rejection. FR-6.11 to FR-6.13 state it.
- 3.1 Authentication | UC-01 | persistence_stack.py, application_stack.py | auth_service, identity_service
- 3.2 Applicant profile | UC-01, UC-04 | persistence_stack.py, application_stack.py | auth_service
- 3.3 Company management | UC-02, UC-07 | persistence_stack.py, application_stack.py | company_service
- 3.4 Posting management | UC-03 | persistence_stack.py, application_stack.py | jobs_service
- 3.5 Application submission | UC-04 | application_stack.py, persistence_stack.py | application_service
- 3.6 Status tracking | UC-05, UC-06, UC-16 | persistence_stack.py, application_stack.py | application_service
- 3.7 Document storage | UC-04, UC-05 | persistence_stack.py | auth_service, application_service
- 3.8 Notifications | UC-04, UC-05 | application_stack.py | notification_service, processor_service
- 3.9 Admin moderation | UC-02, UC-07 | application_stack.py | company_service
- 3.10 Analytics | UC-08 | application_stack.py | jobs_service
- 3.13 Interview scheduling | UC-05 | application_stack.py | application_service, notification_service
- 3.14 Bulk actions and export | UC-08 | application_stack.py | jobs_service
- 3.15 Company teams | UC-09 | persistence_stack.py, application_stack.py | company_service, auth_service
- 3.16 Verification documents, FR-16.1 to FR-16.3 | UC-02 | persistence_stack.py, application_stack.py | company_service
- 3.17 CV parsing | UC-10 | ai_stack.py | ai_service
- 3.18 AI assistance | UC-03, UC-10 | ai_stack.py, application_stack.py | ai_service, jobs_service
- 3.19 Talent partners | UC-11, UC-12 | persistence_stack.py, application_stack.py | partner_service, application_service
- 3.20 Messaging | UC-13 | persistence_stack.py, application_stack.py | messaging_service
- 3.21 Discovery and invitations | UC-14 | persistence_stack.py, application_stack.py | jobs_service, application_service
- 3.22 Completion and certificates | UC-15 | persistence_stack.py, application_stack.py | placement_service
- 3.23 Portfolio | UC-01 | persistence_stack.py, application_stack.py | auth_service
- Activity diagram | The company verification flow from registration through admin decision to first published posting. | UC-02 and UC-03

# Offerline Software Requirements Specifications

This file combines the complete text extracted from the two governing Word documents.

# Job and Internship Tracker SRS, Version 1.5

SOFTWARE REQUIREMENTS SPECIFICATION
Job and Internship Application Tracker
A Serverless AWS Platform for Job and Internship Applications

| Field | Value |
| --- | --- |
| Document version | 1.5 (supersedes 1.4) |
| Prepared by | Chike |
| Date issued | 14 September 2026 |
| Status | Draft for review |
| Project phase | Week 1 of a 4 week MVP window |
| Related artefacts | CLAUDE.md sync file, AWS CDK repository job-internship-tracker, UML diagram set (planned) |

# Revision History

| Version | Date | Author | Summary of change |
| --- | --- | --- | --- |
| 0.9 | 12 Sep 2026 | Chike | Initial architecture notes carried over from the planning sessions. |
| 1.0 | 14 Sep 2026 | Chike | First structured SRS covering scope, functional requirements, data model and architecture. |
| 1.1 | 14 Sep 2026 | Chike | Added use cases, REST interface specification, data access patterns, measurable non functional targets, validation and error handling rules, verification approach, traceability matrix and the planned UML diagram set. Open items were given owners and decision dates. |
| 1.2 | 14 Sep 2026 | Chike | Removed product line branding. The system is now specified as a standalone product and Section 2.1 was rewritten accordingly. No functional requirement changed. |
| 1.3 | 22 Sep 2026 | Chike | Merged the Recruiter and Company entities so that a recruiter account is the company itself. Replaced the single profile CV with a CV library and made stored documents immutable. Moved the school authorisation letter to per application. |
| 1.4 | 29 Sep 2026 | Chike | Widened admin capability to cover creating a company account directly and viewing platform level counts, and made every moderation decision append to a history. Recorded the group assignment trigger on the user pool and the per company subscription behind the recruiter alert topic. Corrected the Lambda service names in the traceability matrix to the services as built. |
| 1.5 | 29 Sep 2026 | Chike | Added the company interview calendar, served by a sparse global secondary index on the Applications table so that a company view does not have to walk every posting. |

# Table of Contents

# 1. Introduction

## 1.1 Purpose

This Software Requirements Specification defines what the Job and Internship Application Tracker must do, how it must behave, and the constraints it must respect. The platform allows applicants to discover and apply to job and internship opportunities, allows recruiters to publish and manage postings on behalf of a company, and allows administrators to moderate the platform and keep it trustworthy.
The document has two jobs. First, it is the agreement between the developer and the project supervisors on what is being built, so that the finished system can be checked against something written down rather than against memory. Second, it is the reference a future maintainer will read when they need to understand why the system was shaped the way it was, not just how it works today. For that reason, several sections carry a short explanation of the reasoning behind a decision alongside the requirement itself.

## 1.2 Scope

The system is a cloud native, serverless web application built entirely on Amazon Web Services using the AWS Cloud Development Kit in Python. It supports three categories of opportunity, namely full time jobs, professional internships and academic internships, under one unified applicant account model.
The delivered MVP covers account creation and authentication including federated Google sign in, applicant profile management, company registration and verification, recruiter posting management, dynamic application forms driven by the type of opportunity, document upload and storage, application status tracking with full history, email and event driven notifications, administrative moderation, and recruiter facing analytics.
Three areas are deliberately left out of the MVP and are recorded in Section 9 so that they read as considered deferrals rather than oversights. These are abuse and rate limiting protection beyond the default behaviour of API Gateway, a dedicated search engine for postings, and an in application notification centre.

## 1.3 Intended Audience and Reading Guide

Different readers need different parts of this document, so the following routes are suggested.

| Reader | Suggested reading order |
| --- | --- |
| Project supervisor or assessor | Sections 1, 2, 3 and 10. Section 10 shows how each requirement will be demonstrated. |
| Developer implementing the system | Sections 3, 4, 5 and 7, then Appendix C for traceability back to the feature areas. |
| Future maintainer | Sections 2.5, 4, 7 and 8. Section 8 records decisions that were still open at the time of writing. |
| Reviewer of the data design | Sections 4.1 to 4.6 and Appendix A. |

## 1.4 Definitions, Acronyms and Abbreviations

| Term | Definition |
| --- | --- |
| MVP | Minimum Viable Product. The reduced scope first deliverable of the system. |
| SRS | Software Requirements Specification, meaning this document. |
| CDK | AWS Cloud Development Kit. The infrastructure as code framework used here in Python. |
| Lambda | AWS Lambda. A serverless compute function that runs on demand without a managed server. |
| GSI | Global Secondary Index. A DynamoDB index that supports a query pattern the table partition key cannot serve. |
| DLQ | Dead Letter Queue. A queue that captures messages which repeatedly fail processing so they can be inspected instead of lost. |
| IdP | Identity Provider. In this system, Google, federated through Cognito. |
| JWT | JSON Web Token. The signed token Cognito issues at sign in and which API Gateway validates on every protected request. |
| Presigned URL | A time limited URL generated by S3 that grants temporary upload or download access without exposing any AWS credentials to the browser. |
| Applicant | Any user applying to a posting, whether that posting is a job or an internship. |
| Recruiter | A verified company account that creates and manages its own postings. The account represents the organisation rather than an individual member of staff. |
| Admin | A platform operator who verifies companies and moderates content. |
| Opportunity | A single job or internship posting, classified by its opportunityType. |
| Work modality | Whether an opportunity is carried out onsite, remotely, or in a hybrid arrangement. |
| Status history | The ordered list of every status an application has passed through, each entry stamped with who changed it and when. |
| CV | The applicant's curriculum vitae, also called a resume. The system treats these as one document type rather than two. |

## 1.5 References

AWS Cloud Development Kit (Python) developer documentation.
Service documentation for Amazon Cognito, DynamoDB, S3, SQS, SNS, SES, API Gateway and AWS Secrets Manager.
IEEE 830 style structure for software requirements specifications, used here as the organising template.
Prior architecture discussion and design iteration conducted during project planning, carried forward into this document.
Project synchronisation file CLAUDE.md held in the repository root, which records the current phase and active task.

## 1.6 Document Overview

Section 2 describes the system at a high level and the people who use it. Section 3 states the functional requirements grouped by feature area, each introduced by a short explanation of the thinking behind it, and closes with the use cases that will become the use case diagram. Section 4 specifies the data model and the query patterns it has to serve. Section 5 defines the external interfaces including the full REST surface. Section 6 states the non functional requirements with measurable targets wherever a target can reasonably be set at this stage. Section 7 describes the target AWS architecture and the main runtime flows. Section 8 lists decisions that are still open. Section 9 lists work deferred past the MVP. Section 10 explains how the requirements will be verified. The appendices hold the state model, the document matrix, the traceability matrix, the planned UML diagram set and the timeline snapshot.

# 2. Overall Description

## 2.1 Product Perspective

The Job and Internship Application Tracker is a standalone, greenfield system. It does not replace an existing application, it does not depend on any other system being present in order to work, and there is no legacy data to migrate into it.
It is worth naming what the platform is actually competing against, because several requirements look like polish until you do. Without a system like this, job and internship applications are handled through some mixture of email, spreadsheets and paper. Email loses the record of what happened to an application, which is why statusHistory in Section 3.6 is a requirement and not an optional extra. A spreadsheet held by one recruiter becomes unreachable the moment that person is unavailable, which is why company access in Section 3.3 is shared rather than personal. And an applicant has no way of telling whether a posting came from a real organisation, which is why company verification in Section 3.3 is a gate rather than a badge.
The system is self contained. It owns its own identity provider configuration, its own data stores and its own deployment pipeline, and it is deployed into a single AWS account. Nothing in the design would prevent it from later sharing a Cognito user pool with a separate application, but no such integration is assumed anywhere in this document.

## 2.2 Product Functions

At a high level the system provides the following.
Account creation and sign in, including federated Google sign in.
A single unified applicant profile, holding several labelled CVs so that one can be tailored to each application.
Company registration as a recruiter account, with administrative verification required before any posting can be published.
Creation and lifecycle management of job and internship postings, including deadlines and automatic expiry.
Application forms whose required fields and attachments are driven by the type of opportunity rather than by anything chosen at sign up.
Application submission, document upload through presigned URLs, and status tracking with a complete history.
Automated email to applicants and event driven alerts to recruiters.
An in application notification centre, interview scheduling with calendar invitations, and bulk status changes and CSV export for recruiters.
Administrative review and moderation of companies and postings.
Recruiter facing analytics at both the posting level and the company level.

## 2.3 User Classes and Characteristics

The system recognises exactly three user classes. Keeping the number small is deliberate. Every additional role would need its own authorisation rules, its own screens and its own test cases, and none of the behaviour the platform needs actually requires a fourth.

| User class | Description and characteristics |
| --- | --- |
| Applicant | Any individual seeking a full time job, a professional internship or an academic internship. Maintains one profile and one CV regardless of what they apply to, and supplies extra academic documents only when a specific posting requires them. Expected to be the largest group by far and the least technically experienced, so the interface must be forgiving. |
| Recruiter | A company account rather than a person. The organisation registers once, and that account owns every posting and every application made to it. Because the account is the company, nothing is lost when a member of staff leaves or is unavailable. |
| Admin | A platform operator responsible for verifying companies, moderating postings, and keeping the platform trustworthy. Small in number and trusted, so the admin interface can favour completeness over polish. |

A company account and a personal applicant account are separate things. Somebody who manages a recruiter account may hold their own applicant account for their own job search, and the two never interfere with one another.

## 2.4 Operating Environment

The system runs entirely on AWS. The frontend is a web application hosted on AWS Amplify, connected to GitHub for continuous integration and deployment, and is expected to work on current versions of Chrome, Firefox, Safari and Edge on both desktop and mobile browsers. All backend logic executes as AWS Lambda functions written in Python 3.12, sitting behind an API Gateway REST API and secured by Cognito. No native mobile application is in scope, and no server is provisioned, patched or maintained by the project.

## 2.5 Design and Implementation Constraints

The following constraints are fixed for this project. They are recorded here because several of them close off options a reader might otherwise expect to see taken.

| Constraint | Reason it applies |
| --- | --- |
| Infrastructure is defined exclusively in AWS CDK using Python, not TypeScript. | The Lambda handlers are already Python, so keeping one language across application code and infrastructure avoids a second toolchain and a second set of conventions. |
| Lambda functions are grouped by business domain rather than one function per endpoint. | A function per endpoint would produce dozens of tiny deployables to version and monitor. Domain grouping keeps the repository navigable within a four week build. |
| Each core entity has its own DynamoDB table. A single table design is not used. | Single table design is efficient but demands a level of access pattern certainty that does not exist this early. Separate tables are easier to reason about, easier to review, and easier to correct if an access pattern is discovered late. |
| Amplify Hosting is connected to the frontend manually through the AWS Console and must not be provisioned through CDK. | The hosting connection is a one time action tied to a GitHub authorisation, and putting it in CDK would make every stack deployment depend on that external authorisation staying valid. |
| The MVP must be delivered inside a four week implementation window. | This is the governing constraint behind most of the deferrals in Section 9 and most of the simplifications in Section 8. |
| DynamoDB tables use on demand billing. | MVP traffic is unpredictable and low, so provisioned capacity would need constant guessing and would either waste money or throttle. |

## 2.6 Assumptions and Dependencies

Google OAuth client credentials exist and federation through Cognito is correctly configured. If this is not available, email and password sign in still works, but requirement FR-1.1 is only partly satisfied.
Amazon SES starts in sandbox mode, which restricts sending to verified addresses. Development and demonstration must therefore use addresses verified in the SES console, and a production access request must be raised before any real applicant traffic is accepted.
Document parsing for the MVP uses internally managed credentials held in Secrets Manager. Section 8.1 records an alternative that is still under consideration.
The four week window assumes one developer working on the system, with no parallel contributor.
AWS service quotas at the account level are sufficient for MVP load and no limit increase is required.

## 2.7 Stakeholder Concerns

It is worth stating plainly what each group actually worries about, because several requirements exist only because of these concerns rather than because of any technical necessity.

| Stakeholder | Primary concern | Requirement that answers it |
| --- | --- | --- |
| Applicant | Not knowing whether a company is real, and not knowing what happened to an application after submitting it. | FR-3.4, FR-4.3, FR-6.2, FR-8.1 |
| Applicant | Being asked for documents that have nothing to do with the position being applied for. | FR-5.1, FR-5.2 |
| Recruiter | Postings and pipeline tied to one member of staff who may leave or be unavailable. | FR-3.1, FR-3.2, FR-10.2 |
| Recruiter | Missing a new application because no one was watching the dashboard. | FR-8.2 |
| Admin | Unverified or abusive companies reaching applicants. | FR-3.3, FR-3.5, FR-4.6, FR-9.1, FR-9.2 |
| Supervisor | Being able to check that the delivered system matches what was specified. | Section 10 and Appendix C |

# 3. System Features and Functional Requirements

Each feature area below opens with a short explanation of the reasoning, then states the requirements. Requirements are numbered FR-x.y and carry a priority. Must means the MVP is not complete without it. Should means it is planned for the MVP but could be traded away if the four week window comes under pressure. Could means it is genuinely optional.

## 3.1 Authentication and Account Management

Sign in is handled by Cognito. Google is offered as a federated identity provider to applicants, since a Google identity belongs to a person rather than to an organisation. Companies and admins sign in with email and password.
An individual who signs up becomes an Applicant. A company that signs up becomes a Recruiter account but lands in PENDING_VERIFICATION, so registration is itself the verification request and nothing can be published until an admin approves it. Group membership travels inside the Cognito issued token, so authorisation is checked at the API Gateway boundary before any Lambda function runs.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1.1 | The system shall allow registration and sign in using an email and password pair, and shall additionally offer federated Google sign in to applicants. | Must |
| FR-1.2 | The system shall place a self registering individual in the Applicant group and a self registering company in the Recruiter group. | Must |
| FR-1.3 | The system shall provision Admin accounts manually, and shall not offer Admin as a self service sign up option. | Must |
| FR-1.4 | The system shall protect all non public REST routes using Cognito authorisation, scoped by group membership. | Must |
| FR-1.5 | The system shall place the authenticated user identifier and group claims in the request context available to Lambda, so that handlers never trust a user identifier supplied in the request body. | Must |
| FR-1.6 | The system shall create the corresponding Users or Companies record the first time an account reaches the API, including applicants arriving through Google federation. | Must |
| FR-1.7 | The system shall allow a user to sign out, invalidating the session held by the client. | Should |

## 3.2 Applicant Profile Management

An applicant keeps one profile no matter what kind of opportunity they pursue. Academic details such as university, field of study and degree level sit on the profile as optional fields and are only enforced as required at the moment the applicant applies to a posting that actually needs them. This is the difference between asking a working professional for their transcript because of a checkbox they ticked at sign up, and never asking them at all because nothing they applied to required it.
The CV is attached per application. An applicant trained in electrical engineering who also builds websites needs a different CV for each of those, so every application asks for one, with uploading a new file as the primary action and earlier uploads offered alongside as a shortcut.
Because every upload is stored as a new object, the system already holds every CV an applicant has uploaded. The reuse list is that history shown back to them, newest first, with whatever label they chose at upload time. There is no version chain and no version number. A new key is written, and the application records the key it was given.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-2.1 | The system shall maintain a single applicant profile per user containing contact information, a profile picture, skills and optionally a transcript. | Must |
| FR-2.2 | The system shall allow an applicant to optionally store academic information, specifically school name, field of study and degree level, on their profile. | Must |
| FR-2.3 | The system shall allow one applicant account to apply to any combination of full time, professional internship and academic internship postings without creating an additional account. | Must |
| FR-2.4 | The system shall attach a CV to each application individually, so that it can be written for the posting being applied to. | Must |
| FR-2.5 | The system shall pre fill an application form with the data already held on the applicant profile, leaving the applicant to supply only what is missing for that posting. | Should |
| FR-2.6 | The system shall store every upload as a new object, so that documents already attached to a submitted application remain as they were submitted. | Must |
| FR-2.7 | The system shall retain every CV an applicant uploads, with an optional label defaulting to the file name, and shall offer the ten most recent for reuse on later applications. | Must |

## 3.3 Company Management

A recruiter account is the company. Postings, applications and analytics all belong to the organisation, so verification happens once per company and a company keeps its postings and pipeline regardless of which member of staff is handling them.
A newly registered company starts as pending. Its owners and recruiters can prepare draft postings while an administrator reviews its evidence. A posting cannot reach applicants until the company is verified. This is the single strongest trust mechanism in the platform and the reason an applicant can treat a listing as meaningful.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-3.1 | The system shall register each recruiter account as a company, holding its name, contact email, HTTPS website URL, office address and Google Maps URL. | Must |
| FR-3.2 | The system shall treat the recruiter account as the owner of every posting it creates and of every application made to those postings. | Must |
| FR-3.3 | The system shall place a newly registered recruiter account into a PENDING_VERIFICATION status. | Must |
| FR-3.4 | The system shall require admin approval of a company before any posting created under that company can be published to applicants. | Must |
| FR-3.5 | The system shall allow an admin to suspend a previously verified account, which shall immediately unpublish that account active postings. | Must |
| FR-3.6 | The system shall validate that a submitted company website URL is a well formed HTTPS URL before accepting it. | Must |
| FR-3.7 | The system shall notify the account by email when its verification request is approved or rejected. | Should |
| FR-3.8 | The system shall allow a verified account to update its own details, returning it to PENDING_VERIFICATION only if the company name or website URL changes. | Could |

## 3.4 Job and Internship Posting Management

Every posting carries an opportunityType. That single field drives what an applicant sees on the listing and what documents they are asked for at application time, so it is the hinge the rest of the application flow turns on. Postings also carry a work modality and a lifecycle status, and optionally a deadline after which they close themselves.
Showing the company website and Google Maps link next to any onsite or hybrid posting serves two separate needs at once. It lets an applicant judge whether the company is legitimate, and it lets them judge whether the commute is realistic before they spend an hour on an application.
A posting carries a set of optional typed fields, salary range among them, so that applicants can filter on them. Anything the standard fields do not cover is added by the recruiter as free label and value pairs, which are displayed with the posting but are not filterable, since the system cannot index keys it does not know in advance.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-4.1 | The system shall allow a recruiter or owner to create a draft posting classified as FULL_TIME_JOB, PROFESSIONAL_INTERNSHIP or ACADEMIC_INTERNSHIP. | Must |
| FR-4.2 | The system shall require each posting to specify a workModality of ONSITE, HYBRID or REMOTE. | Must |
| FR-4.3 | The system shall display the owning company verified website URL and Google Maps URL alongside any posting marked ONSITE or HYBRID. | Must |
| FR-4.4 | The system shall support a posting lifecycle of DRAFT, PUBLISHED, CLOSED and EXPIRED. | Must |
| FR-4.5 | The system shall allow a posting to specify an applicationDeadline and shall automatically transition the posting to EXPIRED once that deadline has passed. | Must |
| FR-4.6 | The system shall prevent a posting from reaching PUBLISHED status while its owning company is not in VERIFIED status. | Must |
| FR-4.7 | The system shall list PUBLISHED postings to applicants and shall exclude DRAFT, CLOSED and EXPIRED postings from that listing. | Must |
| FR-4.8 | The system shall allow the owning recruiter account to edit or close any of its postings. | Must |
| FR-4.9 | The system shall reject any attempt by one recruiter account to edit a posting owned by another. | Must |
| FR-4.10 | The system shall continue to allow access to an EXPIRED posting for applicants who already applied to it, so their application record remains meaningful. | Should |
| FR-4.11 | The system shall allow applicants to filter the posting listing by opportunity type, work modality, city, experience level and salary range, in any combination. | Must |
| FR-4.12 | The system shall allow applicants to search the posting listing by keyword, matched against the posting title and the owning company name. | Must |
| FR-4.13 | The system shall allow a posting to carry optional details including a salary range with currency and period, whether the salary is disclosed, city and country, experience level, number of openings, start date and required skills. | Must |
| FR-4.14 | The system shall allow a recruiter to add further label and value pairs to a posting for details the standard fields do not cover, displayed alongside the posting. | Should |
| FR-4.15 | The system shall offer a default set of document requirements when an opportunity type is chosen, and shall allow the recruiter to add, remove or rename them and to mark each as required or optional. | Must |

## 3.5 Application Submission and Document Requirements

Required documents are decided by the posting, never by anything the applicant selected when they created their account. Choosing an opportunity type pre fills a sensible default set, shown below, which the recruiter then adjusts. A posting may drop a document it does not need or add one nobody anticipated, and validation follows whatever that posting ends up asking for.

| Opportunity type | Target audience | Default document set, adjustable by the recruiter |
| --- | --- | --- |
| FULL_TIME_JOB | General job seekers and working professionals | CV, cover letter, work experience, portfolio links (optional) |
| PROFESSIONAL_INTERNSHIP | Students, recent graduates and career changers | CV, cover letter, availability window such as three to six months |
| ACADEMIC_INTERNSHIP | Students currently enrolled at a university or college | CV, university name, field of study, academic level, transcript, school authorisation letter |

Files never pass through Lambda. The browser asks the API for a presigned URL, uploads straight to S3 with it, and sends only the resulting object key back with the application. This avoids the Lambda payload limit entirely, keeps function duration short, and means a large transcript upload costs nothing in compute time.
Documents divide into two kinds. A transcript describes the applicant and sits on the profile, reused as it is. Everything else is written for one specific posting: the CV, the cover letter, any authorisation letter, the availability window and portfolio links. An authorisation letter in particular names the host company, which is why it could never sit on the profile.
An application stays editable while it is in SUBMITTED. Because FR-5.3 forbids a second application to the same posting, an applicant who spots a mistake has no other route, so an edit window is a necessity rather than a convenience. Editing covers the attached documents and the free text. It never covers which posting the application targets, since that would be a different application altogether.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-5.1 | The system shall render the application form required fields and attachments from the documentRequirements set on the target posting. | Must |
| FR-5.2 | The system shall reject an application submission that omits any document the target posting marks as required. | Must |
| FR-5.3 | The system shall prevent an applicant from submitting more than one application to the same posting. | Must |
| FR-5.4 | The system shall upload all applicant documents to S3 using presigned URLs, without routing file contents through Lambda. | Must |
| FR-5.5 | The system shall issue presigned upload URLs that expire within fifteen minutes of being generated. | Must |
| FR-5.6 | The system shall reject an application to a posting that is not in PUBLISHED status. | Must |
| FR-5.7 | The system shall reject an application submitted after the posting applicationDeadline has passed. | Must |
| FR-5.8 | The system shall restrict uploaded documents to PDF, DOC, DOCX for documents and JPEG or PNG for images, and shall reject files above ten megabytes. | Should |
| FR-5.9 | The system shall place every accepted submission on an SQS queue for processing, returning acknowledgement to the applicant without waiting for that processing to finish. | Must |
| FR-5.10 | The system shall ask for a CV on every application, allowing the applicant to upload a new file or reuse an earlier one. | Must |
| FR-5.11 | The system shall collect the cover letter and any authorisation letter with each application rather than from the profile, since both are written for a specific posting. | Must |
| FR-5.12 | The system shall record on each application the exact document keys submitted with it, so that a recruiter always reviews the documents as they were submitted. | Must |
| FR-5.13 | The system shall allow an applicant to change the documents and free text on their own application while it remains in SUBMITTED status. | Must |
| FR-5.14 | The system shall refuse any change to an application from UNDER_REVIEW onward, and shall state the reason for the refusal. | Must |
| FR-5.15 | The system shall record the time of the most recent edit on an application and display it to the recruiter reviewing it. | Should |

## 3.6 Application Review and Status Tracking

Applications move through a pipeline that is longer than a simple approved or rejected pair, because the gap between a recruiter deciding to interview someone and a candidate accepting an offer is where most of the real activity happens. Every status change is appended to a history rather than overwriting the previous value, which means both sides can see what happened and when, and it also gives the analytics in Section 3.10 something real to compute from.
The transition from SUBMITTED to UNDER_REVIEW happens automatically the first time a recruiter opens the application. This fixes the point at which the application is frozen, so an applicant cannot change a document while a recruiter is reading it, and it makes the status meaningful: UNDER_REVIEW means somebody has looked. Stored objects and the application itself are separate matters. Objects are always written once, while the application remains editable until it is frozen.

| Status | Meaning |
| --- | --- |
| SUBMITTED | The application has been received and queued for review. |
| UNDER_REVIEW | A recruiter is actively evaluating the application. |
| INTERVIEW_SCHEDULED | An interview has been arranged with the applicant. |
| OFFER_EXTENDED | The recruiter has decided to hire and has formally made an offer. The applicant response is awaited. |
| OFFER_ACCEPTED | The applicant has accepted the offer. This is a final state. |
| OFFER_DECLINED | The applicant has declined the offer. This is a final state. |
| REJECTED | The recruiter has declined to move the applicant forward. This is a final state. |
| WITHDRAWN | The applicant has withdrawn their own application. This is a final state. |

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-6.1 | The system shall support the status values SUBMITTED, UNDER_REVIEW, INTERVIEW_SCHEDULED, OFFER_EXTENDED, OFFER_ACCEPTED, OFFER_DECLINED, REJECTED and WITHDRAWN for every application. | Must |
| FR-6.2 | The system shall record every status change as an entry in a statusHistory list capturing the new status, the actor who made the change, an optional note and a timestamp. | Must |
| FR-6.3 | The system shall allow an applicant to withdraw their own application at any point before it reaches a final status. | Must |
| FR-6.4 | The system shall allow a recruiter account to transition an application through UNDER_REVIEW, INTERVIEW_SCHEDULED, OFFER_EXTENDED and REJECTED. | Must |
| FR-6.5 | The system shall allow only the applicant who owns an application to move it to OFFER_ACCEPTED or OFFER_DECLINED, and only from OFFER_EXTENDED. | Must |
| FR-6.6 | The system shall reject any status transition that is not permitted by the state model in Appendix A. | Must |
| FR-6.10 | The system shall transition an application from SUBMITTED to UNDER_REVIEW automatically the first time a recruiter opens its detail view. | Must |
| FR-6.7 | The system shall allow an applicant to view all of their own applications and the current status of each. | Must |
| FR-6.8 | The system shall allow a recruiter account to view all applications submitted to its own postings. | Must |
| FR-6.9 | The system shall prevent a recruiter account from viewing applications submitted to a posting it does not own. | Must |

## 3.7 Document Storage

All documents live in one private S3 bucket, separated by key prefix rather than by bucket. One bucket keeps the permission model small enough to reason about, and prefixes still give a clean separation for lifecycle rules later.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-7.1 | The system shall store all applicant and company documents in a single private S3 bucket organised by prefix, for example cvs/, transcripts/ and authorization-letters/. | Must |
| FR-7.2 | The system shall grant document access only through time limited presigned URLs. | Must |
| FR-7.3 | The system shall block all public access on the document bucket and shall enable server side encryption at rest. | Must |
| FR-7.5 | The system shall issue a download presigned URL only to an actor entitled to that document, meaning the owning applicant, a recruiter at the owning company, or an admin. | Must |

## 3.8 Notifications

Two channels are used and they serve different audiences. Applicants get email through SES because they are not sitting in the dashboard waiting. Recruiters get SNS alerts because they need to know a new application landed without polling. Submissions are buffered through SQS so that a burst of applications, which is exactly what happens on the last day before a deadline, does not cause requests to fail.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-8.1 | The system shall send an email notification through Amazon SES to an applicant on every status change to their application. | Must |
| FR-8.2 | The system shall send an alert through Amazon SNS to the recruiter account that owns the posting when a new application is submitted to it. | Must |
| FR-8.3 | The system shall buffer incoming application submissions through an SQS queue with an attached dead letter queue for failed processing. | Must |
| FR-8.4 | The system shall retry a failed submission message up to three times before moving it to the dead letter queue. | Must |
| FR-8.5 | The system shall include the posting title, the company name and the new status in every applicant notification email. | Should |
| FR-8.6 | The system shall not fail an application submission because a notification could not be delivered. | Must |

## 3.9 Admin Moderation

Administrative capability covers three things. The admin verifies companies so that an applicant can treat a listing as meaningful, onboards a company directly when that company is not going to register itself, and removes content that should not be on the platform. Hiring decisions belong to the recruiter.
Creating a company means creating an account, because a recruiter account and a company are the same record and that record is keyed on the account identifier. The admin supplies the company details, the platform creates the account and sends the contact address a temporary password, and the account arrives already verified unless the admin chooses to send it through the queue instead. Admin accounts themselves are still provisioned by hand under FR-1.3, and nothing in this section can create one.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-9.1 | The system shall allow an admin to review and either approve or reject a pending company verification request. | Must |
| FR-9.2 | The system shall allow an admin to suspend a company or an individual posting found to violate platform policy. | Must |
| FR-9.3 | The system shall allow an admin to list all companies filtered by verification status. | Must |
| FR-9.4 | The system shall record the admin who performed a verification or suspension action, together with a timestamp. | Should |
| FR-9.5 | The system shall allow an admin to view platform level counts of users, companies, postings and applications, which may be approximate. | Could |
| FR-9.6 | The system shall allow an admin to create a recruiter account on behalf of a company, recording the admin who created it and sending the contact address a temporary password. | Should |
| FR-9.7 | The system shall allow an admin creating a company to mark it verified at the point of creation or to place it in the verification queue. | Should |
| FR-9.8 | The system shall append every verification and suspension decision to a history on the company rather than replacing the previous decision. | Should |
| FR-9.9 | The system shall not allow any account to be placed in the Admin group through the API. | Must |

## 3.10 Recruiter Side Analytics

Analytics exist at two levels because a company cares about two different questions. A single posting funnel answers whether this particular advert is working. The account level view answers whether hiring overall is going well, across every posting the company has published.
Everything here is derived from statusHistory. No separate analytics store is introduced for the MVP, and Section 8.3 records the point at which that choice would need revisiting.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-10.1 | The system shall display, for a single posting, a count of applicants at each status in the pipeline, presented as a funnel. | Must |
| FR-10.2 | The system shall display at account level aggregate figures across all of that account postings, including total applicants over a period, offer acceptance rate and distribution of applicants by opportunityType. | Must |
| FR-10.3 | The system shall compute an applicant to offer ratio per posting, to help a company identify postings attracting a poor match of candidates. | Should |
| FR-10.4 | The system shall derive time in stage and funnel figures from the statusHistory recorded on each application, computed on read for the MVP. | Must |
| FR-10.5 | The system shall scope every analytics view to the postings owned by the requesting recruiter account. | Must |

## 3.11 Validation and Error Handling

This section is separated out because validation rules that live only inside handler code tend to drift apart from one another. Stating them once means the behaviour is consistent across every endpoint.

| Condition | System response | HTTP status |
| --- | --- | --- |
| Request carries no token or an expired token | Reject at the API Gateway authorizer before any handler runs | 401 |
| Token is valid but the group is not permitted for that route | Reject with a message that does not reveal whether the target resource exists | 403 |
| Required field missing or malformed | Return a list naming every field that failed, not only the first one | 400 |
| Required document missing for that posting | Return the full list of documents that posting requires | 400 |
| Duplicate application to the same posting | Reject and point the applicant at their existing application | 409 |
| Posting is not PUBLISHED or the deadline has passed | Reject and state which of the two conditions applied | 409 |
| Status transition not allowed by the state model | Reject and state the current status and the transitions available from it | 409 |
| Edit attempted on an application that is no longer in SUBMITTED | Reject and state that the application is already under review | 409 |
| Requested resource does not exist | Return a not found response with no further detail | 404 |
| Downstream AWS service failure | Log the full error internally, return a generic message to the client, and never expose a stack trace | 500 |

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-11.1 | The system shall validate every request payload against the expected schema before performing any write. | Must |
| FR-11.2 | The system shall return error responses in a single consistent JSON shape carrying a machine readable code and a human readable message. | Must |
| FR-11.3 | The system shall never expose internal identifiers, stack traces or AWS resource names in an error returned to a client. | Must |
| FR-11.4 | The system shall log every rejected request with enough context to diagnose it, without logging the contents of uploaded documents. | Must |

## 3.12 In Application Notification Centre

Email and SNS alone leave gaps. SES begins in sandbox mode, applicant mail routes to spam often enough to matter, and neither channel gives a user a place to look back at what they have already been told. A notification record written alongside every email closes all three.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-12.1 | The system shall record an in application notification for every event that concerns a user, including application status changes, new applications to their postings, verification outcomes and interview invitations. | Must |
| FR-12.2 | The system shall display an unread count and allow a user to mark one notification, or all of them, as read. | Must |
| FR-12.3 | The system shall write notifications independently of email delivery, so that a failure in one channel leaves the other unaffected. | Must |
| FR-12.4 | The system shall expire notifications automatically ninety days after they are created. | Should |
| FR-12.5 | The system shall show a user only their own notifications. | Must |

## 3.13 Interview Scheduling

INTERVIEW_SCHEDULED previously recorded that an interview existed without the platform arranging it. Scheduling is now part of the system. Calendar integration is delivered as an iCalendar attachment on the invitation email rather than as a synchronised calendar. An iCalendar file is understood by every common calendar application and requires no second authorisation flow per recruiter, which two way synchronisation would.
An interview belongs to the application it was arranged on, which is where a recruiter reviewing one candidate expects to find it. A company also needs the other view, which is every interview across every posting in date order, and Section 4.4 describes the two fields that make that a single query.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-13.1 | The system shall allow a recruiter to schedule an interview on an application, recording the date and time, the duration, a mode of ONSITE or ONLINE, and either an address or a meeting link. | Must |
| FR-13.2 | The system shall move the application to INTERVIEW_SCHEDULED when an interview is recorded against it. | Must |
| FR-13.3 | The system shall email both parties an invitation carrying an iCalendar attachment, so the interview can be added to any calendar application. | Must |
| FR-13.4 | The system shall allow the applicant to confirm or decline a scheduled interview. | Must |
| FR-13.5 | The system shall allow the recruiter to reschedule or cancel an interview, reissuing the invitation on each change. | Must |
| FR-13.6 | The system shall append each scheduled interview to a list on the application, so that rescheduling leaves the earlier entries intact. | Should |
| FR-13.7 | The system shall reject an interview scheduled for a time already past. | Must |
| FR-13.8 | The system shall show a recruiter account every interview scheduled across all of its postings within a requested date range, ordered by time. | Must |

## 3.14 Bulk Actions and Data Export

A recruiter working through a large pipeline needs to act on many applications at once, and needs to take the pipeline out of the platform for reporting. Both operations touch a lot of records, so both are specified to behave predictably under partial failure rather than to succeed or fail as one.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-14.1 | The system shall allow a recruiter to apply one status change, with an optional shared note, to up to fifty selected applications on a posting. | Must |
| FR-14.2 | The system shall validate each application in a bulk action separately against the state model, and shall report which succeeded and which were refused rather than failing the whole request. | Must |
| FR-14.3 | The system shall place the notifications and emails arising from a bulk action on the existing queue, so the request returns without waiting for them. | Must |
| FR-14.4 | The system shall record a separate statusHistory entry for each application changed by a bulk action. | Must |
| FR-14.5 | The system shall allow a recruiter to export the applications for one posting or for the whole account as a CSV file covering posting, applicant, current status, key dates and status history. | Should |
| FR-14.6 | The system shall deliver an export as a time limited presigned download URL rather than as a response body. | Should |
| FR-14.7 | The system shall exclude applicant documents from an export, and shall restrict an export to the account that owns the postings it covers. | Must |

## 3.15 Use Cases

The use cases below describe the main interactions end to end. They are written here in text form, and they are the direct input to the use case diagram and the sequence diagrams listed in Appendix D. Each one names its actor, what has to be true before it starts, the normal path, and the ways it can go wrong.

### UC-01: Applicant registers and signs in

| Element | Detail |
| --- | --- |
| Primary actor | Applicant |
| Precondition | The user has a valid email address or a Google account. |
| Main flow | The user chooses to sign up. They either supply an email and password or choose Google sign in. Cognito creates the account and places it in the Applicant group. On first authenticated request, the system creates a Users record keyed on the Cognito subject identifier. The user lands on the applicant dashboard. |
| Alternate flow | If the email is already registered, the system reports this and offers sign in instead. If Google federation fails, the user is returned to the sign in screen with the reason. |
| Postcondition | An authenticated session exists and a Users record is present. |
| Requirements | FR-1.1, FR-1.2, FR-1.6 |

### UC-02: Recruiter registers a company and awaits verification

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Secondary actor | Admin |
| Precondition | The company is not yet registered. |
| Main flow | The company signs up as a recruiter account and submits its details, including name, contact email, website URL, office address and Google Maps link. The system validates the URL format, creates the account with status PENDING_VERIFICATION and places it in the Recruiter group. The admin reviews the request and approves it. The account becomes VERIFIED and is notified by email. |
| Alternate flow | The admin rejects the request, the account remains PENDING_VERIFICATION and is told why. If the website URL is malformed, the registration is rejected before any record is created. |
| Postcondition | The company is either verified and able to publish, or still pending. |
| Requirements | FR-3.1, FR-3.3, FR-3.4, FR-3.6, FR-3.7, FR-9.1 |

### UC-03: Recruiter publishes a posting

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Precondition | The recruiter account is in VERIFIED status. |
| Main flow | The recruiter creates a posting, selecting the opportunity type, work modality, title, description, required documents and an optional deadline. The posting is saved as DRAFT. The recruiter then publishes it. The system confirms the owning company is verified and moves the posting to PUBLISHED, at which point it appears in applicant listings. |
| Alternate flow | If the account is not verified, publication is refused and the posting stays in DRAFT. If the deadline given is already in the past, the submission is rejected. |
| Postcondition | A PUBLISHED posting is visible to applicants, or the posting remains a draft. |
| Requirements | FR-4.1, FR-4.2, FR-4.4, FR-4.5, FR-4.6 |

### UC-04: Applicant submits an application

| Element | Detail |
| --- | --- |
| Primary actor | Applicant |
| Precondition | The applicant is signed in and the target posting is PUBLISHED and within its deadline. |
| Main flow | The applicant opens the posting and the form renders only the fields and attachments that opportunity type requires. The applicant uploads a CV written for this posting, or reuses an earlier one, and supplies the posting specific documents. Each upload uses a presigned URL and goes straight to S3. The applicant submits the form carrying the resulting object keys. The system validates completeness, confirms no earlier application exists for that posting, writes the Applications record with status SUBMITTED and the first statusHistory entry, and places a message on the SQS queue. A recruiter alert is published through SNS and a confirmation email is sent through SES. |
| Alternate flow | A missing required document is rejected with the full list of what is needed. A second application to the same posting is rejected and the applicant is shown the one they already have. An expired presigned URL causes the upload to fail and the client requests a fresh one. |
| Postcondition | An application exists in SUBMITTED status and the recruiter has been alerted. |
| Requirements | FR-5.1 to FR-5.9, FR-8.2, FR-8.3 |

### UC-05: Recruiter advances an application through the pipeline

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Precondition | An application exists against a posting owned by the recruiter account. |
| Main flow | The recruiter opens the application, reviews the attached documents through download presigned URLs, and sets a new status with an optional note. The system checks the transition is permitted, appends an entry to statusHistory, updates the current status, and sends the applicant a notification email. |
| Alternate flow | A transition not permitted by the state model is refused with the list of valid next statuses. Another recruiter account is refused access entirely. |
| Postcondition | The application carries a new status and one more history entry. |
| Requirements | FR-6.2, FR-6.4, FR-6.6, FR-6.8, FR-6.9, FR-7.5, FR-8.1 |

### UC-06: Applicant responds to an offer

| Element | Detail |
| --- | --- |
| Primary actor | Applicant |
| Precondition | The application is in OFFER_EXTENDED status. |
| Main flow | The applicant opens the application and chooses to accept or decline. The system records OFFER_ACCEPTED or OFFER_DECLINED, appends the history entry, and notifies the recruiter. |
| Alternate flow | If the application is not in OFFER_EXTENDED, the action is unavailable and the request is refused if attempted directly. |
| Postcondition | The application is in a final status. |
| Requirements | FR-6.5, FR-6.6 |

### UC-07: Admin suspends a company

| Element | Detail |
| --- | --- |
| Primary actor | Admin |
| Precondition | The company is in VERIFIED status. |
| Main flow | The admin reviews a reported company and suspends it. The company status becomes SUSPENDED and every PUBLISHED posting belonging to it is unpublished in the same operation. |
| Alternate flow | The admin suspends a single posting instead, leaving the company verified. |
| Postcondition | The offending content is no longer reachable by applicants. |
| Requirements | FR-3.5, FR-9.2, FR-9.4 |

### UC-08: Recruiter reviews company analytics

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Precondition | The recruiter account is verified and has at least one posting. |
| Main flow | The recruiter opens the analytics view. The system queries applications by the account postings, derives the funnel counts and time in stage figures from statusHistory, and presents posting level and account level views. |
| Alternate flow | Where an account has no applications yet, the view renders empty rather than failing. |
| Postcondition | No state changes. This use case is read only. |
| Requirements | FR-10.1 to FR-10.5 |

# 4. Data Model

The system uses four primary DynamoDB tables, each with its own partition key and, where a query cannot be served by that key, a global secondary index. Section 4.5 lists every access pattern the application needs and names the key or index that serves it, which is the check that tells you whether the design actually holds up.

## 4.1 Users Table

This table holds applicants and admins. A recruiter account is a company and lives in the Companies table instead, keyed on its own Cognito subject identifier.

| Attribute | Type | Notes |
| --- | --- | --- |
| userId (PK) | String | The Cognito subject identifier. Never generated by the application. |
| email | String | User email address, also used as the SES destination. |
| role | String | APPLICANT or ADMIN. Mirrors Cognito group membership for convenience on read. |
| fullName | String | Display name shown to recruiters and admins. |
| phone | String, optional | Contact number. |
| skills | List of String, optional | Free text skill tags on the applicant profile. |
| profilePicUrl | String, optional | S3 object key, not a public URL. |
| cvs | List of Map | Every CV the applicant has uploaded, each holding cvId, label, s3Key and uploadedAt. The ten most recent are offered for reuse. |
| academicInfo | Map, optional | Holds schoolName, fieldOfStudy and degreeLevel. |
| transcriptS3Key | String, optional | S3 object key of the academic transcript, reused across applications. |
| createdAt | String | ISO-8601 timestamp of first sign in. |

Role is stored here for convenience when rendering lists, but it is never the basis of an authorisation decision. Authorisation always comes from the group claims in the token, because a value in a table can be stale and a token claim cannot. The cvs list is append only and holds pointers to objects that already exist, so it is an index for the interface rather than a versioning structure.

## 4.2 Companies Table

| Attribute | Type | Notes |
| --- | --- | --- |
| companyId (PK) | String | The Cognito subject identifier of the recruiter account. The account and the company are the same record. |
| companyName | String | Registered company name. |
| contactEmail | String | Sign in address for the account and destination for verification and alert email. |
| companyWebsiteUrl | String | Validated HTTPS company website, shown to applicants for verification. |
| officeAddress | String, optional | Plain text address. |
| googleMapsUrl | String, optional | Direct Google Maps share link. |
| verificationStatus | String | PENDING_VERIFICATION, VERIFIED or SUSPENDED. GSI partition key on VerificationStatusIndex. |
| verifiedBy | String, optional | userId of the admin who approved the company. |
| verifiedAt | String, optional | ISO-8601 timestamp of approval. |
| createdAt | String | ISO-8601 timestamp of registration. |

VerificationStatusIndex exists so the admin moderation queue can fetch every pending account directly instead of scanning the table. It is a small index but it is the difference between an admin screen that stays fast and one that degrades as the platform grows.

## 4.3 Jobs Table

| Attribute | Type | Notes |
| --- | --- | --- |
| jobId (PK) | String | Unique posting identifier. |
| companyId | String | The owning recruiter account. GSI partition key on CompanyIndex. |
| title | String | Position title. |
| description | String | Full posting description. |
| opportunityType | String | FULL_TIME_JOB, PROFESSIONAL_INTERNSHIP or ACADEMIC_INTERNSHIP. GSI partition key on OpportunityTypeIndex. |
| workModality | String | ONSITE, HYBRID or REMOTE. |
| postingStatus | String | DRAFT, PUBLISHED, CLOSED or EXPIRED. GSI partition key on PostingStatusIndex, sorted by createdAt. |
| applicationDeadline | String, optional | ISO-8601 date. Drives automatic expiry. |
| duration | String, optional | Placement period for internships, for example 3_MONTHS. |
| documentRequirements | List of Map | What this posting asks for. Each entry holds key, label and a required flag. Pre filled from the opportunity type, then adjusted by the recruiter. |
| salary | Map, optional | Holds min, max, currency, period and a disclosed flag. |
| city | String, optional | Location city, used for filtering. |
| country | String, optional | Location country. |
| experienceLevel | String, optional | For example ENTRY, MID or SENIOR. |
| openings | Number, optional | Number of positions available. |
| startDate | String, optional | ISO-8601 expected start date. |
| skills | List of String, optional | Skills the posting asks for. |
| additionalDetails | List of Map, optional | Recruiter supplied label and value pairs for details the standard fields do not cover. |
| createdAt | String | ISO-8601 timestamp. |

Company website and Google Maps details are not copied onto the posting. They are read from the Companies table at display time. Duplicating them would mean a company that corrects its website leaves stale links on every posting it has ever created, which defeats the point of showing the link at all.
The typed optional fields above exist so that applicants can filter on them. additionalDetails is deliberately untyped and is displayed rather than filtered, because an index cannot be built over keys the system does not know in advance.

## 4.4 Applications Table

The interviews list holds every interview scheduled against the application, appended rather than replaced, so a reschedule leaves the earlier entry readable.

| Attribute | Type | Notes |
| --- | --- | --- |
| applicationId (PK) | String | Unique submission identifier. |
| applicantId | String | GSI partition key on ApplicantIndex. |
| jobId | String | GSI partition key on JobIndex. |
| companyId | String | Denormalised from the posting so account wide analytics do not need a second lookup per application. |
| opportunityType | String | Denormalised from the posting so the analytics breakdown by type can be computed in one pass. |
| status | String | Current status. See Section 3.6. |
| statusHistory | List of Map | Each entry holds status, changedBy, note and timestamp. |
| interviews | List of Map, optional | Each entry holds scheduledAt, durationMinutes, mode, locationOrLink, state and proposedBy. |
| documents | Map | The exact object keys submitted with this application, for example cvS3Key, transcriptS3Key and schoolAuthS3Key. Once written they are never changed. |
| coverLetter | String, optional | Free text cover letter where the opportunity type requires one. |
| appliedAt | String | ISO-8601 timestamp of submission. |
| lastEditedAt | String, optional | ISO-8601 timestamp of the most recent edit made while the application was still in SUBMITTED. |
| nextInterviewAt | String, optional | ISO-8601 time of the earliest interview still ahead. Sort key on CompanyInterviewIndex. Present only while such an interview exists. |
| nextInterview | Map, optional | A copy of that interview holding interviewId, scheduledAt, durationMinutes, mode, locationOrLink and state, so a calendar row needs no second read. |

Two fields on this table, companyId and opportunityType, are copied from the posting at submission time. This is a deliberate denormalisation. Without it, producing the account level analytics in FR-10.2 would need a read of the Jobs table for every application in the result set, which is exactly the kind of cost that is invisible during a demo and painful in production. The copied values are safe to duplicate because neither one ever changes for an existing posting.
The two interview fields work differently and are worth reading as a pair. They are written only while the application has an interview still ahead of it, which makes CompanyInterviewIndex sparse: a row joins the index when an interview is scheduled and leaves it when that interview is cancelled, declined, passes, or the application reaches a final status. The index therefore holds the calendar and nothing else. The copied interview is safe to hold because it is rewritten by the same call that changes the list it came from.

## 4.5 Notifications Table

| Attribute | Type | Notes |
| --- | --- | --- |
| userId (PK) | String | The recipient. Partition key, so a user notification list is one query. |
| createdAt (SK) | String | ISO-8601 timestamp. Sort key, so the newest notifications return first. |
| notificationId | String | Unique identifier used when marking a single notification as read. |
| type | String | For example STATUS_CHANGE, NEW_APPLICATION, VERIFICATION_RESULT or INTERVIEW. |
| message | String | The text shown to the user. |
| link | String, optional | Where the notification points in the dashboard. |
| read | Boolean | Whether the user has seen it. |
| expiresAt | Number | Epoch seconds. DynamoDB TTL attribute, set ninety days out. |

This is the one table with a composite key. A notification list is always read as all notifications for one user, newest first, which a partition key and sort key serve directly without an index. TTL removes old rows without any scheduled job.

## 4.6 Access Patterns and Index Justification

This table is the real test of the data design. Every query the application performs is listed with the key or index that serves it, and none of them requires a table scan.

| Access pattern | Served by | Used in |
| --- | --- | --- |
| Fetch a user profile by identity | Users partition key userId | FR-2.1, UC-01 |
| Fetch a company by identifier | Companies partition key companyId | FR-3.1, FR-4.3 |
| List accounts awaiting verification | Companies VerificationStatusIndex | FR-9.1, FR-9.3 |
| Fetch a posting by identifier | Jobs partition key jobId | FR-4.7, UC-04 |
| List all postings of a given opportunity type | Jobs OpportunityTypeIndex | FR-4.11 |
| List all published postings, newest first | Jobs PostingStatusIndex | FR-4.7 |
| Filter or keyword match a posting listing | A filter expression applied to the PostingStatusIndex or OpportunityTypeIndex query | FR-4.11, FR-4.12 |
| List all postings belonging to an account | Jobs CompanyIndex | FR-4.8, FR-10.2 |
| Fetch a single application | Applications partition key applicationId | FR-6.7 |
| List every application submitted by an applicant | Applications ApplicantIndex | FR-6.7, UC-04 |
| List every application submitted to a posting | Applications JobIndex | FR-6.8, FR-10.1 |
| List a user notifications, newest first | Notifications partition key userId with sort key createdAt | FR-12.1, FR-12.2 |
| Aggregate applications across an account | Applications JobIndex per posting, using the denormalised companyId to avoid extra reads | FR-10.2, FR-10.5 |
| List every interview across an account within a date range | Applications CompanyInterviewIndex, ranged on nextInterviewAt | FR-13.8 |

One pattern is worth flagging honestly. Aggregating across an account currently means querying JobIndex once per posting rather than once for the account. For a company with a handful of postings this is fine. If an account reaches the point of having many dozens of active postings, a CompanyApplicationsIndex on the Applications table would collapse this into a single query. That index is not added now because adding an index that is never queried costs storage and write throughput for nothing.
Keyword matching against the posting title and company name is done with a filter expression over the index query rather than a search engine. At MVP volumes this is inexpensive and correct. It stops being either once the catalogue reaches a few thousand postings, which is the point at which the OpenSearch entry in Section 9 is worth taking up.

## 4.7 Entity Relationships

The relationships between entities are stated here in words. They map directly onto the class diagram planned in Appendix D.
A Recruiter account and a Company are the same entity. The account is the organisation, so there is no separate person record behind it.
A Company has zero or more Jobs. A Job belongs to exactly one Company.
An Applicant has zero or more CV entries, each written once and never modified. An Application references exactly one of them, and one CV entry may be referenced by several Applications if the applicant chose to reuse it.
An Applicant submits zero or more Applications. An Application belongs to exactly one Applicant.
A Job receives zero or more Applications. An Application targets exactly one Job.
The pair of Applicant and Job is unique across Applications, which is the constraint behind FR-5.3.
An Application owns an ordered collection of StatusHistory entries and its own copy of the document keys submitted with it. Neither is ever modified once written.
An Application owns zero or more Interview entries, appended in order and never modified once written.
A Notification belongs to exactly one recipient. Notifications are not shared and are removed automatically once they expire.

# 5. External Interface Requirements

## 5.1 User Interfaces

The system is reached through a single web dashboard hosted on AWS Amplify, which presents role scoped views. Applicants browse and apply to postings and track their own applications. Recruiters manage their company postings, review applications and view analytics. Admins review pending companies and moderate content. The three views share a layout and a component set so that the platform reads as one product rather than three.
Two interface requirements are worth stating explicitly because they affect the backend contract. The application form must be rendered from the documentRequirements list on the posting rather than from anything hard coded in the frontend, and the dashboard must never display an S3 object key directly, only a presigned URL fetched at the moment it is needed.

## 5.2 REST API Interface

All client traffic passes through a single API Gateway REST API. The table below is the complete MVP surface. The role column states which Cognito group may call the route, and Public means no token is required.

| Method | Path | Role allowed | Purpose |
| --- | --- | --- | --- |
| POST | /profile | Applicant | Create or update the applicant profile. |
| GET | /profile | Any authenticated | Fetch the signed in user own profile. |
| POST | /profile/upload-url | Any authenticated | Generate a presigned S3 URL for a profile picture, CV or transcript. |
| GET | /profile/cvs | Applicant | List earlier CV uploads offered for reuse. |
| POST | /companies | Public | Register a company as a recruiter account, which is also the verification request. |
| GET | /companies/{id} | Public | Fetch public company details shown alongside a posting. |
| PATCH | /companies/{id} | Recruiter | Update the account own company details. |
| PATCH | /companies/{id}/status | Admin | Approve, reject or suspend a company. |
| GET | /companies?status= | Admin | List companies by verification status. |
| GET | /jobs | Public | List published postings. Filters: type, modality, city, experience, salaryMin, salaryMax, plus q for keyword match on title and company name. |
| GET | /jobs/{id} | Public | Fetch a single posting including its required documents. |
| POST | /jobs | Recruiter | Create a posting in DRAFT status. |
| PATCH | /jobs/{id} | Recruiter | Update a posting or change its lifecycle status. |
| POST | /applications | Applicant | Submit an application to a posting. |
| PATCH | /applications/{id} | Applicant | Amend an application while it is still in SUBMITTED. |
| POST | /applications/upload-url | Applicant | Generate a presigned S3 URL for an application document. |
| GET | /applications/me | Applicant | List the signed in applicant own applications. |
| GET | /applications/{id} | Applicant, Recruiter, Admin | Fetch one application, subject to ownership checks. |
| PATCH | /applications/{id}/status | Applicant, Recruiter | Change the application status within the allowed state model. |
| POST | /applications/{id}/interview | Recruiter | Schedule an interview and issue the calendar invitation. |
| PATCH | /applications/{id}/interview | Applicant, Recruiter | Confirm, decline, reschedule or cancel a scheduled interview. |
| GET | /jobs/{id}/applications | Recruiter | List applications submitted to one posting. |
| PATCH | /jobs/{id}/applications/bulk-status | Recruiter | Apply one status change to up to fifty applications, reporting each result. |
| GET | /jobs/{id}/analytics | Recruiter | Funnel figures for one posting. |
| GET | /companies/{id}/analytics | Recruiter | Aggregate figures across all postings of the account. |
| POST | /companies/{id}/export | Recruiter | Generate a CSV export and return a presigned download URL. |
| GET | /notifications | Any authenticated | List the caller notifications, newest first, with an unread count. |
| PATCH | /notifications/{id}/read | Any authenticated | Mark one notification as read. |
| PATCH | /notifications/read-all | Any authenticated | Mark every notification as read. |
| POST | /admin/companies | Admin | Create a recruiter account and its company record directly. |
| GET | /admin/overview | Admin | Platform level counts and the size of the verification queue. |
| GET | /companies/{id}/interviews | Recruiter | Every interview across the account postings in a date range, in time order. |

Two design points apply across the whole surface. Ownership is always verified inside the handler even after the group check has passed at the gateway, because a group claim proves the caller is a recruiter but not that it is the right one. And identifiers in the path are always checked against the caller token rather than taken on trust, which is what FR-1.5 requires.

## 5.3 Software Interfaces

| Service | Role in the system |
| --- | --- |
| AWS Amplify | Frontend hosting with GitHub based continuous deployment. |
| Amazon Cognito | Authentication, group based authorisation across Applicants, Recruiters and Admins, and Google OAuth federation. |
| Amazon API Gateway | Single REST entry point with a Cognito authorizer applied to protected routes. |
| AWS Lambda | Python 3.12 handlers grouped by business domain. |
| Amazon S3 | Storage for profile pictures, CVs, transcripts and authorisation letters, always accessed through presigned URLs. |
| Amazon DynamoDB | Primary data store for Users, Companies, Jobs and Applications. |
| Amazon SQS | Buffers incoming application submissions during peak periods, with a dead letter queue for failed processing. |
| AWS Secrets Manager | Stores credentials used for in house document and resume processing. |
| Amazon SNS | Real time alerts to recruiters when a new application arrives. |
| Amazon SES | Transactional email to applicants on status changes. |
| AWS CDK (Python) | Infrastructure as code for the entire stack. |

## 5.4 Communication Interfaces

All client to server communication happens over HTTPS. Requests to non public routes carry a Cognito issued JWT in the Authorization header, validated by a Cognito authorizer at the API Gateway layer before any Lambda function is invoked. Document transfer happens directly between the browser and S3 over HTTPS using presigned URLs, so document bytes never traverse the API.
Internal communication between components is asynchronous where it can be. Application submission writes to SQS and returns, and the processing function consumes from the queue on its own schedule. Notification publishing through SNS and SES is likewise decoupled from the request that triggered it, which is what makes FR-8.6 achievable.

# 6. Non Functional Requirements

Where a target can be stated honestly at this stage it is stated as a number. Where it cannot, the requirement says what property must hold rather than inventing a figure that nothing would be measured against.

## 6.1 Performance

| ID | Requirement | Target |
| --- | --- | --- |
| NFR-1.1 | Read endpoints such as listing postings or fetching a profile shall respond within a reasonable interactive time under normal MVP load. | Under 500 ms at the 95th percentile |
| NFR-1.2 | Application submission shall acknowledge the applicant without waiting for downstream processing to complete. | Under 1 s at the 95th percentile |
| NFR-1.3 | Presigned URL generation shall not be a perceptible delay in the upload flow. | Under 300 ms |
| NFR-1.4 | DynamoDB shall use on demand billing so that unpredictable MVP traffic is absorbed without manual capacity planning. | Applies always |
| NFR-1.5 | Application ingestion shall be decoupled from processing through SQS so that a burst of submissions does not cause requests to fail. | Applies always |
| NFR-1.6 | Queued submissions shall be processed and reflected in the recruiter view without undue delay. | Within 60 s of submission |

## 6.2 Security

| ID | Requirement |
| --- | --- |
| NFR-2.1 | All non public API routes shall require a valid Cognito issued token, checked against group membership. |
| NFR-2.2 | All document access shall be mediated through time limited presigned S3 URLs. No bucket contents shall be publicly listable or publicly readable. |
| NFR-2.3 | Credentials used for document processing shall be stored in AWS Secrets Manager and never in source code, environment variables or the repository. |
| NFR-2.4 | Every Lambda function shall be granted only the IAM permissions it actually uses, scoped to the specific tables, queues and bucket prefixes it touches. |
| NFR-2.5 | Data shall be encrypted in transit through HTTPS and at rest using AWS managed encryption on S3 and DynamoDB. |
| NFR-2.6 | Ownership shall be verified inside every handler that returns or modifies user owned data, independently of the group check performed at the gateway. |
| NFR-2.7 | Application logs shall not contain document contents, full tokens or personal data beyond the identifiers needed for diagnosis. |

## 6.3 Scalability

Serverless components, meaning Lambda, DynamoDB and SQS, shall scale automatically with load without any infrastructure change.
Query access patterns beyond the primary key shall be served by global secondary indexes rather than table scans, as set out in Section 4.5.
No component shall hold session state in memory between invocations, so that any function instance can serve any request.

## 6.4 Availability and Reliability

The system shall rely on AWS managed services with multi availability zone durability by default. No custom failover logic is required for the MVP.
A failed submission message shall be retried up to three times and then preserved in a dead letter queue rather than discarded.
A notification failure shall never cause the loss of an application that was successfully written.
Infrastructure shall be reproducible from the CDK source alone, so that a complete redeploy into a clean account is possible without manual reconstruction, with the documented exception of the Amplify hosting connection.

## 6.5 Usability

Application forms shall present only the fields and attachments relevant to the selected opportunityType, so that no applicant is asked for a document the position does not need.
Validation errors shall name every field that failed rather than stopping at the first one.
An applicant shall be able to see the current status of every application they have submitted from a single screen.
Where an application can no longer be edited, the edit control shall remain visible but disabled, with the reason stated.
The dashboard shall be usable on a mobile browser, since a significant share of applicants will not be at a desktop.

## 6.6 Maintainability

All infrastructure shall be defined as code through AWS CDK in Python, so deployment is repeatable and infrastructure changes are version controlled.
Lambda functions and infrastructure constructs shall be grouped by business domain in separate files, so that fewer stacks does not mean a larger file to read.
Stacks shall be split by whether a resource holds data, so that the application layer can be redeployed without touching stored data.
The repository shall carry a CLAUDE.md synchronisation file recording the current phase, completed tasks and active task.

## 6.7 Cost

Cost is a real constraint on a student project and is therefore stated as a requirement rather than left implicit.
The system shall remain within AWS Free Tier allowances for the expected MVP load, with DynamoDB on demand billing, Lambda invocations, and S3 storage being the three lines most likely to move first.
No component requiring a persistently running resource, such as a NAT gateway, a provisioned database instance or an always on container, shall be introduced into the MVP architecture.
Any service added later that carries a per request charge, including the Textract option discussed in Section 8.1, shall have its expected cost estimated before adoption.

# 7. System Architecture

## 7.1 CDK Stack Breakdown

The system is deployed as two CDK stacks. They are split by whether a resource holds data that cannot be recreated, rather than by which AWS service it belongs to. That axis is the one that matters in practice: it keeps every irreplaceable resource behind a retain policy, and it leaves the application layer free to be torn down and redeployed without risk.

| CDK stack | Responsibility | Status |
| --- | --- | --- |
| persistence_stack.py | The five DynamoDB tables with their global secondary indexes, the Applications stream and the Notifications TTL, the S3 documents bucket, and the Cognito user pool with its groups, its Google identity provider and the group assignment trigger. Every resource carries a retain removal policy. | Built, not yet deployed |
| application_stack.py | The six domain Lambda functions, the API Gateway REST API and Cognito authorizer, the submission queue and its dead letter queue, the SNS topic, the SES configuration and the scheduled posting expiry rule. | Built, not yet deployed |

The dependency runs one way. The persistence stack exposes table, bucket and user pool references, and the application stack consumes them. Keeping it to a single boundary means one set of cross stack references rather than six, which matters because CloudFormation locks an exported value for as long as another stack imports it.
One resource sits on the durable side for a reason worth recording. The function that places a new account into its Cognito group is defined in the persistence stack rather than beside the other handlers, because a trigger has to be attached to the user pool and the pool lives there. Attaching it from the application stack would make the pool depend on a stack that already depends on the pool, which CloudFormation refuses. The function holds no state, so the boundary the split is built on is unaffected.

## 7.2 Runtime Flows

Four flows carry most of the system behaviour. They are described here in sequence because these are the flows that become the sequence diagrams listed in Appendix D.

### 7.2.1 Sign in with Google

The browser redirects to the Cognito hosted sign in. For applicants, Cognito federates to Google, receives the identity assertion, and issues its own tokens carrying the group claims. Company and admin accounts authenticate with email and password against the same pool. On the first authenticated call the auth service Lambda finds no record and creates one, a Users record for an applicant or a Companies record for a newly registered company. Every later call simply validates and proceeds.

### 7.2.2 Document upload

The browser asks the API for a presigned upload URL, naming the kind of document it intends to upload. The storage service Lambda validates the request, generates a presigned PUT URL scoped to a specific key under the right prefix, and returns the URL together with the key. The browser uploads the file straight to S3. Nothing about the file passes through Lambda, and the URL stops working after fifteen minutes.

### 7.2.3 Application submission

The browser posts the application with the object keys it received from the upload step. The ingestion service Lambda validates the payload against the posting documentRequirements list, confirms the posting is published and inside its deadline, confirms no earlier application exists for the same applicant and posting, writes the Applications record with SUBMITTED status and its first history entry, places a message on the SQS queue, and returns an acknowledgement. The processor service Lambda consumes the queue message, performs document parsing, and publishes to SNS for the recruiter alert. SES delivers the confirmation email to the applicant. If the processor fails three times the message lands in the dead letter queue, where it can be inspected without the applicant having lost their submission.

### 7.2.4 Status change

A recruiter calls the status endpoint. The jobs service Lambda checks the transition against the state model in Appendix A, checks that the caller company owns the posting, appends the new entry to statusHistory and updates the current status in a single conditional write. The DynamoDB stream on the Applications table triggers the notification service, which sends the applicant an email through SES. Because the notification is driven by the stream rather than by the request, a failure to send email cannot roll back a status change that has already been recorded.
An interview follows the same path. The jobs service Lambda appends the interview to the application and sets INTERVIEW_SCHEDULED, and the notification service builds an iCalendar attachment and sends it to both parties through SES. A bulk status change writes each application under its own condition and queues the resulting notifications, so a request covering fifty applications returns immediately and no single refusal stops the rest. An export is generated into the documents bucket under an exports prefix and returned as a presigned URL rather than as a response body, which keeps it clear of the Lambda response size limit.

## 7.3 Deployment View

There is no server to describe. The deployed system consists of static frontend assets served by Amplify from a CDN, a regional API Gateway endpoint, Lambda functions invoked on demand, and the managed data services behind them. All resources live in a single AWS region and a single AWS account for the MVP.
Deployment happens in two independent paths. A push to the GitHub frontend branch triggers an Amplify build and deploy. A CDK deploy from the developer machine updates the backend stacks. These paths are separate on purpose, because the frontend changes far more often than the infrastructure does.

# 8. Open Decisions

The items below were raised during design discussion and were not settled when this version was issued. Each one carries a recommendation and a point by which it needs deciding, so that none of them quietly becomes a decision by default.

## 8.1 Document Parsing Approach

The current plan stores internal or mock credentials in Secrets Manager and parses uploaded PDFs in Lambda using an open source Python library such as pypdf or pdfplumber. The alternative is Amazon Textract, which performs document and form extraction natively and plugs directly into the existing S3 and Lambda flow.
Textract removes the work of writing and maintaining a parser, which is real work inside a four week window, and it handles scanned documents that a text extraction library cannot read at all. Against that, it carries a per page charge where the library does not, and it introduces a dependency the project does not currently have.

| Field | Detail |
| --- | --- |
| Recommendation | Keep the in house parser for the MVP and treat Textract as the upgrade path. The parser only needs to pull text and keywords from a CV, which is within reach of pypdf, and Secrets Manager usage is itself part of what the project sets out to demonstrate. |
| Trigger to revisit | If scanned or image based CVs appear in testing, or if parser accuracy becomes a source of bug reports. |
| Decide by | End of Week 2, before the application stack is built out. |
| Owner | Chike |

## 8.2 Calendar Integration Approach

Interview invitations carry an iCalendar attachment, which every common calendar application understands. The alternative is synchronising directly with a recruiter Google or Outlook calendar through its API, which would show free and busy time and update the entry in place when an interview moves.

| Field | Detail |
| --- | --- |
| Recommendation | Ship iCalendar attachments. Direct synchronisation needs a second authorisation flow per recruiter account, with tokens to store and refresh, and it buys little while interview volumes are low. |
| Trigger to revisit | If recruiters ask to see availability inside the platform, or if rescheduling by attachment proves confusing in testing. |
| Decide by | End of Week 3. |
| Owner | Chike |

## 8.3 Dedicated Analytics Events

Time in stage analytics are computed on read from statusHistory for the MVP, as stated in FR-10.4. If this becomes costly, a dedicated analytics events table populated through a DynamoDB stream could precompute the figures.

| Field | Detail |
| --- | --- |
| Recommendation | Compute on read for the MVP. At expected volumes the cost is negligible, and precomputing early would lock in an aggregation shape before anyone has looked at which numbers recruiters actually use. |
| Trigger to revisit | If an analytics response exceeds the NFR-1.1 target, or if a single company exceeds roughly a thousand applications. |
| Decide by | Not required for the MVP. Recorded for the maintainer. |
| Owner | Chike |

## 8.4 Multi Seat Recruiter Accounts

A recruiter account is now the company itself, which means several members of staff at one company share a single set of credentials. That is normal for small organisations but it has two costs: access cannot be revoked for one person without changing the password for everyone, and the changedBy field on every status history entry records the company rather than the individual who acted.

| Field | Detail |
| --- | --- |
| Recommendation | Accept shared credentials for the MVP and keep the changedBy field in the schema even though it will always hold the company identifier. If individual staff logins are added later, the field is already there and no data has to be migrated. |
| Trigger to revisit | If a company asks to give staff separate logins, or if an audit of who rejected a candidate becomes necessary. |
| Decide by | Not required for the MVP. Recorded for the maintainer. |
| Owner | Chike |

# 9. Future Work Deferred Beyond the MVP

The following were discussed and deliberately left out of scope. They are recorded so a reader can see they were considered rather than missed.
Abuse and rate limiting protection. API Gateway usage plans and throttling on public endpoints such as sign up and application submission, and a CAPTCHA on public facing forms. This is the most significant of the deferrals and should be the first thing added after the MVP is accepted.
Dedicated search infrastructure such as OpenSearch, replacing the filter expression used for keyword matching and adding full text search across posting descriptions, which the current design cannot do.
Saved or bookmarked postings for applicants.
Two way calendar synchronisation in place of iCalendar attachments, as discussed in Section 8.2.
Individual staff logins beneath a single recruiter account, with per person audit of status changes.

# 10. Verification and Acceptance

A requirement that cannot be checked is not really a requirement. This section states how each group of requirements will be demonstrated, so that the delivered system can be assessed against something concrete.

| Method | Meaning |
| --- | --- |
| Unit test | Automated test of a single handler or helper in isolation, with AWS calls mocked. |
| Integration test | Automated test against deployed AWS resources in a development stack. |
| CDK assertion | Test against the synthesised CloudFormation template, used for configuration properties such as encryption and public access blocking. |
| Manual demonstration | A walkthrough performed against the deployed system, used where the requirement is about user experience. |
| Inspection | Review of source or configuration, used where behaviour cannot be observed at runtime. |

| Requirement group | Verification method | Evidence produced |
| --- | --- | --- |
| FR-1.x Authentication | Integration test and manual demonstration | A sign in through Google and through email, plus a rejected call to a protected route without a token. |
| FR-2.x Profile | Unit test and manual demonstration | Profile created, updated, and a CV replaced with the newer version showing. |
| FR-3.x Company | Integration test | A pending company cannot publish, an approved one can, and a suspended one has its postings unpublished. |
| FR-4.x Postings | Unit test and integration test | Lifecycle transitions, deadline expiry, and a cross company edit attempt refused. |
| FR-5.x Submission | Integration test | A submission missing a required document rejected, a duplicate rejected, and a successful upload landing in S3 without passing through Lambda. |
| FR-6.x Status | Unit test | Every permitted transition accepted and every forbidden one refused, checked against Appendix A. |
| FR-7.x Storage | CDK assertion and integration test | Bucket public access blocked, encryption on, and an unauthorised download URL request refused. |
| FR-8.x Notifications | Integration test and manual demonstration | An email received on status change and a message landing in the dead letter queue after three failures. |
| FR-9.x Moderation | Integration test | Approval, rejection and suspension performed by an admin and refused for a non admin, a company created by an admin able to sign in and publish, and a second decision leaving the first one still readable in the history. |
| FR-10.x Analytics | Unit test | Funnel and acceptance rate figures computed correctly from a fixture set of status histories. |
| FR-11.x Validation | Unit test | Each row of the Section 3.11 table exercised and the correct status code returned. |
| NFR-1.x Performance | Manual measurement | Response times recorded against the stated targets under representative load. |
| NFR-2.x Security | CDK assertion and inspection | IAM policies reviewed for least privilege, no credential present in source, encryption confirmed in the template. |
| FR-13.x Interviews | Integration test | An interview scheduled, rescheduled and cancelled, with the account calendar showing the new time and nothing for the cancelled one. |

Acceptance of the MVP requires that every requirement marked Must has been demonstrated by its stated method, that no Must requirement has been silently dropped, and that every item still open in Section 8 has either been decided or explicitly carried forward with a reason.

# Appendix A: Application Status Transitions

This is the authoritative state model referenced by FR-6.6. It becomes the state machine diagram listed in Appendix D.

| From status | Permitted next status | Actor |
| --- | --- | --- |
| SUBMITTED | UNDER_REVIEW, REJECTED | Recruiter |
| SUBMITTED | WITHDRAWN | Applicant |
| UNDER_REVIEW | INTERVIEW_SCHEDULED, OFFER_EXTENDED, REJECTED | Recruiter |
| UNDER_REVIEW | WITHDRAWN | Applicant |
| INTERVIEW_SCHEDULED | OFFER_EXTENDED, REJECTED | Recruiter |
| INTERVIEW_SCHEDULED | WITHDRAWN | Applicant |
| OFFER_EXTENDED | OFFER_ACCEPTED, OFFER_DECLINED | Applicant |
| OFFER_EXTENDED | WITHDRAWN | Applicant |
| OFFER_ACCEPTED | None. Final state. | None |
| OFFER_DECLINED | None. Final state. | None |
| REJECTED | None. Final state. | None |
| WITHDRAWN | None. Final state. | None |

In plain terms, a recruiter drives an application forward through review, interview and offer or rejects it at any of those points. An applicant can withdraw from any state that is not already final, and only the applicant can accept or decline an offer that has been extended to them. Nothing ever moves backwards, which keeps the history unambiguous.

# Appendix B: Default Document Set by Opportunity Type

The default set offered when each opportunity type is chosen. A recruiter adjusts these per posting, so a given posting may ask for fewer documents or for ones not listed here. Section 3.5 carries the same table in context.

| Document or field | FULL_TIME_JOB | PROFESSIONAL_INTERNSHIP | ACADEMIC_INTERNSHIP |
| --- | --- | --- | --- |
| CV | Required | Required | Required |
| Cover letter | Required | Required | Optional |
| Work experience | Required | Optional | Optional |
| Portfolio links | Optional | Optional | Optional |
| Availability window | Not applicable | Required | Required |
| University name | Not applicable | Optional | Required |
| Field of study | Not applicable | Optional | Required |
| Academic level | Not applicable | Optional | Required |
| Transcript | Not applicable | Not applicable | Required |
| School authorisation letter | Not applicable | Not applicable | Required |

# Appendix C: Requirements Traceability Matrix

This matrix links each feature area back to the use case that exercises it and forward to the component that implements it. It is what allows a reviewer to confirm that nothing specified has been left without an owner in the codebase.

| Feature area | Use case | CDK stack | Lambda service |
| --- | --- | --- | --- |
| 3.1 Authentication | UC-01 | persistence_stack.py, application_stack.py | auth_service, identity_service |
| 3.2 Applicant profile | UC-01, UC-04 | persistence_stack.py, application_stack.py | auth_service |
| 3.3 Company management | UC-02, UC-07 | persistence_stack.py, application_stack.py | company_service |
| 3.4 Posting management | UC-03 | persistence_stack.py, application_stack.py | jobs_service |
| 3.5 Application submission | UC-04 | application_stack.py, persistence_stack.py | application_service |
| 3.6 Status tracking | UC-05, UC-06 | persistence_stack.py, application_stack.py | application_service |
| 3.7 Document storage | UC-04, UC-05 | persistence_stack.py | auth_service, application_service |
| 3.8 Notifications | UC-04, UC-05 | application_stack.py | notification_service, processor_service |
| 3.9 Admin moderation | UC-02, UC-07 | application_stack.py | company_service |
| 3.10 Analytics | UC-08 | application_stack.py | jobs_service |
| 3.11 Validation | All | application_stack.py | All services |
| 3.12 Notification centre | All | persistence_stack.py, application_stack.py | notification_service |
| 3.13 Interview scheduling | UC-05 | application_stack.py | application_service, notification_service |
| 3.14 Bulk actions and export | UC-08 | application_stack.py | jobs_service |

# Appendix D: Planned UML Diagram Set

The diagrams below are the next deliverable after this document is approved. Each one is listed with the section of this SRS it is derived from, so that no diagram has to be invented from scratch and no diagram can drift away from the requirements.

| Diagram | Purpose | Derived from |
| --- | --- | --- |
| Use case diagram | Shows the three actors and the eight use cases, including where an admin participates in a recruiter driven flow. | Section 3.12 |
| Class diagram | Shows Users, Companies, Jobs, Applications and StatusHistory with their attributes, multiplicities and relationships. | Sections 4.1 to 4.6 |
| Sequence diagram: Google sign in | Browser, Cognito, Google, API Gateway and the auth service across first sign in and record creation. | Section 7.2.1 |
| Sequence diagram: document upload | Browser, API Gateway, storage service and S3, showing that the file never passes through Lambda. | Section 7.2.2 |
| Sequence diagram: application submission | Browser, ingestion service, DynamoDB, SQS, processor service, SNS and SES, including the dead letter path. | Section 7.2.3 |
| Sequence diagram: status change | Recruiter, jobs service, DynamoDB stream, notification service and SES. | Section 7.2.4 |
| Sequence diagram: interview scheduling | Recruiter, jobs service, the application record, notification service and the SES invitation carrying its iCalendar attachment. | Section 3.13 |
| State machine diagram | The full application status lifecycle with the actor permitted to drive each transition. | Appendix A |
| Activity diagram | The company verification flow from registration through admin decision to first published posting. | UC-02 and UC-03 |
| Deployment diagram | Amplify, API Gateway, Lambda, DynamoDB, S3, SQS, SNS and SES within one region and account. | Section 7.3 |
| Component diagram | The two CDK stacks and the one way dependency between them. | Section 7.1 |

Ten diagrams is more than a typical submission needs. If the set has to be reduced, the use case diagram, the class diagram, the application submission sequence diagram and the state machine diagram are the four that carry the most information and should be kept.

# Appendix E: Project Timeline Snapshot

Position as at the date of this document.

| Week | Focus | Status |
| --- | --- | --- |
| Week 1 | Identity, data architecture and base infrastructure. persistence_stack.py under construction: tables and queues defined, Cognito and the S3 bucket in progress. | In progress |
| Week 2 | application_stack.py. Core handlers for profile, companies, jobs and applications, behind the API Gateway. Decision 8.1 due. | Planned |
| Week 3 | SNS and SES wiring, the notification centre, interview scheduling, analytics endpoints and the frontend dashboard views. Decision 8.2 due. | Planned |
| Week 4 | Bulk actions and export, verification against Section 10, the UML diagram set, documentation and final review. | Planned |

The local project folder is job-internship-tracker, tracked with a CLAUDE.md synchronisation file that records the current phase and task state so that tooling and collaborators stay aligned with the position described here.


# Offerline SRS, Version 2.0

SOFTWARE REQUIREMENTS SPECIFICATION
Offerline: Job and Internship Application Tracker
A Serverless AWS Platform for Job and Internship Applications

| Field | Value |
| --- | --- |
| Document version | 2.0 (supersedes 1.5) |
| Prepared by | Chike |
| Date issued | 17 November 2026 |
| Status | Final for review |
| Project phase | Version 1 delivered and deployed. Version 2 requirements baselined. |
| Related artefacts | CLAUDE.md sync file, AWS CDK repository job-internship-tracker, UML diagram set (Appendix D), Offerline v2 Feature Requirements draft |

# Revision History

| Version | Date | Author | Summary of change |
| --- | --- | --- | --- |
| 0.9 | 12 Sep 2026 | Chike | Initial architecture notes carried over from the planning sessions. |
| 1.0 | 14 Sep 2026 | Chike | First structured SRS covering scope, functional requirements, data model and architecture. |
| 1.1 | 14 Sep 2026 | Chike | Added use cases, REST interface specification, data access patterns, measurable non functional targets, validation and error handling rules, verification approach, traceability matrix and the planned UML diagram set. Open items were given owners and decision dates. |
| 1.2 | 14 Sep 2026 | Chike | Removed product line branding. The system is now specified as a standalone product and Section 2.1 was rewritten accordingly. No functional requirement changed. |
| 1.3 | 22 Sep 2026 | Chike | Merged the Recruiter and Company entities so that a recruiter account is the company itself. Replaced the single profile CV with a CV library and made stored documents immutable. Moved the school authorisation letter to per application. |
| 1.4 | 29 Sep 2026 | Chike | Widened admin capability to cover creating a company account directly and viewing platform level counts, and made every moderation decision append to a history. Recorded the group assignment trigger on the user pool and the per company subscription behind the recruiter alert topic. Corrected the Lambda service names in the traceability matrix to the services as built. |
| 1.5 | 29 Sep 2026 | Chike | Added the company interview calendar, served by a sparse global secondary index on the Applications table so that a company view does not have to walk every posting. |
| 2.0 | 17 Nov 2026 | Chike | Second version. Added company team accounts with roles, the talent partner account type, document backed company verification with a Trusted badge, CV parsing and AI assistance with match scores, application messaging, talent discovery and invitations, internship completion with verifiable certificates, a profile portfolio, an English and French interface, admin console upgrades, data protection requirements under Law No. 2024/017 and responsible AI requirements. Recorded the features built since 1.5: reinstating a rejected application, the applicants directory, interview rounds, the company logo and confirming CV uploads. Organised version 2 into four release phases. Replaced the use case and cloud architecture diagrams. |

# Table of Contents

# 1. Introduction

## 1.1 Purpose

This Software Requirements Specification defines what the Job and Internship Application Tracker must do, how it must behave, and the constraints it must respect. The platform allows applicants to discover and apply to job and internship opportunities, allows company teams to publish postings and run their hiring, allows talent partners to present candidates to companies, and allows administrators to verify organisations and keep the platform trustworthy. The product is branded Offerline.
Version 2.0 extends the delivered version 1 system. Sections 3.1 to 3.14 carry the version 1 requirements, updated where version 2 changes them, and Sections 3.15 to 3.24 add the version 2 feature areas. Every new requirement carries the release phase that delivers it, as set out in Section 2.8.
The document has two jobs. First, it is the agreement between the developer and the project supervisors on what is being built, so that the finished system can be checked against something written down rather than against memory. Second, it is the reference a future maintainer will read when they need to understand why the system was shaped the way it was, not just how it works today. For that reason, several sections carry a short explanation of the reasoning behind a decision alongside the requirement itself.

## 1.2 Scope

The system is a cloud native, serverless web application built entirely on Amazon Web Services using the AWS Cloud Development Kit in Python. It supports three categories of opportunity, namely full time jobs, professional internships and academic internships, under one unified applicant account model.
Version 1, delivered and deployed, covers account creation and authentication including federated Google sign in, applicant profile management, company registration and verification, posting management, dynamic application forms driven by the type of opportunity, document upload and storage, application status tracking with full history, reinstating a rejected application, interview scheduling in rounds, email and event driven notifications with an in application notification centre, administrative moderation, and company analytics including an applicants directory.
Version 2 adds company team accounts, document backed verification, CV parsing and AI assistance, a talent partner account type, application messaging, talent discovery, internship completion records with certificates, a profile portfolio and an English and French interface.
Several areas are deliberately left out and are recorded in Section 9 so that they read as considered deferrals. The main ones are abuse and rate limiting protection beyond the default behaviour of API Gateway, a dedicated search engine for postings, community spaces, and payments.

## 1.3 Intended Audience and Reading Guide

Different readers need different parts of this document, so the following routes are suggested.

| Reader | Suggested reading order |
| --- | --- |
| Project supervisor or assessor | Sections 1, 2, 3 and 10. Section 10 shows how each requirement will be demonstrated. |
| Developer implementing the system | Sections 3, 4, 5 and 7, then Appendix C for traceability back to the feature areas. |
| Future maintainer | Sections 2.5, 4, 7 and 8. Section 8 records decisions that were still open at the time of writing. |
| Reviewer of the data design | Sections 4.1 to 4.15 and Appendix A. |
| Reader of the version 2 changes | The revision history, Section 2.8, Sections 3.15 to 3.24, Sections 6.8 and 6.9, and Section 7. |

## 1.4 Definitions, Acronyms and Abbreviations

| Term | Definition |
| --- | --- |
| MVP | Minimum Viable Product. The reduced scope first deliverable of the system. |
| SRS | Software Requirements Specification, meaning this document. |
| CDK | AWS Cloud Development Kit. The infrastructure as code framework used here in Python. |
| Lambda | AWS Lambda. A serverless compute function that runs on demand without a managed server. |
| GSI | Global Secondary Index. A DynamoDB index that supports a query pattern the table partition key cannot serve. |
| DLQ | Dead Letter Queue. A queue that captures messages which repeatedly fail processing so they can be inspected instead of lost. |
| IdP | Identity Provider. In this system, Google, federated through Cognito. |
| JWT | JSON Web Token. The signed token Cognito issues at sign in and which API Gateway validates on every protected request. |
| Presigned URL | A time limited URL generated by S3 that grants temporary upload or download access without exposing any AWS credentials to the browser. |
| Applicant | Any user applying to a posting, whether that posting is a job or an internship. |
| Company | An organisation verified on the platform. It owns its postings and the applications made to them, and is operated by its team. |
| Company team | The people who work in a company account. Each member holds the role Owner, Recruiter or Viewer. |
| Recruiter | A company team member who publishes postings and moves applications through the pipeline. Owners hold every recruiter permission. |
| Talent partner | An independent recruiter, agency or university placement office that represents candidates and presents them to companies. |
| Roster | The applicants a talent partner represents, each with their own consent. |
| Mandate | Permission a company grants a talent partner to follow a posting, or all of its hiring, and present candidates. |
| Placement | The record of an accepted internship from its start to its evaluation and certificate. |
| Match score | A number from 0 to 100, produced by AI, estimating how well an application fits its posting, with the reasons behind it. |
| RCCM | Registre du Commerce et du Crédit Mobilier, the OHADA trade and personal property credit register in which a Cameroonian business is registered. |
| NIU | Numéro d'Identifiant Unique, the taxpayer identification number issued by the Directorate General of Taxes. |
| ACF | Attestation de conformité fiscale, the tax compliance certificate generated online by the Directorate General of Taxes. |
| Amazon Bedrock | The AWS service through which the system reaches foundation models. |
| Amazon Textract | The AWS service that extracts text from scanned documents and images. |
| Admin | A platform operator who verifies companies and moderates content. |
| Opportunity | A single job or internship posting, classified by its opportunityType. |
| Work modality | Whether an opportunity is carried out onsite, remotely, or in a hybrid arrangement. |
| Status history | The ordered list of every status an application has passed through, each entry stamped with who changed it and when. |
| CV | The applicant's curriculum vitae, also called a resume. The system treats these as one document type rather than two. |

## 1.5 References

AWS Cloud Development Kit (Python) developer documentation.
Service documentation for Amazon Cognito, DynamoDB, S3, SQS, SNS, SES, API Gateway and AWS Secrets Manager.
IEEE 830 style structure for software requirements specifications, used here as the organising template.
Prior architecture discussion and design iteration conducted during project planning, carried forward into this document.
Project synchronisation file CLAUDE.md held in the repository root, which records the current phase and active task.
Law No. 2024/017 of 23 December 2024 on personal data protection in Cameroon, in force since 23 June 2026.
OHADA Uniform Act on General Commercial Law, which governs the RCCM.
Ministry of Finance leaflet on the attestation de conformité fiscale (2024).
Service documentation for Amazon Bedrock, Amazon Textract, Amazon EventBridge and API Gateway WebSocket APIs.
Offerline v2 Feature Requirements, the requirements gathering draft of 17 November 2026.

## 1.6 Document Overview

Section 2 describes the system at a high level and the people who use it. Section 3 states the functional requirements grouped by feature area, each introduced by a short explanation of the thinking behind it, and closes with the use cases and the use case diagram. Section 4 specifies the data model and the query patterns it has to serve. Section 5 defines the external interfaces including the full REST surface. Section 6 states the non functional requirements with measurable targets wherever a target can reasonably be set at this stage. Section 7 describes the AWS architecture, including the version 2 cloud architecture diagram, and the main runtime flows. Section 8 lists decisions that are still open. Section 9 lists work deferred past the MVP. Section 10 explains how the requirements will be verified. The appendices hold the state models, the document matrix, the traceability matrix, the UML diagram set and the release plan.

# 2. Overall Description

## 2.1 Product Perspective

The Job and Internship Application Tracker is a standalone, greenfield system. It does not replace an existing application, it does not depend on any other system being present in order to work, and there is no legacy data to migrate into it.
It is worth naming what the platform is actually competing against, because several requirements look like polish until you do. Without a system like this, job and internship applications are handled through some mixture of email, spreadsheets and paper. Email loses the record of what happened to an application, which is why statusHistory in Section 3.6 is a requirement and not an optional extra. A spreadsheet held by one recruiter becomes unreachable the moment that person is unavailable, which is why a company holds its hiring as a team in Section 3.15. And an applicant has no way of telling whether a posting came from a real organisation, which is why company verification in Sections 3.3 and 3.16 is a gate, backed by registration documents.
Version 2 also brings in the people who already connect students and companies by hand: independent recruiters, agencies and university placement offices. Section 3.19 gives them an account of their own, so the introductions they make happen on the record and with the applicant's consent.
The system is self contained. It owns its own identity provider configuration, its own data stores and its own deployment pipeline, and it is deployed into a single AWS account. Nothing in the design would prevent it from later sharing a Cognito user pool with a separate application, but no such integration is assumed anywhere in this document.

## 2.2 Product Functions

At a high level the system provides the following.
Account creation and sign in, including federated Google sign in.
A single unified applicant profile, holding several labelled CVs so that one can be tailored to each application.
Company registration with registration documents, and administrative verification required before any posting can be published.
Company team accounts, where each person signs in separately and holds the role Owner, Recruiter or Viewer.
Creation and lifecycle management of job and internship postings, including deadlines and automatic expiry.
Application forms whose required fields and attachments are driven by the type of opportunity rather than by anything chosen at sign up.
Application submission, document upload through presigned URLs, and status tracking with a complete history.
Automated email to applicants and event driven alerts to recruiters.
An in application notification centre, interview scheduling with calendar invitations, and bulk status changes and CSV export for recruiters.
Administrative review and moderation of companies and postings.
Company analytics at both the posting level and the company level, and an applicants directory organised by person.
CV parsing that offers profile details to the applicant, and AI assistance that scores matches, drafts postings and screens for fraud, always as advice to a person.
Talent partner accounts that represent candidates and present them to companies under a mandate.
Messaging on each application, talent discovery with invitations to apply, internship completion records with verifiable certificates, and a profile portfolio.
An interface and email in English and French.

## 2.3 User Classes and Characteristics

The system recognises four user classes. A company is reached through its team, whose members each hold one of three roles. Every class has its own authorisation rules, screens and test cases, so a fifth is added only when behaviour the platform needs cannot be expressed through these four.

| User class | Description and characteristics |
| --- | --- |
| Applicant | Any individual seeking a full time job, a professional internship or an academic internship. Maintains one profile and a library of CVs, attaches the CV that suits each application, and supplies extra academic documents only when a specific posting requires them. Expected to be the largest group by far and the least technically experienced, so the interface must be forgiving. |
| Company team member | A person working in a company account, as Owner, Recruiter or Viewer. Owners manage the company, its verification documents, its team and its mandates. Recruiters run postings and applications. Viewers read. The company owns every posting and application, so nothing is lost when a member leaves. |
| Talent partner | An independent recruiter, an agency or a university placement office. Represents applicants who have agreed to it, presents them to postings, and follows the hiring of companies that granted it a mandate. |
| Admin | A platform operator responsible for verifying companies, moderating postings, and keeping the platform trustworthy. Small in number and trusted, so the admin interface can favour completeness over polish. |

A person's applicant account and their membership of a company team are separate things. Somebody who recruits for a company may also hold an applicant account for their own job search, and the two never interfere with one another.

## 2.4 Operating Environment

The system runs entirely on AWS. The frontend is a web application hosted on AWS Amplify, connected to GitHub for continuous integration and deployment, and is expected to work on current versions of Chrome, Firefox, Safari and Edge on both desktop and mobile browsers. The interface is available in English and French. The frontend is hosted from a separate AWS account from the backend. All backend logic executes as AWS Lambda functions written in Python 3.12, sitting behind an API Gateway REST API, with a WebSocket API for messaging, and secured by Cognito. AI features reach foundation models through Amazon Bedrock in the same region as the backend. No native mobile application is in scope, and no server is provisioned, patched or maintained by the project.

## 2.5 Design and Implementation Constraints

The following constraints are fixed for this project. They are recorded here because several of them close off options a reader might otherwise expect to see taken.

| Constraint | Reason it applies |
| --- | --- |
| Infrastructure is defined exclusively in AWS CDK using Python, not TypeScript. | The Lambda handlers are already Python, so keeping one language across application code and infrastructure avoids a second toolchain and a second set of conventions. |
| Lambda functions are grouped by business domain rather than one function per endpoint. | A function per endpoint would produce dozens of tiny deployables to version and monitor. Domain grouping keeps the repository navigable within a four week build. |
| Each core entity has its own DynamoDB table. A single table design is not used. | Single table design is efficient but demands a level of access pattern certainty that does not exist this early. Separate tables are easier to reason about, easier to review, and easier to correct if an access pattern is discovered late. |
| Amplify Hosting is connected to the frontend manually through the AWS Console and must not be provisioned through CDK. | The hosting connection is a one time action tied to a GitHub authorisation, and putting it in CDK would make every stack deployment depend on that external authorisation staying valid. |
| Version 1 was delivered inside a four week implementation window, and each version 2 phase is planned as a comparable window. | This is the governing constraint behind most of the deferrals in Section 9 and most of the simplifications in Section 8. |
| AI output is advisory. Every decision about an application or a company is taken by a person. | Decisions about people's work and livelihoods need an accountable human, and the data protection law gives people the right to object to profiling. |
| Foundation models are reached through Amazon Bedrock inside the backend AWS account. | Keeps personal data inside the existing account boundary, IAM model and Secrets Manager pattern. |
| DynamoDB tables use on demand billing. | MVP traffic is unpredictable and low, so provisioned capacity would need constant guessing and would either waste money or throttle. |

## 2.6 Assumptions and Dependencies

Google OAuth client credentials exist and federation through Cognito is correctly configured. If this is not available, email and password sign in still works, but requirement FR-1.1 is only partly satisfied. Repeat Google sign in requires the user pool email attribute to be mutable, which FR-1.8 states.
Amazon SES starts in sandbox mode, which restricts sending to verified addresses. Development and demonstration must therefore use addresses verified in the SES console, and a production access request must be raised before any real applicant traffic is accepted.
Document parsing for the MVP uses internally managed credentials held in Secrets Manager. Section 8.1 records an alternative that is still under consideration.
The four week window assumes one developer working on the system, with no parallel contributor.
AWS service quotas at the account level are sufficient for MVP load and no limit increase is required.
Model access for the chosen Bedrock models is enabled in the backend region, and Textract is available there.
The legal question in decision 8.5, on processing personal data outside Cameroon, is answered before version 2 handles production data.
At least a few universities and talent partners are willing to take part before Phase 3 starts.

## 2.7 Stakeholder Concerns

It is worth stating plainly what each group actually worries about, because several requirements exist only because of these concerns rather than because of any technical necessity.

| Stakeholder | Primary concern | Requirement that answers it |
| --- | --- | --- |
| Applicant | Not knowing whether a company is real, and not knowing what happened to an application after submitting it. | FR-3.4, FR-4.3, FR-6.2, FR-8.1 |
| Applicant | Being asked for documents that have nothing to do with the position being applied for. | FR-5.1, FR-5.2 |
| Company | Postings and pipeline tied to one member of staff who may leave or be unavailable, and no record of who did what. | FR-3.2, FR-15.1 to FR-15.6 |
| Company | Missing a new application because no one was watching the dashboard. | FR-8.2 |
| Company | Reading many CVs to find the few that fit. | FR-17.7, FR-18.1, FR-18.2, FR-10.6 |
| Talent partner | Introductions made over WhatsApp leave no record and no credit. | FR-19.5, FR-19.6, FR-19.12 |
| University | Placing students and receiving a trustworthy evaluation at the end. | FR-19.1, FR-22.3, FR-22.6 |
| Applicant | Personal data used or shared without their say. | NFR-8.1 to NFR-8.7, FR-18.6, FR-21.1 |
| Admin | Unverified or abusive companies reaching applicants. | FR-3.3, FR-3.5, FR-4.6, FR-9.1, FR-9.2, FR-16.1 to FR-16.5, FR-18.9 |
| Supervisor | Being able to check that the delivered system matches what was specified. | Section 10 and Appendix C |

## 2.8 Release Phases

Version 2 is delivered in four phases. Each phase starts only when the condition in its gate column holds. Every version 2 requirement in Section 3 names its phase.

| Phase | Delivers | Gate before the phase starts |
| --- | --- | --- |
| Version 1 | Everything in Sections 3.1 to 3.14 marked as built. Delivered and deployed to the development account. | Complete |
| Phase 1: trust and recruiter time | Company team accounts, verification documents, CV parsing, match scores, the posting co-pilot, the fraud scan, admin verification queue and audit log. | Decision 8.5 answered. Bedrock and Textract cost estimates recorded under Section 6.7. |
| Phase 2: closing the loop | Messaging, talent discovery and invitations, internship completion and certificates, the readiness check, interview questions, talent partner rosters, presentations and read only mandates, English and French, SMS notifications, the Trusted badge. | Report and moderation tools from Phase 1 working. |
| Phase 3: widening the network | Talent partners drafting postings, partner analytics, the portfolio, the talent pool, interview scorecards and self scheduling, company page testimonials. | Talent partners actively presenting candidates, and a few universities taking part. |
| Phase 4: community | Company questions and answers, and interview experience notes, recorded in Section 9 until then. | Enough active users in the earlier phases. |

# 3. System Features and Functional Requirements

Each feature area below opens with a short explanation of the reasoning, then states the requirements. Requirements are numbered FR-x.y and carry a priority. Must means the MVP is not complete without it. Should means it is planned for the MVP but could be traded away if the four week window comes under pressure. Could means it is genuinely optional.

## 3.1 Authentication and Account Management

Sign in is handled by Cognito. Google is offered as a federated identity provider to applicants, since a Google identity belongs to a person. Company team members, talent partners and admins sign in with email and password.
An individual who signs up becomes an Applicant. A person who registers a company becomes its first owner and joins the Companies group, and the company lands in PENDING_VERIFICATION, so registration is itself the verification request and nothing can be published until an admin approves it. A talent partner registers the same way and waits for verification before acting. Group membership travels inside the Cognito issued token, so authorisation is checked at the API Gateway boundary before any Lambda function runs.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1.1 | The system shall allow registration and sign in using an email and password pair, and shall additionally offer federated Google sign in to applicants. | Must |
| FR-1.2 | The system shall place a self registering individual in the Applicants group, a person who registers or joins a company in the Companies group, and a registering talent partner in the TalentPartners group. | Must |
| FR-1.3 | The system shall provision Admin accounts manually, and shall not offer Admin as a self service sign up option. | Must |
| FR-1.4 | The system shall protect all non public REST routes using Cognito authorisation, scoped by group membership. | Must |
| FR-1.5 | The system shall place the authenticated user identifier and group claims in the request context available to Lambda, so that handlers never trust a user identifier supplied in the request body. | Must |
| FR-1.6 | The system shall create the corresponding Users record the first time an account reaches the API, including applicants arriving through Google federation, and the Companies or Partners record when a company or talent partner registers. | Must |
| FR-1.7 | The system shall allow a user to sign out, invalidating the session held by the client. | Should |
| FR-1.8 | The system shall allow a returning Google user to sign in any number of times, updating the mapped email and name on each sign in. Phase 1. | Must |
| FR-1.9 | The system shall show each person the areas of every role they hold, and let a person who belongs to several company teams choose which company they are working in. Phase 1. | Must |
| FR-1.10 | The system shall move every account in the version 1 Recruiters group into the Companies group, and accept the Companies group on every route that accepted Recruiters. Phase 1. | Must |

## 3.2 Applicant Profile Management

An applicant keeps one profile no matter what kind of opportunity they pursue. Academic details such as university, field of study and degree level sit on the profile as optional fields and are only enforced as required at the moment the applicant applies to a posting that actually needs them. This is the difference between asking a working professional for their transcript because of a checkbox they ticked at sign up, and never asking them at all because nothing they applied to required it.
The CV is attached per application. An applicant trained in electrical engineering who also builds websites needs a different CV for each of those, so every application asks for one, with uploading a new file as the primary action and earlier uploads offered alongside as a shortcut.
Because every upload is stored as a new object, the system already holds every CV an applicant has uploaded. The reuse list is that history shown back to them, newest first, with whatever label they chose at upload time. There is no version chain and no version number. A new key is written, and the application records the key it was given.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-2.1 | The system shall maintain a single applicant profile per user containing contact information, a profile picture, skills and optionally a transcript. | Must |
| FR-2.2 | The system shall allow an applicant to optionally store academic information, specifically school name, field of study and degree level, on their profile. | Must |
| FR-2.3 | The system shall allow one applicant account to apply to any combination of full time, professional internship and academic internship postings without creating an additional account. | Must |
| FR-2.4 | The system shall attach a CV to each application individually, so that it can be written for the posting being applied to. | Must |
| FR-2.5 | The system shall pre fill an application form with the data already held on the applicant profile, leaving the applicant to supply only what is missing for that posting. | Should |
| FR-2.6 | The system shall store every upload as a new object, so that documents already attached to a submitted application remain as they were submitted. | Must |
| FR-2.7 | The system shall retain every CV an applicant uploads, with an optional label defaulting to the file name, and shall offer the ten most recent for reuse on later applications. | Must |
| FR-2.8 | The system shall add a CV to the reuse list only once its upload has reached storage, and shall add each stored CV once. As built in version 1. | Must |
| FR-2.9 | The system shall offer details parsed from a CV as suggestions for the profile, as set out in Section 3.17. Phase 1. | Must |
| FR-2.10 | The system shall let an applicant choose English or French and keep that choice on the profile. Phase 2. | Must |
| FR-2.11 | The system shall let an applicant control three consents separately on the profile: being discoverable by companies, being represented by a talent partner, and AI scoring of their applications. Phase 1. | Must |

## 3.3 Company Management

A company is an organisation account that its team works in. Postings, applications and analytics all belong to the company, so verification happens once per company and a company keeps its postings and pipeline whichever member of its team is handling them. Section 3.15 sets out the team, and Section 3.16 the documents a company provides to be verified.
A newly registered company starts as pending. Nothing it posts can reach applicants until an administrator has approved it. This is the single strongest trust mechanism in the platform and the reason an applicant can treat a listing as meaningful.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-3.1 | The system shall register each company with its name, contact email, HTTPS website URL, office address, Google Maps URL and the registration details in Section 3.16. | Must |
| FR-3.2 | The system shall record the company as the owner of every posting its team creates and of every application made to those postings. | Must |
| FR-3.3 | The system shall place a newly registered company into a PENDING_VERIFICATION status. | Must |
| FR-3.4 | The system shall require admin approval of a company before any posting created under that company can be published to applicants. | Must |
| FR-3.5 | The system shall allow an admin to suspend a previously verified company, which shall immediately unpublish its active postings. | Must |
| FR-3.6 | The system shall validate that a submitted company website URL is a well formed HTTPS URL before accepting it. | Must |
| FR-3.7 | The system shall notify the company's owners by email when its verification request is approved or rejected, giving the reason for a rejection. | Should |
| FR-3.8 | The system shall allow the owners of a verified company to update its details, returning it to PENDING_VERIFICATION when the company name, website URL or registration numbers change. | Could |
| FR-3.9 | The system shall allow owners to upload a company logo, shown on the company's postings and page. As built in version 1. | Should |
| FR-3.10 | The system shall give each verified company a public page with its logo, description, photos, benefits and open postings. Phase 2. | Should |
| FR-3.11 | The system shall show on the company page testimonials from completed internships, written by the interns themselves and shown with their consent. Phase 3. | Could |

## 3.4 Job and Internship Posting Management

Every posting carries an opportunityType. That single field drives what an applicant sees on the listing and what documents they are asked for at application time, so it is the hinge the rest of the application flow turns on. Postings also carry a work modality and a lifecycle status, and optionally a deadline after which they close themselves.
Showing the company website and Google Maps link next to any onsite or hybrid posting serves two separate needs at once. It lets an applicant judge whether the company is legitimate, and it lets them judge whether the commute is realistic before they spend an hour on an application.
A posting carries a set of optional typed fields, salary range among them, so that applicants can filter on them. Anything the standard fields do not cover is added by the recruiter as free label and value pairs, which are displayed with the posting but are not filterable, since the system cannot index keys it does not know in advance.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-4.1 | The system shall allow a recruiter or owner at a verified company to create a posting classified as FULL_TIME_JOB, PROFESSIONAL_INTERNSHIP or ACADEMIC_INTERNSHIP. | Must |
| FR-4.2 | The system shall require each posting to specify a workModality of ONSITE, HYBRID or REMOTE. | Must |
| FR-4.3 | The system shall display the owning company verified website URL and Google Maps URL alongside any posting marked ONSITE or HYBRID. | Must |
| FR-4.4 | The system shall support a posting lifecycle of DRAFT, PUBLISHED, CLOSED and EXPIRED. | Must |
| FR-4.5 | The system shall allow a posting to specify an applicationDeadline and shall automatically transition the posting to EXPIRED once that deadline has passed. | Must |
| FR-4.6 | The system shall prevent a posting from reaching PUBLISHED status while its owning company is not in VERIFIED status. | Must |
| FR-4.7 | The system shall list PUBLISHED postings to applicants and shall exclude DRAFT, CLOSED and EXPIRED postings from that listing. | Must |
| FR-4.8 | The system shall allow the recruiters and owners of the owning company to edit or close any of its postings. | Must |
| FR-4.9 | The system shall reject any attempt by a member of one company to edit a posting owned by another company. | Must |
| FR-4.10 | The system shall continue to allow access to an EXPIRED posting for applicants who already applied to it, so their application record remains meaningful. | Should |
| FR-4.11 | The system shall allow applicants to filter the posting listing by opportunity type, work modality, city, experience level and salary range, in any combination. | Must |
| FR-4.12 | The system shall allow applicants to search the posting listing by keyword, matched against the posting title and the owning company name. | Must |
| FR-4.13 | The system shall allow a posting to carry optional details including a salary range with currency and period, whether the salary is disclosed, city and country, experience level, number of openings, start date and required skills. | Must |
| FR-4.14 | The system shall allow a recruiter to add further label and value pairs to a posting for details the standard fields do not cover, displayed alongside the posting. | Should |
| FR-4.15 | The system shall offer a default set of document requirements when an opportunity type is chosen, and shall allow the recruiter to add, remove or rename them and to mark each as required or optional. | Must |
| FR-4.16 | The system shall scan every posting for signs of fraud before it is published, as set out in FR-18.9. Phase 1. | Must |
| FR-4.17 | The system shall offer recruiters a drafting assistant that turns short notes into a complete posting, as set out in FR-18.8. Phase 1. | Should |

## 3.5 Application Submission and Document Requirements

Required documents are decided by the posting, never by anything the applicant selected when they created their account. Choosing an opportunity type pre fills a sensible default set, shown below, which the recruiter then adjusts. A posting may drop a document it does not need or add one nobody anticipated, and validation follows whatever that posting ends up asking for.

| Opportunity type | Target audience | Default document set, adjustable by the recruiter |
| --- | --- | --- |
| FULL_TIME_JOB | General job seekers and working professionals | CV, cover letter, work experience, portfolio links (optional) |
| PROFESSIONAL_INTERNSHIP | Students, recent graduates and career changers | CV, cover letter, availability window such as three to six months |
| ACADEMIC_INTERNSHIP | Students currently enrolled at a university or college | CV, university name, field of study, academic level, transcript, school authorisation letter |

Files never pass through Lambda. The browser asks the API for a presigned URL, uploads straight to S3 with it, and sends only the resulting object key back with the application. This avoids the Lambda payload limit entirely, keeps function duration short, and means a large transcript upload costs nothing in compute time.
Documents divide into two kinds. A transcript describes the applicant and sits on the profile, reused as it is. Everything else is written for one specific posting: the CV, the cover letter, any authorisation letter, the availability window and portfolio links. An authorisation letter in particular names the host company, which is why it could never sit on the profile.
An application stays editable while it is in SUBMITTED. Because FR-5.3 forbids a second application to the same posting, an applicant who spots a mistake has no other route, so an edit window is a necessity rather than a convenience. Editing covers the attached documents and the free text. It never covers which posting the application targets, since that would be a different application altogether.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-5.1 | The system shall render the application form required fields and attachments from the documentRequirements set on the target posting. | Must |
| FR-5.2 | The system shall reject an application submission that omits any document the target posting marks as required. | Must |
| FR-5.3 | The system shall prevent an applicant from submitting more than one application to the same posting. | Must |
| FR-5.4 | The system shall upload all applicant documents to S3 using presigned URLs, without routing file contents through Lambda. | Must |
| FR-5.5 | The system shall issue presigned upload URLs that expire within fifteen minutes of being generated. | Must |
| FR-5.6 | The system shall reject an application to a posting that is not in PUBLISHED status. | Must |
| FR-5.7 | The system shall reject an application submitted after the posting applicationDeadline has passed. | Must |
| FR-5.8 | The system shall restrict uploaded documents to PDF, DOC, DOCX for documents and JPEG or PNG for images, and shall reject files above ten megabytes. | Should |
| FR-5.9 | The system shall place every accepted submission on an SQS queue for processing, returning acknowledgement to the applicant without waiting for that processing to finish. | Must |
| FR-5.10 | The system shall ask for a CV on every application, allowing the applicant to upload a new file or reuse an earlier one. | Must |
| FR-5.11 | The system shall collect the cover letter and any authorisation letter with each application rather than from the profile, since both are written for a specific posting. | Must |
| FR-5.12 | The system shall record on each application the exact document keys submitted with it, so that a recruiter always reviews the documents as they were submitted. | Must |
| FR-5.13 | The system shall allow an applicant to change the documents and free text on their own application while it remains in SUBMITTED status. | Must |
| FR-5.14 | The system shall refuse any change to an application from UNDER_REVIEW onward, and shall state the reason for the refusal. | Must |
| FR-5.15 | The system shall record the time of the most recent edit on an application and display it to the recruiter reviewing it. | Should |
| FR-5.16 | The system shall accept an application presented by a talent partner once the applicant has confirmed it, applying every rule in this section to it as to any other application. Phase 2. | Must |

## 3.6 Application Review and Status Tracking

Applications move through a pipeline that is longer than a simple approved or rejected pair, because the gap between a recruiter deciding to interview someone and a candidate accepting an offer is where most of the real activity happens. Every status change is appended to a history rather than overwriting the previous value, which means both sides can see what happened and when, and it also gives the analytics in Section 3.10 something real to compute from.
A rejection can be a mistake. A recruiter can reinstate a rejected application, which returns it to the stage it had reached, UNDER_REVIEW at the earliest. The rejection stays in the history with the reinstatement after it, and the applicant is told the decision was withdrawn. Reinstatement is a separate, audited operation, described beside the state model in Appendix A.
The transition from SUBMITTED to UNDER_REVIEW happens automatically the first time a recruiter opens the application. This fixes the point at which the application is frozen, so an applicant cannot change a document while a recruiter is reading it, and it makes the status meaningful: UNDER_REVIEW means somebody has looked. Stored objects and the application itself are separate matters. Objects are always written once, while the application remains editable until it is frozen.

| Status | Meaning |
| --- | --- |
| SUBMITTED | The application has been received and queued for review. |
| UNDER_REVIEW | A recruiter is actively evaluating the application. |
| INTERVIEW_SCHEDULED | An interview has been arranged with the applicant. |
| OFFER_EXTENDED | The recruiter has decided to hire and has formally made an offer. The applicant response is awaited. |
| OFFER_ACCEPTED | The applicant has accepted the offer. This is a final state. |
| OFFER_DECLINED | The applicant has declined the offer. This is a final state. |
| REJECTED | The recruiter has declined to move the applicant forward. This is a final state. |
| WITHDRAWN | The applicant has withdrawn their own application. This is a final state. |

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-6.1 | The system shall support the status values SUBMITTED, UNDER_REVIEW, INTERVIEW_SCHEDULED, OFFER_EXTENDED, OFFER_ACCEPTED, OFFER_DECLINED, REJECTED and WITHDRAWN for every application. | Must |
| FR-6.2 | The system shall record every status change as an entry in a statusHistory list capturing the new status, the actor who made the change, an optional note and a timestamp. | Must |
| FR-6.3 | The system shall allow an applicant to withdraw their own application at any point before it reaches a final status. | Must |
| FR-6.4 | The system shall allow a recruiter or owner to transition an application through UNDER_REVIEW, INTERVIEW_SCHEDULED, OFFER_EXTENDED and REJECTED. | Must |
| FR-6.5 | The system shall allow only the applicant who owns an application to move it to OFFER_ACCEPTED or OFFER_DECLINED, and only from OFFER_EXTENDED. | Must |
| FR-6.6 | The system shall reject any status transition that is not permitted by the state model in Appendix A. | Must |
| FR-6.10 | The system shall transition an application from SUBMITTED to UNDER_REVIEW automatically the first time a recruiter opens its detail view. | Must |
| FR-6.7 | The system shall allow an applicant to view all of their own applications and the current status of each. | Must |
| FR-6.8 | The system shall allow company team members to view all applications submitted to their company's postings. | Must |
| FR-6.9 | The system shall prevent a company team member from viewing applications submitted to a posting another company owns. | Must |
| FR-6.11 | The system shall allow a recruiter or owner to reinstate a REJECTED application, returning it to the status it held before the rejection, with UNDER_REVIEW as the earliest. As built in version 1. | Must |
| FR-6.12 | The system shall append the reinstatement to statusHistory, keeping the rejection entry, and shall accept one reinstatement when two are attempted at once. As built in version 1. | Must |
| FR-6.13 | The system shall tell the applicant, by email and in application, that the decision on their application was withdrawn and it is being read again. As built in version 1. | Must |
| FR-6.14 | The system shall allow a recruiter to withdraw an offer that is still open by moving it from OFFER_EXTENDED to REJECTED. As built in version 1. | Should |
| FR-6.15 | The system shall generate an offer letter from a company template when an offer is extended, which the applicant accepts or declines in the existing offer flow. Phase 3. | Could |

## 3.7 Document Storage

All documents live in one private S3 bucket, separated by key prefix rather than by bucket. One bucket keeps the permission model small enough to reason about, and prefixes still give a clean separation for lifecycle rules later.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-7.1 | The system shall store all applicant and company documents in a single private S3 bucket organised by prefix, for example cvs/, transcripts/, authorization-letters/, company-verification/, certificates/ and exports/. | Must |
| FR-7.2 | The system shall grant document access only through time limited presigned URLs. | Must |
| FR-7.3 | The system shall block all public access on the document bucket and shall enable server side encryption at rest. | Must |
| FR-7.5 | The system shall issue a download presigned URL only to an actor entitled to that document, meaning the owning applicant, a member of the owning company's team, a talent partner the applicant has shared it with, or an admin. | Must |

## 3.8 Notifications

Two channels are used and they serve different audiences. Applicants get email through SES because they are not sitting in the dashboard waiting. Recruiters get SNS alerts because they need to know a new application landed without polling. Submissions are buffered through SQS so that a burst of applications, which is exactly what happens on the last day before a deadline, does not cause requests to fail.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-8.1 | The system shall send an email notification through Amazon SES to an applicant on every status change to their application. | Must |
| FR-8.2 | The system shall send an alert through Amazon SNS to the company that owns the posting when a new application is submitted to it, reaching each team member who has alerts turned on. | Must |
| FR-8.3 | The system shall buffer incoming application submissions through an SQS queue with an attached dead letter queue for failed processing. | Must |
| FR-8.4 | The system shall retry a failed submission message up to three times before moving it to the dead letter queue. | Must |
| FR-8.5 | The system shall include the posting title, the company name and the new status in every applicant notification email. | Should |
| FR-8.6 | The system shall not fail an application submission because a notification could not be delivered. | Must |
| FR-8.7 | The system shall send notifications and email in the language the recipient chose. Phase 2. | Must |
| FR-8.8 | The system shall let a user receive SMS for interview invitations and status changes, using a phone number they verified. Phase 2. | Should |

## 3.9 Admin Moderation

Administrative capability covers four things. The admin verifies companies and talent partners against their documents so that an applicant can treat a listing as meaningful, onboards a company directly when that company is not going to register itself, removes content that should not be on the platform, and keeps an eye on the platform as a whole. Hiring decisions belong to the company.
Creating a company means creating its organisation record and its first owner. The admin supplies the company details, the platform creates the owner's account and sends the contact address a temporary password, and the company arrives already verified unless the admin chooses to send it through the queue instead. Admin accounts themselves are still provisioned by hand under FR-1.3, and nothing in this section can create one.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-9.1 | The system shall allow an admin to review and either approve or reject a pending company verification request. | Must |
| FR-9.2 | The system shall allow an admin to suspend a company or an individual posting found to violate platform policy. | Must |
| FR-9.3 | The system shall allow an admin to list all companies filtered by verification status. | Must |
| FR-9.4 | The system shall record the admin who performed a verification or suspension action, together with a timestamp. | Should |
| FR-9.5 | The system shall allow an admin to view platform level counts of users, companies, postings and applications, which may be approximate. | Could |
| FR-9.6 | The system shall allow an admin to create a company and its first owner on behalf of an organisation, recording the admin who created it and sending the contact address a temporary password. | Should |
| FR-9.7 | The system shall allow an admin creating a company to mark it verified at the point of creation or to place it in the verification queue. | Should |
| FR-9.8 | The system shall append every verification and suspension decision to a history on the company rather than replacing the previous decision. | Should |
| FR-9.9 | The system shall not allow any account to be placed in the Admin group through the API. | Must |
| FR-9.10 | The system shall give admins a verification queue that shows each company's or talent partner's documents in the page, the pre-screen findings and a checklist, and records the decision against each item. Phase 1. | Must |
| FR-9.11 | The system shall keep an audit log of every admin action, showing who acted, on what, and when. Phase 1. | Should |
| FR-9.12 | The system shall give admins a queue of flagged content, fed by the fraud scan and by reports on postings, messages, portfolio items and talent partners, where each item can be released or removed. Phase 1. | Must |
| FR-9.13 | The system shall allow an admin to publish an announcement as an in application banner, an email, or both, to all users or to one user class. Phase 2. | Should |
| FR-9.14 | The system shall show admins platform metrics by city, opportunity type and month, including active postings, applications, placements and time spent in the verification queue. Phase 2. | Should |
| FR-9.15 | The system shall allow an admin to suspend a talent partner or an applicant account, recording the reason. Phase 2. | Should |

## 3.10 Company Analytics

Analytics exist at two levels because a company cares about two different questions. A single posting funnel answers whether this particular advert is working. The account level view answers whether hiring overall is going well, across every posting the company has published.
Everything here is derived from statusHistory. No separate analytics store is introduced for the MVP, and Section 8.3 records the point at which that choice would need revisiting.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-10.1 | The system shall display, for a single posting, a count of applicants at each status in the pipeline, presented as a funnel. | Must |
| FR-10.2 | The system shall display at account level aggregate figures across all of that account postings, including total applicants over a period, offer acceptance rate and distribution of applicants by opportunityType. | Must |
| FR-10.3 | The system shall compute an applicant to offer ratio per posting, to help a company identify postings attracting a poor match of candidates. | Should |
| FR-10.4 | The system shall derive time in stage and funnel figures from the statusHistory recorded on each application, computed on read for the MVP. | Must |
| FR-10.5 | The system shall scope every analytics view to the postings owned by the requesting member's company. | Must |
| FR-10.6 | The system shall give a company an applicants directory that lists each person once across all its postings, with how far they got, whether they are still in play, whether they have applied before, and who is waiting on whom. As built in version 1. | Should |
| FR-10.7 | The system shall show where each application came from, distinguishing direct applications, invitations and talent partner presentations. Phase 2. | Should |

## 3.11 Validation and Error Handling

This section is separated out because validation rules that live only inside handler code tend to drift apart from one another. Stating them once means the behaviour is consistent across every endpoint.

| Condition | System response | HTTP status |
| --- | --- | --- |
| Request carries no token or an expired token | Reject at the API Gateway authorizer before any handler runs | 401 |
| Token is valid but the group is not permitted for that route | Reject with a message that does not reveal whether the target resource exists | 403 |
| Required field missing or malformed | Return a list naming every field that failed, not only the first one | 400 |
| Required document missing for that posting | Return the full list of documents that posting requires | 400 |
| Duplicate application to the same posting | Reject and point the applicant at their existing application | 409 |
| Posting is not PUBLISHED or the deadline has passed | Reject and state which of the two conditions applied | 409 |
| Status transition not allowed by the state model | Reject and state the current status and the transitions available from it | 409 |
| Edit attempted on an application that is no longer in SUBMITTED | Reject and state that the application is already under review | 409 |
| Requested resource does not exist | Return a not found response with no further detail | 404 |
| Downstream AWS service failure | Log the full error internally, return a generic message to the client, and never expose a stack trace | 500 |

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-11.1 | The system shall validate every request payload against the expected schema before performing any write. | Must |
| FR-11.2 | The system shall return error responses in a single consistent JSON shape carrying a machine readable code and a human readable message. | Must |
| FR-11.3 | The system shall never expose internal identifiers, stack traces or AWS resource names in an error returned to a client. | Must |
| FR-11.4 | The system shall log every rejected request with enough context to diagnose it, without logging the contents of uploaded documents. | Must |

## 3.12 In Application Notification Centre

Email and SNS alone leave gaps. SES begins in sandbox mode, applicant mail routes to spam often enough to matter, and neither channel gives a user a place to look back at what they have already been told. A notification record written alongside every email closes all three.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-12.1 | The system shall record an in application notification for every event that concerns a user, including application status changes, new applications to their postings, verification outcomes and interview invitations. | Must |
| FR-12.2 | The system shall display an unread count and allow a user to mark one notification, or all of them, as read. | Must |
| FR-12.3 | The system shall write notifications independently of email delivery, so that a failure in one channel leaves the other unaffected. | Must |
| FR-12.4 | The system shall expire notifications automatically ninety days after they are created. | Should |
| FR-12.5 | The system shall show a user only their own notifications. | Must |

## 3.13 Interview Scheduling

INTERVIEW_SCHEDULED previously recorded that an interview existed without the platform arranging it. Scheduling is now part of the system. Calendar integration is delivered as an iCalendar attachment on the invitation email rather than as a synchronised calendar. An iCalendar file is understood by every common calendar application and requires no second authorisation flow per recruiter, which two way synchronisation would.
An interview belongs to the application it was arranged on, which is where a recruiter reviewing one candidate expects to find it. A company also needs the other view, which is every interview across every posting in date order, and Section 4.4 describes the two fields that make that a single query.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-13.1 | The system shall allow a recruiter to schedule an interview on an application, recording the date and time, the duration, a mode of ONSITE or ONLINE, and either an address or a meeting link. | Must |
| FR-13.2 | The system shall move the application to INTERVIEW_SCHEDULED when its first interview round is recorded. | Must |
| FR-13.3 | The system shall email both parties an invitation carrying an iCalendar attachment, so the interview can be added to any calendar application. | Must |
| FR-13.4 | The system shall allow the applicant to confirm or decline a scheduled interview. | Must |
| FR-13.5 | The system shall allow the recruiter to reschedule or cancel an interview, reissuing the invitation on each change. | Must |
| FR-13.6 | The system shall append each scheduled interview to a list on the application, so that rescheduling leaves the earlier entries intact. | Should |
| FR-13.7 | The system shall reject an interview scheduled for a time already past. | Must |
| FR-13.8 | The system shall show a company team every interview scheduled across all of its postings within a requested date range, ordered by time. | Must |
| FR-13.9 | The system shall run interviews in numbered rounds with an optional label, with one round open at a time, and shall record a status history entry for the first round only. As built in version 1. | Must |
| FR-13.10 | The system shall list interviews whose time has passed with no outcome recorded, so a company can close each one. As built in version 1. | Must |
| FR-13.11 | The system shall let interviewers score a round against criteria the company defines, and compare the scores across candidates. Phase 3. | Should |
| FR-13.12 | The system shall let a recruiter offer several time slots for a round and let the applicant choose one. Phase 3. | Could |

## 3.14 Bulk Actions and Data Export

A recruiter working through a large pipeline needs to act on many applications at once, and needs to take the pipeline out of the platform for reporting. Both operations touch a lot of records, so both are specified to behave predictably under partial failure rather than to succeed or fail as one.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-14.1 | The system shall allow a recruiter to apply one status change, with an optional shared note, to up to fifty selected applications on a posting. | Must |
| FR-14.2 | The system shall validate each application in a bulk action separately against the state model, and shall report which succeeded and which were refused rather than failing the whole request. | Must |
| FR-14.3 | The system shall place the notifications and emails arising from a bulk action on the existing queue, so the request returns without waiting for them. | Must |
| FR-14.4 | The system shall record a separate statusHistory entry for each application changed by a bulk action. | Must |
| FR-14.5 | The system shall allow a recruiter to export the applications for one posting or for the whole account as a CSV file covering posting, applicant, current status, key dates and status history. | Should |
| FR-14.6 | The system shall deliver an export as a time limited presigned download URL rather than as a response body. | Should |
| FR-14.7 | The system shall exclude applicant documents from an export, and shall restrict an export to the company that owns the postings it covers. | Must |

## 3.15 Company Team Accounts

A company is an organisation account that a team of people works in. Each person signs in with their own login and holds one role in the company. Every action on a posting or an application records the person who took it, so a company can see who rejected a candidate or scheduled an interview, and one person's access can be removed without affecting anyone else. Companies registered before version 2.0 keep their identifier, and their original login becomes the company's first owner.

| Role | What the role can do |
| --- | --- |
| Owner | Everything a recruiter can do, plus managing the company details and page, its verification documents, its team members and its talent partner mandates. |
| Recruiter | Create and manage postings, review applications, move them through the pipeline, schedule interviews, send messages, search for talent, send invitations and record internship completion. |
| Viewer | Read postings, pipelines, applications and analytics. |

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-15.1 | The system shall hold each company as an organisation record with its own identifier, separate from the logins of its team members. | Must | 1 |
| FR-15.2 | The system shall allow a person to belong to a company team with one of the roles Owner, Recruiter or Viewer. | Must | 1 |
| FR-15.3 | The system shall allow an owner to invite a person to the team by email, and shall add the person when they accept the invitation and sign in. | Must | 1 |
| FR-15.4 | The system shall allow an owner to change a member's role or remove a member, ending that member's access to the company at once. | Must | 1 |
| FR-15.5 | The system shall keep at least one owner on every company at all times. | Must | 1 |
| FR-15.6 | The system shall record the individual team member who acted on every status history entry, interview, message and export. | Must | 1 |
| FR-15.7 | The system shall convert each company registered before version 2.0 into an organisation record whose first owner is its original login, keeping its identifier, postings and applications. | Must | 1 |
| FR-15.8 | The system shall limit Viewers to reading postings, pipelines, applications and analytics. | Must | 1 |
| FR-15.9 | The system shall let a person belong to more than one company team and switch between them. | Could | 3 |

### FR-15.3 and FR-15.4 implementation status

Team invitation and membership management is implemented at Phase 1 scope:

- An Owner creates a seven-day invitation for an email address and an assigned
  team role.
- The invitation stores a SHA-256 token hash, organisation identifier, invited
  email, role, lifecycle status and expiry. The raw cryptographically random
  token is sent through SES and is not stored.
- Acceptance requires a signed-in Cognito account whose email matches the invited
  address. A reused or expired invitation is refused, and a successful acceptance
  adds the member with the invited role.
- An Owner may change an active member's role or remove the member.
- Removal and role changes update the live membership row. The next protected
  request no longer grants a removed member access or a Viewer write access.
- The last Owner cannot be removed or demoted.

## 3.16 Company Verification Documents

Verification rests on the documents a registered business in Cameroon holds. A company provides its RCCM and NIU details with copies of the documents, and evidence of its address. An admin reviews them with help from an automatic pre-screen and approves the company. A verified company that also shows a current tax compliance certificate, and whose legal representative an admin has identified, earns a Trusted badge. The exact list of mandatory documents is confirmed in decision 8.8.

| Document | What it shows | Issued by |
| --- | --- | --- |
| RCCM certificate and number | The business is registered under OHADA as a sole trader, SARL, SA or SAS. | Trade register, through the CFCE at creation |
| NIU attestation or taxpayer card | The business is registered with the tax administration. | Directorate General of Taxes |
| Attestation de conformité fiscale (ACF) | Tax filings and payments are up to date. | Directorate General of Taxes, online |
| Location plan, lease, or recent ENEO or Camwater bill | The business has a physical address. | The business, its landlord or the utility |
| National identity card or passport of the legal representative | A named, accountable person stands behind the company. | The State |

Universities, associations and public bodies hold different documents, such as an authorisation or a creation decree, and are checked against a checklist of their own.

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-16.1 | The system shall ask a registering company for its RCCM number and NIU, with uploaded copies of the RCCM certificate and the NIU attestation or taxpayer card. | Must | 1 |
| FR-16.2 | The system shall ask a registering company for evidence of its address: a location plan, a lease, or a recent ENEO or Camwater bill. | Must | 1 |
| FR-16.3 | The system shall store verification documents under the company-verification/ prefix, readable only by admins and the company's owners. | Must | 1 |
| FR-16.4 | The system shall pre-screen each verification document as it arrives, extracting the company name and registration numbers and flagging any that differ from the registration form. | Should | 1 |
| FR-16.5 | The system shall mark a company VERIFIED once an admin has reviewed its documents and approved it. | Must | 1 |
| FR-16.6 | The system shall award the Trusted badge to a verified company that provides a current ACF and whose legal representative's identity an admin has checked. | Should | 2 |
| FR-16.7 | The system shall record the date of the ACF provided and remove the Trusted badge when the ACF is no longer current. | Should | 2 |
| FR-16.8 | The system shall apply a separate checklist to universities, associations and public bodies, accepting their own registration or creation documents. | Should | 2 |
| FR-16.9 | The system shall delete verification documents ninety days after the admin decision, keeping a record of each item checked, by whom and when. | Must | 1 |
| FR-16.10 | The system shall delete an identity document image as soon as the admin records the identity check. | Must | 2 |

### FR-16.1 to FR-16.3 implementation status

Company registration stores required `rccmNumber` and `niu` strings on the
Companies item. Each must be non-blank and no longer than 100 characters.
Domain-specific number formats and evidence validity periods remain open under
decision 8.8.

Verification uploads are restricted to these document types:
`RCCM_CERTIFICATE`, `NIU_ATTESTATION`, `NIU_TAXPAYER_CARD`,
`ADDRESS_LOCATION_PLAN`, `ADDRESS_LEASE`, `ADDRESS_ENEO_BILL` and
`ADDRESS_CAMWATER_BILL`. Accepted file extensions are PDF, DOC, DOCX, JPG,
JPEG and PNG, with the matching MIME type required. Files must be from 1 byte
through 10 MiB.

An Owner receives a presigned PUT URL for a generated key in the form
`company-verification/<companyId>/<documentType>/<uuid>-<safeFileName>`.
The URL binds the content type and byte length and expires after 15 minutes.
The browser uploads directly to the private documents bucket. A successful
upload is confirmed by the API, which checks the stored object's type and size.
The API returns no raw S3 key or public object URL.

An Owner may upload, list and request a short-lived presigned GET URL for their
company's verification documents. Platform Admins may list and read them.
Backend authorization rejects Recruiters, Viewers and non-members. The GET URL
expires after five minutes. Unauthenticated requests receive 401; authenticated
users without the required role or membership receive 403.

The Companies item stores `verificationStatus` as
`PENDING_VERIFICATION`, `VERIFIED`, `REJECTED` or `SUSPENDED`. A separate
VerificationDocuments table stores each file's metadata and lifecycle:
`PENDING_UPLOAD` or `UPLOADED`, with retention states `PENDING_DELETION` and
`DELETED`. New table and company attributes are provisioned through CDK; no
destructive migration is required for existing company records.

### FR-16.5 and FR-9.10 implementation status

The Admin verification queue lists company and talent-partner submissions,
shows each submitted item, its pre-screen state and findings, and provides an
item checklist. PDF and image evidence is previewed in the page. Other accepted
file types are available through a short-lived, private read URL. An Admin
records an `APPROVED` or `REJECTED` decision for every submitted item, with an
optional note. Item records store `reviewDecision`, `reviewNote`, `reviewedBy`
and `reviewedAt`.

Company status values are `PENDING_VERIFICATION`, `VERIFIED`, `REJECTED` and
`SUSPENDED`. The company moderation history records the Admin, overall decision,
reason and timestamp. Item decisions, retention dates and the overall company
decision are committed in one DynamoDB transaction. Company approval requires
RCCM evidence, NIU evidence, address evidence and an `APPROVED` decision for
every submitted document. An overall rejection requires a reason. A rejected
company may add evidence and becomes `VERIFIED` after a later complete approval
review. Each company can register up to 99 verification documents so its
decision and every item update fit in one DynamoDB transaction.

Talent partners use the same status values and review audit fields. Agencies
provide RCCM, NIU and address evidence, independent recruiters provide a
professional reference and receive an Admin identity checklist item, and
placement offices provide an institutional letter. Admin item decisions and the
overall partner outcome are committed in one DynamoDB transaction. Rejected
partners may add evidence and receive `VERIFIED` after a later complete
approval.

Each item begins with pre-screen status `NOT_RUN` and an empty findings list.
The Admin queue displays that status while document extraction is deferred.
The route handlers require the Admin group for review operations.

Posting creation remains available as a draft before verification. Every
transition that publishes a posting requires the owning company to be
`VERIFIED`; pending and rejected companies receive 403, including when
reopening a closed posting.

## 3.17 CV Parsing and Profile Auto-fill

When an applicant uploads a CV, the system reads it and identifies the skills, education, work experience and languages it contains. The applicant sees these as suggestions for their profile and keeps the ones they want, which saves typing on a phone. Recruiters see the same summary beside the application. Each stored CV is parsed once, and the result is reused wherever that CV is attached.

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-17.1 | The system shall extract text from each uploaded CV in PDF, DOC or DOCX format and identify skills, education, work experience and languages. | Must | 1 |
| FR-17.2 | The system shall read scanned and image based CVs through optical character recognition. | Should | 1 |
| FR-17.3 | The system shall parse each stored CV once and reuse the result for every application that attaches it. | Must | 1 |
| FR-17.4 | The system shall offer the parsed details to the applicant as suggestions, saving to the profile only those the applicant accepts. | Must | 1 |
| FR-17.5 | The system shall parse CVs written in English and in French. | Must | 1 |
| FR-17.6 | The system shall parse in the background, completing the upload without waiting for the result. | Must | 1 |
| FR-17.7 | The system shall show the recruiter the parsed summary of skills, education and experience on each application. | Should | 1 |

## 3.18 AI Assistance

AI helps every user class do the slow parts of their work, and a person always makes the decision. Every AI result is labelled as a suggestion, explains itself against the posting, and records the model and prompt that produced it. An applicant can turn AI scoring off and is treated exactly as before.

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-18.1 | The system shall give each application a match score from 0 to 100 against its posting, with up to three strengths and three gaps, each tied to a posting field such as skills, experience level or required documents. | Must | 1 |
| FR-18.2 | The system shall let recruiters sort and filter a pipeline by match score. | Must | 1 |
| FR-18.3 | The system shall label every AI result in the interface as an AI suggestion. | Must | 1 |
| FR-18.4 | The system shall change an application's status only on the action of a person. | Must | 1 |
| FR-18.5 | The system shall send the model the posting and the parsed CV content only, leaving out the applicant's name, gender, age, photograph and school name. | Must | 1 |
| FR-18.6 | The system shall let an applicant opt out of AI scoring, showing their applications unscored and handling them in every other way as usual. | Must | 1 |
| FR-18.7 | The system shall record the model identifier, the prompt version and the time with every AI result. | Must | 1 |
| FR-18.8 | The system shall draft a complete posting from a recruiter's short notes, suggesting the opportunity type and document requirements, for the recruiter to edit before saving. | Should | 1 |
| FR-18.9 | The system shall scan each posting before publication for signs of fraud, such as fees asked of applicants, contact only through outside messaging apps, or implausible pay, and shall hold a flagged posting in the admin queue until an admin releases it. | Must | 1 |
| FR-18.10 | The system shall show an applicant, before they submit, how the chosen CV matches the posting and what appears to be missing, keeping submission available throughout. | Should | 2 |
| FR-18.11 | The system shall suggest interview questions for a scheduled round, drawn from the posting and the applicant's parsed CV. | Could | 2 |
| FR-18.12 | The system shall draft constructive feedback when an application is rejected, sent only after a recruiter edits or approves it. | Could | 2 |
| FR-18.13 | The system shall keep every feature available when the AI service is unavailable, showing results as pending until it returns. | Must | 1 |

## 3.19 Talent Partner Accounts

A talent partner is a person or organisation whose work is connecting candidates with companies: an independent recruiter, an agency or a university placement office. A talent partner represents applicants who have agreed to it, presents them to postings, and follows the hiring of companies that have granted it a mandate. Applicants use the platform free of charge, whoever introduces them.

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-19.1 | The system shall let a talent partner register as an independent recruiter, an agency or a university placement office, and place it in the TalentPartners group. | Must | 2 |
| FR-19.2 | The system shall verify a talent partner before it can act: company documents for an agency, an identity check and a professional reference for an independent recruiter, and an institutional letter for a placement office. | Must | 2 |
| FR-19.3 | The system shall let a talent partner invite an applicant to its roster, adding the applicant once they accept, and shall let the applicant leave the roster at any time. | Must | 2 |
| FR-19.4 | The system shall show a talent partner a roster member's applications only while the applicant chooses to share them. | Must | 2 |
| FR-19.5 | The system shall let a talent partner present a roster member for a published posting, reaching the company once the applicant confirms. | Must | 2 |
| FR-19.6 | The system shall show on a presented application which talent partner presented it. | Must | 2 |
| FR-19.7 | The system shall let a company owner grant a talent partner a mandate for one posting or for all of the company's hiring, and end it at any time. | Must | 2 |
| FR-19.8 | The system shall let a talent partner with a mandate follow the pipeline of the postings it covers, read only, and present candidates to them. | Must | 2 |
| FR-19.9 | The system shall let a talent partner with a mandate draft postings for the company, published once a company owner or recruiter approves them. | Should | 3 |
| FR-19.10 | The system shall let a company block a talent partner from presenting to it. | Must | 2 |
| FR-19.11 | The system shall keep every applicant facing service free of charge and let an applicant report a talent partner who asks them for payment. | Must | 2 |
| FR-19.12 | The system shall show a talent partner its placements, time to hire and outcomes by company. | Should | 3 |

## 3.20 Application Messaging

Each application carries its own conversation between the applicant and the company team, opened once the company has started reviewing it. Messages stay with the application, so the whole exchange is on the record next to the documents and the history.

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-20.1 | The system shall open a message thread on an application when it reaches UNDER_REVIEW. | Must | 2 |
| FR-20.2 | The system shall let the applicant and the company team read and post in the thread, and a presenting talent partner where the applicant has agreed. | Must | 2 |
| FR-20.3 | The system shall deliver a message within two seconds to participants who are online, and through a notification to those who are not. | Should | 2 |
| FR-20.4 | The system shall accept text messages up to two thousand characters, with links. | Must | 2 |
| FR-20.5 | The system shall make a thread read only thirty days after the application reaches a final status. | Must | 2 |
| FR-20.6 | The system shall let any participant report a message to the admin queue. | Must | 2 |
| FR-20.7 | The system shall let recruiters save message templates and send one message to several applicants on a posting. | Could | 3 |

## 3.21 Talent Discovery and Invitations

Applicants who choose to be found can be searched by verified companies, which can then invite them to apply. Contact details stay private until the applicant responds, and the number of invitations a company can send is capped.

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-21.1 | The system shall let an applicant mark their profile as open to opportunities, visible to verified companies only, starting switched off. | Must | 2 |
| FR-21.2 | The system shall let recruiters at verified companies search open profiles by skills, field of study, city, degree level and availability. | Must | 2 |
| FR-21.3 | The system shall show search results as profile summaries, revealing contact details once the applicant responds to an invitation. | Must | 2 |
| FR-21.4 | The system shall let a recruiter invite a discovered applicant to apply to a published posting, notifying the applicant in application and by email. | Must | 2 |
| FR-21.5 | The system shall allow each company up to twenty invitations a day. | Must | 2 |
| FR-21.6 | The system shall let an applicant decline an invitation and block a company from inviting them again. | Should | 2 |
| FR-21.7 | The system shall let recruiters keep a talent pool of past applicants who agreed to it, and invite them to later postings. | Should | 3 |

## 3.22 Internship Completion and Certificates

For internships, hiring is the start of the record. Once an offer is accepted, the company records the placement, evaluates the intern at the end, and the system issues a certificate that anyone can check online. Universities can be given access to the evaluation, which they need for grading.

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-22.1 | The system shall create a placement for an internship application when it reaches OFFER_ACCEPTED, holding the start and end dates. | Must | 2 |
| FR-22.2 | The system shall move a placement through the lifecycle in Appendix A.2. | Must | 2 |
| FR-22.3 | The system shall let the company record an end of internship evaluation covering attendance, skills, conduct, an overall rating and comments. | Must | 2 |
| FR-22.4 | The system shall issue a PDF certificate for an evaluated placement, with a unique code and a QR code linking to a public verification page, stored under certificates/. | Must | 2 |
| FR-22.5 | The system shall show on the public verification page the intern's name, the company, the role, the dates and the issue date. | Must | 2 |
| FR-22.6 | The system shall let the intern give their university supervisor access to the evaluation. | Should | 2 |
| FR-22.7 | The system shall let the company revoke a certificate issued in error, after which the verification page shows it as revoked. | Should | 2 |
| FR-22.8 | The system shall attach a school's own evaluation form to the placement when the school provides one. | Could | 3 |

## 3.23 Profile Portfolio

The portfolio lets applicants show what they have built: projects, repositories and certificates. Recruiters see it on the application and in discovery results.

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-23.1 | The system shall let an applicant add portfolio items to their profile: projects with a title, description and link, code repositories, and certificates as a file or a link. | Should | 3 |
| FR-23.2 | The system shall show the portfolio to recruiters on the application and in discovery results. | Should | 3 |
| FR-23.3 | The system shall add each Offerline completion certificate to the intern's portfolio, marked as verified. | Could | 3 |
| FR-23.4 | The system shall let a recruiter report a portfolio item to the admin queue. | Should | 3 |

## 3.24 Language

Cameroon is bilingual, and so are its companies, students and CVs. The whole interface and every message the system sends are available in English and French.

| ID | Requirement | Priority | Phase |
| --- | --- | --- | --- |
| FR-24.1 | The system shall present the interface in English or French, as each user chooses, remembering the choice. | Must | 2 |
| FR-24.2 | The system shall write notifications and email in the recipient's chosen language. | Must | 2 |
| FR-24.3 | The system shall let a recruiter add a second language version of a posting, shown to applicants who chose that language. | Could | 3 |

## 3.25 Use Cases

The use cases below describe the main interactions end to end. They are written here in text form, and they are the direct input to the sequence diagrams listed in Appendix D. Figure 3.1 shows every use case and actor for version 2.0. Each one names its actor, what has to be true before it starts, the normal path, and the ways it can go wrong.
Figure 3.1: Use case diagram, SRS v2.0

#### UC-01: Applicant registers and signs in

| Element | Detail |
| --- | --- |
| Primary actor | Applicant |
| Precondition | The user has a valid email address or a Google account. |
| Main flow | The user chooses to sign up. They either supply an email and password or choose Google sign in. Cognito creates the account and places it in the Applicant group. On first authenticated request, the system creates a Users record keyed on the Cognito subject identifier. The user lands on the applicant dashboard. |
| Alternate flow | If the email is already registered, the system reports this and offers sign in instead. If Google federation fails, the user is returned to the sign in screen with the reason. |
| Postcondition | An authenticated session exists and a Users record is present. |
| Requirements | FR-1.1, FR-1.2, FR-1.6 |

#### UC-02: A person registers a company and awaits verification

| Element | Detail |
| --- | --- |
| Primary actor | Company owner |
| Secondary actor | Admin |
| Precondition | The company is not yet registered. |
| Main flow | A person signs up and registers a company, supplying its name, contact email, website URL, office address, Google Maps link, RCCM number and NIU, and uploads the registration documents and address evidence. The system validates the URL format, creates the company with status PENDING_VERIFICATION, makes the person its first owner and places them in the Recruiters group. The documents are pre-screened. The admin reviews the documents against the checklist and approves the company. The company becomes VERIFIED and its owners are notified by email. |
| Alternate flow | The admin rejects the request and the owners are told why. The pre-screen flags a mismatch and the admin asks for a corrected document. If the website URL is malformed, the registration is rejected before any record is created. |
| Postcondition | The company is either verified and able to publish, or still pending. |
| Requirements | FR-3.1, FR-3.3, FR-3.4, FR-3.6, FR-3.7, FR-9.1, FR-9.10, FR-16.1 to FR-16.5 |

#### UC-03: A recruiter publishes a posting

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Precondition | The recruiter's company is in VERIFIED status. |
| Main flow | The recruiter creates a posting, selecting the opportunity type, work modality, title, description, required documents and an optional deadline. The posting is saved as DRAFT. The recruiter then publishes it. The system confirms the owning company is verified, scans the posting for signs of fraud, and moves it to PUBLISHED, at which point it appears in applicant listings. |
| Alternate flow | If the company is not verified, publication is refused and the posting stays in DRAFT. If the fraud scan flags the posting, it waits for an admin to release it. If the deadline given is already in the past, the submission is rejected. |
| Postcondition | A PUBLISHED posting is visible to applicants, or the posting remains a draft. |
| Requirements | FR-4.1, FR-4.2, FR-4.4, FR-4.5, FR-4.6, FR-18.9 |

#### UC-04: Applicant submits an application

| Element | Detail |
| --- | --- |
| Primary actor | Applicant |
| Precondition | The applicant is signed in and the target posting is PUBLISHED and within its deadline. |
| Main flow | The applicant opens the posting and the form renders only the fields and attachments that opportunity type requires. The applicant uploads a CV written for this posting, or reuses an earlier one, and supplies the posting specific documents. Each upload uses a presigned URL and goes straight to S3. The applicant submits the form carrying the resulting object keys. The system validates completeness, confirms no earlier application exists for that posting, writes the Applications record with status SUBMITTED and the first statusHistory entry, and places a message on the SQS queue. A recruiter alert is published through SNS and a confirmation email is sent through SES. |
| Alternate flow | A missing required document is rejected with the full list of what is needed. A second application to the same posting is rejected and the applicant is shown the one they already have. An expired presigned URL causes the upload to fail and the client requests a fresh one. |
| Postcondition | An application exists in SUBMITTED status and the recruiter has been alerted. |
| Requirements | FR-5.1 to FR-5.9, FR-8.2, FR-8.3 |

#### UC-05: A recruiter advances an application through the pipeline

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Precondition | An application exists against a posting owned by the recruiter's company. |
| Main flow | The recruiter opens the application, reviews the attached documents through download presigned URLs, and sets a new status with an optional note. The system checks the transition is permitted, appends an entry to statusHistory, updates the current status, and sends the applicant a notification email. |
| Alternate flow | A transition not permitted by the state model is refused with the list of valid next statuses. A member of another company is refused access entirely. |
| Postcondition | The application carries a new status and one more history entry. |
| Requirements | FR-6.2, FR-6.4, FR-6.6, FR-6.8, FR-6.9, FR-7.5, FR-8.1 |

#### UC-06: Applicant responds to an offer

| Element | Detail |
| --- | --- |
| Primary actor | Applicant |
| Precondition | The application is in OFFER_EXTENDED status. |
| Main flow | The applicant opens the application and chooses to accept or decline. The system records OFFER_ACCEPTED or OFFER_DECLINED, appends the history entry, and notifies the recruiter. |
| Alternate flow | If the application is not in OFFER_EXTENDED, the action is unavailable and the request is refused if attempted directly. |
| Postcondition | The application is in a final status. |
| Requirements | FR-6.5, FR-6.6 |

#### UC-07: An admin suspends a company

| Element | Detail |
| --- | --- |
| Primary actor | Admin |
| Precondition | The company is in VERIFIED status. |
| Main flow | The admin reviews a reported company and suspends it. The company status becomes SUSPENDED and every PUBLISHED posting belonging to it is unpublished in the same operation. |
| Alternate flow | The admin suspends a single posting instead, leaving the company verified. |
| Postcondition | The offending content is no longer reachable by applicants. |
| Requirements | FR-3.5, FR-9.2, FR-9.4 |

#### UC-08: A company team member reviews analytics

| Element | Detail |
| --- | --- |
| Primary actor | Company team member |
| Precondition | The company is verified and has at least one posting. |
| Main flow | The recruiter opens the analytics view. The system queries applications by the company's postings, derives the funnel counts and time in stage figures from statusHistory, and presents posting level and account level views. |
| Alternate flow | Where an account has no applications yet, the view renders empty rather than failing. |
| Postcondition | No state changes. This use case is read only. |
| Requirements | FR-10.1 to FR-10.5 |

#### UC-09: An owner adds a member to the company team

| Element | Detail |
| --- | --- |
| Primary actor | Company owner |
| Precondition | The owner's company exists. The invitee has an email address. |
| Main flow | The owner enters the invitee's email and chooses a role. The system records the invitation and emails a link. The invitee signs up or signs in, accepts, and joins the team in the Recruiters group with the chosen role. The owner sees the new member in the team list. |
| Alternate flow | The invitation expires after seven days unused. The owner removes a member, whose access ends at once. The last owner cannot be removed or demoted. |
| Postcondition | The company has one more member, or one fewer. |
| Phase | 1 |
| Requirements | FR-15.2 to FR-15.5 |

#### UC-10: A recruiter ranks applications with match scores

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Secondary actor | AI service |
| Precondition | A posting has applications whose CVs have been parsed. |
| Main flow | When an application arrives, the system parses its CV, scores it against the posting and records the strengths and gaps. The recruiter opens the pipeline, sorts it by match score, opens the top applications and reads the reasons behind each score next to the documents. The recruiter decides who to move forward. |
| Alternate flow | The applicant opted out of AI scoring and the application is shown unscored. The AI service is unavailable and scores show as pending. |
| Postcondition | Scores are recorded with their model and prompt versions. No status changed without the recruiter. |
| Phase | 1 |
| Requirements | FR-17.1 to FR-17.7, FR-18.1 to FR-18.7, FR-18.13 |

#### UC-11: A talent partner presents a candidate

| Element | Detail |
| --- | --- |
| Primary actor | Talent partner |
| Secondary actor | Applicant |
| Precondition | The talent partner is verified. The applicant is on its roster. The posting is published. |
| Main flow | The talent partner chooses a roster member and a posting and presents the candidate with a short note. The applicant receives the request, chooses the CV and documents, and confirms. The application reaches the company marked with the presenting partner, and the partner follows its progress while the applicant shares it. |
| Alternate flow | The applicant declines and nothing reaches the company. The applicant already applied to the posting and the presentation is refused. The company has blocked the partner and the presentation is refused. |
| Postcondition | A presented application exists in SUBMITTED, or nothing changed. |
| Phase | 2 |
| Requirements | FR-5.16, FR-19.3 to FR-19.6, FR-19.10 |

#### UC-12: An owner grants a talent partner a mandate

| Element | Detail |
| --- | --- |
| Primary actor | Company owner |
| Secondary actor | Talent partner |
| Precondition | Both the company and the talent partner are verified. |
| Main flow | The owner finds the talent partner, chooses one posting or all hiring, and grants the mandate. The talent partner is notified and can now follow the covered pipelines, read only, and present candidates to them. |
| Alternate flow | The owner ends the mandate and the partner's access ends at once. |
| Postcondition | An active mandate exists, or it has ended. |
| Phase | 2 |
| Requirements | FR-19.7, FR-19.8 |

#### UC-13: An applicant and a company exchange messages

| Element | Detail |
| --- | --- |
| Primary actor | Applicant or recruiter |
| Precondition | The application has reached UNDER_REVIEW. |
| Main flow | Either side opens the application and writes a message. The other side receives it within two seconds when online, or as a notification when not. Both see the whole thread beside the application. |
| Alternate flow | A participant reports a message and it goes to the admin queue. The application reached a final status more than thirty days ago and the thread is read only. |
| Postcondition | The message is stored with the application. |
| Phase | 2 |
| Requirements | FR-20.1 to FR-20.6 |

#### UC-14: A recruiter finds an applicant and invites them to apply

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Secondary actor | Applicant |
| Precondition | The company is verified and the applicant's profile is open to opportunities. |
| Main flow | The recruiter searches by skills, field of study and city, opens a profile summary and invites the applicant to a published posting. The applicant is notified, opens the posting and applies through the usual flow. |
| Alternate flow | The company has used its twenty invitations for the day and the invitation is refused. The applicant declines or blocks the company. |
| Postcondition | An invitation exists, and possibly an application. |
| Phase | 2 |
| Requirements | FR-21.1 to FR-21.6 |

#### UC-15: A company completes an internship and issues a certificate

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Secondary actor | Intern, university supervisor |
| Precondition | An internship application reached OFFER_ACCEPTED and a placement exists. |
| Main flow | The recruiter confirms the start, and later the end, of the internship, then completes the evaluation. The system issues the certificate with its code and QR code, emails it to the intern, and makes the public verification page available. The intern shares the evaluation with their university supervisor. |
| Alternate flow | The internship ends early and the placement records it. The company revokes a certificate issued in error. |
| Postcondition | The placement is EVALUATED and a certificate exists. |
| Phase | 2 |
| Requirements | FR-22.1 to FR-22.7 |

#### UC-16: A recruiter reinstates a rejected application

| Element | Detail |
| --- | --- |
| Primary actor | Recruiter |
| Precondition | The application is REJECTED and belongs to the recruiter's company. |
| Main flow | The recruiter opens the reject bin on the pipeline, chooses the application and reinstates it with an optional note. The system restores the stage it had reached, UNDER_REVIEW at the earliest, appends the reinstatement to the history, returns an interview still ahead to the calendar, and tells the applicant the decision was withdrawn. |
| Alternate flow | The application is no longer rejected, because another recruiter reinstated it first, and the request is refused with that reason. |
| Postcondition | The application is live again, with the rejection and the reinstatement both in its history. |
| Phase | Version 1, as built |
| Requirements | FR-6.11 to FR-6.13 |

# 4. Data Model

The system uses fifteen DynamoDB tables: the five built in version 1, described in Sections 4.1 to 4.5 with their version 2 additions, and ten added by version 2, described in Sections 4.6 to 4.14. Each has its own partition key and, where a query cannot be served by that key, a global secondary index. Section 4.15 lists every access pattern the application needs and names the key or index that serves it, which is the check that tells you whether the design actually holds up.

## 4.1 Users Table

This table holds every person who signs in: applicants, company team members, talent partners and admins. Companies are held in the Companies table and their teams in the Members table.

| Attribute | Type | Notes |
| --- | --- | --- |
| userId (PK) | String | The Cognito subject identifier. Never generated by the application. |
| email | String | User email address, also used as the SES destination. |
| role | String | APPLICANT, RECRUITER, PARTNER or ADMIN. Mirrors Cognito group membership for convenience on read. |
| fullName | String | Display name shown to recruiters and admins. |
| phone | String, optional | Contact number. |
| skills | List of String, optional | Free text skill tags on the applicant profile. |
| profilePicUrl | String, optional | S3 object key, not a public URL. |
| cvs | List of Map | Every CV the applicant has uploaded, each holding cvId, label, s3Key and uploadedAt. The ten most recent are offered for reuse. |
| academicInfo | Map, optional | Holds schoolName, fieldOfStudy and degreeLevel. |
| transcriptS3Key | String, optional | S3 object key of the academic transcript, reused across applications. |
| preferredLanguage | String | EN or FR. Version 2. |
| consents | Map | discoverable, representation and aiScoring flags, each with the time it was set. Version 2. |
| openToOpportunities | Map, optional | Availability, cities and fields used by talent search. Present only while discoverable. Version 2. |
| portfolio | List of Map, optional | Each item holds itemId, kind, title, description, link and an optional file key. Version 2. |
| blockedCompanies | List of String, optional | Companies the applicant has blocked from inviting them. Version 2. |
| createdAt | String | ISO-8601 timestamp of first sign in. |

Role is stored here for convenience when rendering lists, but it is never the basis of an authorisation decision. Authorisation always comes from the group claims in the token, because a value in a table can be stale and a token claim cannot. The cvs list is append only and holds pointers to objects that already exist, so it is an index for the interface rather than a versioning structure.

## 4.2 Companies Table

| Attribute | Type | Notes |
| --- | --- | --- |
| companyId (PK) | String | Unique company identifier. For a company registered before version 2.0 it equals the Cognito subject identifier of its original login, now its first owner. |
| companyName | String | Registered company name. |
| contactEmail | String | Destination for verification and alert email. |
| companyWebsiteUrl | String | Validated HTTPS company website, shown to applicants for verification. |
| officeAddress | String, optional | Plain text address. |
| googleMapsUrl | String, optional | Direct Google Maps share link. |
| verificationStatus | String | PENDING_VERIFICATION, VERIFIED, REJECTED or SUSPENDED. GSI partition key on VerificationStatusIndex. |
| verifiedBy | String, optional | userId of the admin who approved the company. |
| verifiedAt | String, optional | ISO-8601 timestamp of approval. |
| logoKey | String, optional | S3 key of the company logo. |
| rccmNumber, niu | String | Registration numbers, required for new registrations. Existing records may predate these attributes. Version 2. |
| trusted | Map, optional | acfDate and representativeCheckedAt, present while the Trusted badge applies. Version 2. |
| page | Map, optional | Description, photo keys, benefits and testimonials for the company page. Version 2. |
| moderationHistory | List of Map | Every verification and suspension decision with the admin and the time. |
| createdAt | String | ISO-8601 timestamp of registration. |

VerificationStatusIndex exists so the admin moderation queue can fetch every pending account directly instead of scanning the table. It is a small index but it is the difference between an admin screen that stays fast and one that degrades as the platform grows.
The company's RCCM and NIU are stored on this item. Verification document
metadata and object keys are stored separately in the Verification Documents
table, keyed by company and document.

## 4.3 Jobs Table

| Attribute | Type | Notes |
| --- | --- | --- |
| jobId (PK) | String | Unique posting identifier. |
| companyId | String | The owning company. GSI partition key on CompanyIndex. |
| title | String | Position title. |
| description | String | Full posting description. |
| opportunityType | String | FULL_TIME_JOB, PROFESSIONAL_INTERNSHIP or ACADEMIC_INTERNSHIP. GSI partition key on OpportunityTypeIndex. |
| workModality | String | ONSITE, HYBRID or REMOTE. |
| postingStatus | String | DRAFT, PUBLISHED, CLOSED or EXPIRED. GSI partition key on PostingStatusIndex, sorted by createdAt. |
| applicationDeadline | String, optional | ISO-8601 date. Drives automatic expiry. |
| duration | String, optional | Placement period for internships, for example 3_MONTHS. |
| documentRequirements | List of Map | What this posting asks for. Each entry holds key, label and a required flag. Pre filled from the opportunity type, then adjusted by the recruiter. |
| salary | Map, optional | Holds min, max, currency, period and a disclosed flag. |
| city | String, optional | Location city, used for filtering. |
| country | String, optional | Location country. |
| experienceLevel | String, optional | For example ENTRY, MID or SENIOR. |
| openings | Number, optional | Number of positions available. |
| startDate | String, optional | ISO-8601 expected start date. |
| skills | List of String, optional | Skills the posting asks for. |
| additionalDetails | List of Map, optional | Recruiter supplied label and value pairs for details the standard fields do not cover. |
| createdAt | String | ISO-8601 timestamp. |

Company website and Google Maps details are not copied onto the posting. They are read from the Companies table at display time. Duplicating them would mean a company that corrects its website leaves stale links on every posting it has ever created, which defeats the point of showing the link at all.
The typed optional fields above exist so that applicants can filter on them. additionalDetails is deliberately untyped and is displayed rather than filtered, because an index cannot be built over keys the system does not know in advance.

## 4.4 Applications Table

The interviews list holds every interview scheduled against the application, appended rather than replaced, so a reschedule leaves the earlier entry readable.

| Attribute | Type | Notes |
| --- | --- | --- |
| applicationId (PK) | String | Unique submission identifier. |
| applicantId | String | GSI partition key on ApplicantIndex. |
| jobId | String | GSI partition key on JobIndex. |
| companyId | String | Denormalised from the posting so account wide analytics do not need a second lookup per application. |
| opportunityType | String | Denormalised from the posting so the analytics breakdown by type can be computed in one pass. |
| status | String | Current status. See Section 3.6. |
| statusHistory | List of Map | Each entry holds status, changedBy, note and timestamp. |
| interviews | List of Map, optional | Each entry holds interviewId, round, roundLabel, scheduledAt, durationMinutes, mode, locationOrLink, state and proposedBy. |
| documents | Map | The exact object keys submitted with this application, for example cvS3Key, transcriptS3Key and schoolAuthS3Key. Once written they are never changed. |
| coverLetter | String, optional | Free text cover letter where the opportunity type requires one. |
| appliedAt | String | ISO-8601 timestamp of submission. |
| lastEditedAt | String, optional | ISO-8601 timestamp of the most recent edit made while the application was still in SUBMITTED. |
| presentedBy | String, optional | partnerId of the talent partner who presented the application. Version 2. |
| source | String | DIRECT, INVITATION or PRESENTATION. Version 2. |
| matchScore | Number, optional | Copied from the Analyses table so a pipeline can be sorted without a second read. Version 2. |
| nextInterviewAt | String, optional | ISO-8601 time of the earliest interview still ahead. Sort key on CompanyInterviewIndex. Present only while such an interview exists. |
| nextInterview | Map, optional | A copy of that interview holding interviewId, scheduledAt, durationMinutes, mode, locationOrLink and state, so a calendar row needs no second read. |

Two fields on this table, companyId and opportunityType, are copied from the posting at submission time. This is a deliberate denormalisation. Without it, producing the account level analytics in FR-10.2 would need a read of the Jobs table for every application in the result set, which is exactly the kind of cost that is invisible during a demo and painful in production. The copied values are safe to duplicate because neither one ever changes for an existing posting.
The two interview fields work differently and are worth reading as a pair. They are written only while the application has an interview still ahead of it, which makes CompanyInterviewIndex sparse: a row joins the index when an interview is scheduled and leaves it when that interview is cancelled, declined, passes, or the application reaches a final status. The index therefore holds the calendar and nothing else. The copied interview is safe to hold because it is rewritten by the same call that changes the list it came from.

## 4.5 Notifications Table

| Attribute | Type | Notes |
| --- | --- | --- |
| userId (PK) | String | The recipient. Partition key, so a user notification list is one query. |
| createdAt (SK) | String | ISO-8601 timestamp. Sort key, so the newest notifications return first. |
| notificationId | String | Unique identifier used when marking a single notification as read. |
| type | String | For example STATUS_CHANGE, NEW_APPLICATION, VERIFICATION_RESULT or INTERVIEW. |
| message | String | The text shown to the user. |
| link | String, optional | Where the notification points in the dashboard. |
| read | Boolean | Whether the user has seen it. |
| expiresAt | Number | Epoch seconds. DynamoDB TTL attribute, set ninety days out. |

This is the one table with a composite key. A notification list is always read as all notifications for one user, newest first, which a partition key and sort key serve directly without an index. TTL removes old rows without any scheduled job.

## 4.6 Members Table

One row per person per company team. Two keys, so a company's team is one query and a person's companies are one index query.

| Attribute | Type | Notes |
| --- | --- | --- |
| companyId (PK) | String | The company. |
| userId (SK) | String | The member. GSI partition key on UserMembershipIndex. |
| role | String | OWNER, RECRUITER or VIEWER. |
| status | String | INVITED, ACTIVE or REMOVED. |
| invitedEmail | String | Where the invitation was sent. |
| invitedBy | String | userId of the owner who invited them. |
| joinedAt | String, optional | ISO-8601 time the invitation was accepted. |
| expiresAt | Number, optional | Epoch seconds. TTL on unaccepted invitations, seven days out. |

## 4.7 Partners Table

| Attribute | Type | Notes |
| --- | --- | --- |
| partnerId (PK) | String | The talent partner's Cognito subject identifier. |
| partnerType | String | INDEPENDENT, AGENCY or PLACEMENT_OFFICE. |
| displayName | String | Name shown to applicants and companies. |
| organisation | String, optional | Agency or institution name. |
| verificationStatus | String | As for companies. GSI partition key on PartnerVerificationIndex. |
| verificationItems | List of Map | Documents provided and the admin's findings. |
| createdAt | String | ISO-8601 time of registration. |

## 4.8 Rosters Table

| Attribute | Type | Notes |
| --- | --- | --- |
| partnerId (PK) | String | The talent partner. |
| applicantId (SK) | String | The applicant. GSI partition key on ApplicantRosterIndex. |
| state | String | INVITED, ACTIVE or LEFT. |
| shareApplications | Boolean | Whether the applicant shares their applications with this partner. |
| invitedAt, acceptedAt, leftAt | String | ISO-8601 times. |

## 4.9 Mandates Table

| Attribute | Type | Notes |
| --- | --- | --- |
| mandateId (PK) | String | Unique identifier. |
| companyId | String | GSI partition key on CompanyMandateIndex. |
| partnerId | String | GSI partition key on PartnerMandateIndex. |
| scope | String | POSTING or ALL. |
| jobId | String, optional | The posting, when scope is POSTING. |
| status | String | ACTIVE, ENDED or BLOCKED. |
| grantedBy, grantedAt, endedAt | String | Who granted it and when, and when it ended. |

## 4.10 Invitations Table

| Attribute | Type | Notes |
| --- | --- | --- |
| invitationId (PK) | String | Unique identifier. |
| companyId | String | GSI partition key on CompanyInvitationIndex, sort key createdAt, which also serves the daily cap. |
| applicantId | String | GSI partition key on ApplicantInvitationIndex. |
| jobId | String | The posting the applicant is invited to. |
| status | String | SENT, APPLIED, DECLINED or EXPIRED. |
| createdBy, createdAt, respondedAt | String | The recruiter and the times. |

## 4.11 Messages and Connections Tables

Messages keep the conversation with its application. Connections hold the open WebSocket connections, so the system knows who is online.

| Attribute | Type | Notes |
| --- | --- | --- |
| applicationId (PK) | String | Messages: the application the thread belongs to. |
| sentAt#messageId (SK) | String | Messages: orders the thread by time. |
| senderId, senderRole | String | Messages: who wrote it. |
| body | String | Messages: up to two thousand characters. |
| reported | Boolean | Messages: whether it is in the admin queue. |
| connectionId (PK) | String | Connections: the WebSocket connection. userId is a GSI partition key on UserConnectionIndex. |
| expiresAt | Number | Connections: TTL, two hours out, renewed on activity. |

## 4.12 Placements Table

| Attribute | Type | Notes |
| --- | --- | --- |
| placementId (PK) | String | Unique identifier. |
| applicationId | String | The accepted internship application. |
| companyId, applicantId | String | GSI partition keys on CompanyPlacementIndex and ApplicantPlacementIndex. |
| startDate, endDate | String | ISO-8601 dates. |
| status | String | See Appendix A.2. |
| evaluation | Map, optional | Attendance, skills, conduct, overall rating, comments, evaluator and time. |
| certificate | Map, optional | code, s3Key, issuedAt and revokedAt. code is the GSI partition key on CertificateCodeIndex, which serves the public verification page. |
| sharedWith | List of Map, optional | University supervisors given access, with the time. |

## 4.13 Analyses Table

Every AI and parsing result, kept apart from the records it describes so it can be recomputed or deleted on its own.

| Attribute | Type | Notes |
| --- | --- | --- |
| subjectKey (PK) | String | What was analysed, for example cv#key, application#id, job#id or verification#key. |
| kind (SK) | String | CV_PARSE, MATCH_SCORE, FRAUD_SCAN, DOC_PRESCREEN or READINESS. |
| result | Map | The structured result, such as parsed fields or a score with strengths and gaps. |
| modelId, promptVersion | String | What produced it. |
| createdAt | String | ISO-8601 time. |

## 4.14 Verification Documents Table

One item represents one verification document uploaded for a company. The S3
object remains private and is accessed through authorized, short-lived URLs.

| Attribute | Type | Notes |
| --- | --- | --- |
| companyId (PK) | String | Company that owns the document. |
| documentId (SK) | String | Unique document identifier. |
| documentType | String | RCCM, NIU or address evidence type from Section 3.16. |
| fileName, contentType, fileSize | String, String, Number | Original safe display name, validated MIME type and byte length. |
| s3Key | String | Generated key under `company-verification/<companyId>/<documentType>/`. |
| documentStatus | String | PENDING_UPLOAD or UPLOADED. |
| uploadedBy | String | Cognito user identifier of the Owner who requested the upload. |
| createdAt, uploadExpiresAt | String, Number | Request time and upload URL expiry time. |
| uploadedAt | String, optional | Time the uploaded object's metadata was verified. |
| retentionStatus, deleteAfter | String, Number, optional | Retention lifecycle and deletion deadline. GSI keys on RetentionIndex. |
| decisionAt, reviewedBy, reviewedAt | String | Admin decision and review metadata, when recorded. |

The key is generated by the backend and checked against the company and allowed
document type before it is stored or used. The S3 permissions for the company
service are scoped to `company-verification/*`.

## 4.15 Access Patterns and Index Justification

This table is the real test of the data design. Every query the application performs is listed with the key or index that serves it, and none of them requires a table scan.

| Access pattern | Served by | Used in |
| --- | --- | --- |
| Fetch a user profile by identity | Users partition key userId | FR-2.1, UC-01 |
| Fetch a company by identifier | Companies partition key companyId | FR-3.1, FR-4.3 |
| List accounts awaiting verification | Companies VerificationStatusIndex | FR-9.1, FR-9.3 |
| List verification documents for a company | Verification Documents partition key companyId | FR-16.1 to FR-16.3 |
| Fetch a verification document | Verification Documents companyId partition key and documentId sort key | FR-16.3 |
| Find verification documents due for deletion | Verification Documents RetentionIndex | FR-16.9 |
| Fetch a posting by identifier | Jobs partition key jobId | FR-4.7, UC-04 |
| List all postings of a given opportunity type | Jobs OpportunityTypeIndex | FR-4.11 |
| List all published postings, newest first | Jobs PostingStatusIndex | FR-4.7 |
| Filter or keyword match a posting listing | A filter expression applied to the PostingStatusIndex or OpportunityTypeIndex query | FR-4.11, FR-4.12 |
| List all postings belonging to an account | Jobs CompanyIndex | FR-4.8, FR-10.2 |
| Fetch a single application | Applications partition key applicationId | FR-6.7 |
| List every application submitted by an applicant | Applications ApplicantIndex | FR-6.7, UC-04 |
| List every application submitted to a posting | Applications JobIndex | FR-6.8, FR-10.1 |
| List a user notifications, newest first | Notifications partition key userId with sort key createdAt | FR-12.1, FR-12.2 |
| Aggregate applications across an account | Applications JobIndex per posting, using the denormalised companyId to avoid extra reads | FR-10.2, FR-10.5 |
| List every interview across an account within a date range | Applications CompanyInterviewIndex, ranged on nextInterviewAt | FR-13.8 |
| List a company's team, or a person's companies | Members partition key companyId, or UserMembershipIndex | FR-15.2, FR-1.9 |
| List talent partners awaiting verification | Partners PartnerVerificationIndex | FR-19.2, FR-9.10 |
| List a partner's roster, or the partners representing an applicant | Rosters partition key partnerId, or ApplicantRosterIndex | FR-19.3, FR-19.4 |
| List a company's mandates, or a partner's mandates | Mandates CompanyMandateIndex or PartnerMandateIndex | FR-19.7, FR-19.8 |
| Count a company's invitations today | Invitations CompanyInvitationIndex ranged on createdAt | FR-21.5 |
| List an applicant's invitations | Invitations ApplicantInvitationIndex | FR-21.4 |
| Read a message thread in order | Messages partition key applicationId with its sort key | FR-20.1 |
| Find a user's open connections | Connections UserConnectionIndex | FR-20.3 |
| Verify a certificate by its code | Placements CertificateCodeIndex | FR-22.5 |
| Fetch the analyses of a CV, application or posting | Analyses partition key subjectKey | FR-17.3, FR-18.1 |
| Search open profiles by skill and city | A skill and city index table maintained from Users, queried by key and filtered | FR-21.2 |

One pattern is worth flagging honestly. Aggregating across an account currently means querying JobIndex once per posting rather than once for the account. For a company with a handful of postings this is fine. If an account reaches the point of having many dozens of active postings, a CompanyApplicationsIndex on the Applications table would collapse this into a single query. That index is not added now because adding an index that is never queried costs storage and write throughput for nothing.
Keyword matching against the posting title and company name is done with a filter expression over the index query rather than a search engine. At MVP volumes this is inexpensive and correct. It stops being either once the catalogue reaches a few thousand postings, which is the point at which the OpenSearch entry in Section 9 is worth taking up.

## 4.16 Entity Relationships

The relationships between entities are stated here in words. They map directly onto the class diagram planned in Appendix D.
A Company has one or more Members, at least one of them an Owner. A Member is a person with a Users record, and a person may be a Member of several Companies.
A Talent partner has zero or more Roster entries, each linking one Applicant who agreed to it, and zero or more Mandates, each granted by one Company.
An Application may be presented by one Talent partner and may answer one Invitation.
An Application has zero or more Messages and zero or more Analyses. An accepted internship Application has at most one Placement, and a Placement has at most one live Certificate.
A Company has zero or more Jobs. A Job belongs to exactly one Company.
An Applicant has zero or more CV entries, each written once and never modified. An Application references exactly one of them, and one CV entry may be referenced by several Applications if the applicant chose to reuse it.
An Applicant submits zero or more Applications. An Application belongs to exactly one Applicant.
A Job receives zero or more Applications. An Application targets exactly one Job.
The pair of Applicant and Job is unique across Applications, which is the constraint behind FR-5.3.
An Application owns an ordered collection of StatusHistory entries and its own copy of the document keys submitted with it. Neither is ever modified once written.
An Application owns zero or more Interview entries, appended in order and never modified once written.
A Notification belongs to exactly one recipient. Notifications are not shared and are removed automatically once they expire.

# 5. External Interface Requirements

## 5.1 User Interfaces

The system is reached through a single web dashboard hosted on AWS Amplify, which presents role scoped views. Applicants browse and apply to postings and track their own applications. Company teams manage postings, review applications, message applicants and view analytics. Talent partners manage their roster, present candidates and follow mandated pipelines. Admins verify companies and partners and moderate content. The four views share a layout and a component set so that the platform reads as one product, in English or French.
Two interface requirements are worth stating explicitly because they affect the backend contract. The application form must be rendered from the documentRequirements list on the posting rather than from anything hard coded in the frontend, and the dashboard must never display an S3 object key directly, only a presigned URL fetched at the moment it is needed.

## 5.2 REST API Interface

Request and response traffic passes through a single API Gateway REST API, and messages are pushed to online users through a WebSocket API. The table below is the REST surface as built in version 1 followed by the routes version 2 adds. The role column states who may call the route, and Public means no token is required. Recruiter means an owner or recruiter at the company concerned, Partner means a talent partner, and Team means any member of the company team.

| Method | Path | Role allowed | Purpose |
| --- | --- | --- | --- |
| POST | /profile | Applicant | Create or update the applicant profile. |
| GET | /profile | Any authenticated | Fetch the signed in user own profile. |
| POST | /profile/upload-url | Any authenticated | Generate a presigned S3 URL for a profile picture, CV or transcript. |
| GET | /profile/cvs | Applicant | List earlier CV uploads offered for reuse. |
| POST | /companies | Any authenticated | Register a company, making the caller its first owner. This is also the verification request. |
| GET | /companies/{id} | Public | Fetch public company details shown alongside a posting. |
| PATCH | /companies/{id} | Recruiter | Update the account own company details. |
| PATCH | /companies/{id}/status | Admin | Approve, reject or suspend a company. |
| GET | /companies?status= | Admin | List companies by verification status. |
| GET | /jobs | Public | List published postings. Filters: type, modality, city, experience, salaryMin, salaryMax, plus q for keyword match on title and company name. |
| GET | /jobs/{id} | Public | Fetch a single posting including its required documents. |
| POST | /jobs | Recruiter | Create a posting in DRAFT status. |
| PATCH | /jobs/{id} | Recruiter | Update a posting or change its lifecycle status. |
| POST | /applications | Applicant | Submit an application to a posting. |
| PATCH | /applications/{id} | Applicant | Amend an application while it is still in SUBMITTED. |
| POST | /applications/upload-url | Applicant | Generate a presigned S3 URL for an application document. |
| GET | /applications/me | Applicant | List the signed in applicant own applications. |
| GET | /applications/{id} | Applicant, Recruiter, Admin | Fetch one application, subject to ownership checks. |
| PATCH | /applications/{id}/status | Applicant, Recruiter | Change the application status within the allowed state model. |
| POST | /applications/{id}/interview | Recruiter | Schedule an interview and issue the calendar invitation. |
| PATCH | /applications/{id}/interview | Applicant, Recruiter | Confirm, decline, reschedule or cancel a scheduled interview. |
| GET | /jobs/{id}/applications | Recruiter | List applications submitted to one posting. |
| PATCH | /jobs/{id}/applications/bulk-status | Recruiter | Apply one status change to up to fifty applications, reporting each result. |
| GET | /jobs/{id}/analytics | Recruiter | Funnel figures for one posting. |
| GET | /companies/{id}/analytics | Recruiter | Aggregate figures across all postings of the account. |
| POST | /companies/{id}/export | Recruiter | Generate a CSV export and return a presigned download URL. |
| GET | /notifications | Any authenticated | List the caller notifications, newest first, with an unread count. |
| PATCH | /notifications/{id}/read | Any authenticated | Mark one notification as read. |
| PATCH | /notifications/read-all | Any authenticated | Mark every notification as read. |
| POST | /admin/companies | Admin | Create a company and its first owner directly. |
| GET | /admin/overview | Admin | Platform level counts and the size of the verification queue. |
| GET | /companies/{id}/interviews | Recruiter | Every interview across the account postings in a date range, in time order. |
| POST | /applications/{id}/reinstate | Recruiter | Reinstate a rejected application. Version 1, as built. |
| GET | /companies/{id}/applicants | Team | The applicants directory, one row per person. Version 1, as built. |
| GET | /companies/mine | Recruiter | The caller's own company in full. Version 1, as built. |
| GET | /jobs/mine, /jobs/mine/{id} | Recruiter | The company's postings in every status, and one of them in full. Version 1, as built. |
| POST | /companies/logo-upload-url | Recruiter | Presigned URL for the company logo. Version 1, as built. |
| POST | /profile/cvs | Applicant | Confirm a CV upload has landed and add it to the library. Version 1, as built. |
| GET, POST | /companies/{id}/members | Owner, Team to read | List the team, or invite a member. Phase 1. |
| PATCH, DELETE | /companies/{id}/members/{userId} | Owner | Change a member's role, or remove them. Phase 1. |
| POST | /team-invitations/{token}/accept | Any authenticated | Accept a team invitation. Phase 1. |
| GET | /me/companies | Any authenticated | The companies the caller belongs to. Phase 1. |
| POST | /companies/{id}/verification-documents/upload-url | Owner | Presigned URL for a verification document. Phase 1. |
| POST | /companies/{id}/verification-documents | Owner | Confirm an uploaded verification document and start its pre-screen. Phase 1. |
| GET | /admin/verification-queue | Admin | Companies and partners awaiting review, with documents and findings. Phase 1. |
| GET | /admin/flags, PATCH /admin/flags/{id} | Admin | The flagged content queue, and releasing or removing an item. Phase 1. |
| GET | /admin/audit-log | Admin | Admin actions, newest first. Phase 1. |
| GET | /profile/cvs/{cvId}/suggestions | Applicant | Profile suggestions parsed from a CV. Phase 1. |
| GET | /applications/{id}/analysis | Recruiter | The match score, strengths, gaps and parsed summary. Phase 1. |
| POST | /jobs/draft-assist | Recruiter | Draft a posting from short notes. Phase 1. |
| POST | /applications/readiness | Applicant | Readiness check of a CV against a posting before submitting. Phase 2. |
| POST | /applications/{id}/interview-questions | Recruiter | Suggested questions for the open round. Phase 2. |
| POST | /applications/{id}/feedback-draft | Recruiter | Draft feedback for a rejection. Phase 2. |
| GET, POST | /applications/{id}/messages | Applicant, Team, Partner where shared | Read or post in the application's thread. Phase 2. |
| POST | /messages/{id}/report | Any participant | Report a message. Phase 2. |
| GET | /talent | Recruiter | Search open profiles. Phase 2. |
| POST | /invitations | Recruiter | Invite an applicant to apply. Phase 2. |
| GET | /invitations/me, PATCH /invitations/{id} | Applicant | List invitations, and decline one or block the company. Phase 2. |
| POST | /partners | Any authenticated | Register as a talent partner. Phase 2. |
| GET | /partners/me, /partners/{id} | Partner, Team | A partner's own record, or a partner's public profile. Phase 2. |
| POST | /partners/me/roster | Partner | Invite an applicant to the roster. Phase 2. |
| PATCH | /roster/{partnerId} | Applicant | Accept, leave, or change what is shared. Phase 2. |
| POST | /presentations | Partner | Present a roster member for a posting. Phase 2. |
| PATCH | /presentations/{id} | Applicant | Confirm or decline a presentation. Phase 2. |
| POST | /companies/{id}/mandates | Owner | Grant a mandate. Phase 2. |
| PATCH | /mandates/{id} | Owner | End a mandate or block the partner. Phase 2. |
| GET | /mandates/{id}/pipeline | Partner | The covered pipeline, read only. Phase 2. |
| POST | /applications/{id}/placement, PATCH /placements/{id} | Recruiter | Create a placement, and record its dates and status. Phase 2. |
| POST | /placements/{id}/evaluation, /placements/{id}/certificate | Recruiter | Record the evaluation, and issue or revoke the certificate. Phase 2. |
| POST | /placements/{id}/share | Applicant | Give a university supervisor access to the evaluation. Phase 2. |
| GET | /certificates/{code} | Public | The certificate verification page. Phase 2. |
| POST | /admin/announcements | Admin | Publish an announcement. Phase 2. |
| GET | /admin/metrics | Admin | Platform metrics by city, type and month. Phase 2. |
| PATCH | /partners/{id}/status, /admin/users/{id}/status | Admin | Verify, reject or suspend a partner, or suspend an applicant. Phase 2. |

The WebSocket API has three routes. $connect checks the caller's Cognito token and records the connection, $disconnect removes it, and ping keeps it open. Messages themselves are posted through the REST route, and the messaging function pushes each new message to the participants' open connections.
Two design points apply across the whole surface. Ownership is always verified inside the handler even after the group check has passed at the gateway, because a group claim proves the caller is a recruiter but not that it is the right one. And identifiers in the path are always checked against the caller token rather than taken on trust, which is what FR-1.5 requires.

## 5.3 Software Interfaces

| Service | Role in the system |
| --- | --- |
| AWS Amplify | Frontend hosting with GitHub based continuous deployment. |
| Amazon Cognito | Authentication, group based authorisation across Applicants, Recruiters, TalentPartners and Admins, and Google OAuth federation. |
| Amazon API Gateway | Single REST entry point with a Cognito authorizer applied to protected routes, and a WebSocket API for message delivery. |
| AWS Lambda | Python 3.12 handlers grouped by business domain. |
| Amazon S3 | Storage for profile pictures, CVs, transcripts and authorisation letters, always accessed through presigned URLs. |
| Amazon DynamoDB | Primary data store for the fourteen tables in Section 4, with a stream on Applications. |
| Amazon SQS | Buffers incoming application submissions during peak periods, with a dead letter queue for failed processing. |
| AWS Secrets Manager | Stores credentials used for document processing and the Google OAuth client secret. |
| Amazon Bedrock | Foundation models for match scoring, the posting co-pilot, the fraud scan, document pre-screening and the other AI features in Section 3.18. |
| Amazon Textract | Text extraction from scanned CVs and verification documents. |
| Amazon EventBridge | Scheduled rules for posting expiry, ACF expiry, placement reminders and invitation expiry. |
| Amazon CloudWatch | Logs, metrics and alarms for every function. |
| Amazon SNS | Real time alerts to company teams when a new application arrives, and SMS notifications. |
| Amazon SES | Transactional email, interview invitations with calendar files, and certificates. |
| AWS CDK (Python) | Infrastructure as code for the entire stack. |

## 5.4 Communication Interfaces

All client to server communication happens over HTTPS. Requests to non public routes carry a Cognito issued JWT in the Authorization header, validated by a Cognito authorizer at the API Gateway layer before any Lambda function is invoked. Document transfer happens directly between the browser and S3 over HTTPS using presigned URLs, so document bytes never traverse the API. Message delivery uses a WebSocket connection over WSS, opened with the same Cognito token.
Internal communication between components is asynchronous where it can be. Application submission writes to SQS and returns, and the processing function consumes from the queue on its own schedule. Notification publishing through SNS and SES is likewise decoupled from the request that triggered it, which is what makes FR-8.6 achievable.

# 6. Non Functional Requirements

Where a target can be stated honestly at this stage it is stated as a number. Where it cannot, the requirement says what property must hold rather than inventing a figure that nothing would be measured against.

## 6.1 Performance

| ID | Requirement | Target |
| --- | --- | --- |
| NFR-1.1 | Read endpoints such as listing postings or fetching a profile shall respond within a reasonable interactive time under normal MVP load. | Under 500 ms at the 95th percentile |
| NFR-1.2 | Application submission shall acknowledge the applicant without waiting for downstream processing to complete. | Under 1 s at the 95th percentile |
| NFR-1.3 | Presigned URL generation shall not be a perceptible delay in the upload flow. | Under 300 ms |
| NFR-1.4 | DynamoDB shall use on demand billing so that unpredictable MVP traffic is absorbed without manual capacity planning. | Applies always |
| NFR-1.5 | Application ingestion shall be decoupled from processing through SQS so that a burst of submissions does not cause requests to fail. | Applies always |
| NFR-1.6 | Queued submissions shall be processed and reflected in the recruiter view without undue delay. | Within 60 s of submission |
| NFR-1.7 | A CV parse and match score shall be available to the recruiter soon after submission. | Within 2 minutes of submission |
| NFR-1.8 | A message shall reach participants who are online. | Within 2 s |
| NFR-1.9 | A talent search shall return results at interactive speed. | Under 1 s for up to 10,000 open profiles |

## 6.2 Security

| ID | Requirement |
| --- | --- |
| NFR-2.1 | All non public API routes shall require a valid Cognito issued token, checked against group membership. |
| NFR-2.2 | All document access shall be mediated through time limited presigned S3 URLs. No bucket contents shall be publicly listable or publicly readable. |
| NFR-2.3 | Credentials used for document processing shall be stored in AWS Secrets Manager and never in source code, environment variables or the repository. |
| NFR-2.4 | Every Lambda function shall be granted only the IAM permissions it actually uses, scoped to the specific tables, queues and bucket prefixes it touches. |
| NFR-2.5 | Data shall be encrypted in transit through HTTPS and at rest using AWS managed encryption on S3 and DynamoDB. |
| NFR-2.6 | Ownership shall be verified inside every handler that returns or modifies user owned data, independently of the group check performed at the gateway. |
| NFR-2.7 | Application logs shall not contain document contents, full tokens or personal data beyond the identifiers needed for diagnosis. |
| NFR-2.8 | Verification documents shall be readable only by admins and the company's owners, and deleted on the schedule in FR-16.9 and FR-16.10. |
| NFR-2.9 | WebSocket connections shall be accepted only with a valid Cognito token, and a message shall be pushed only to participants of its thread. |
| NFR-2.10 | Requests to foundation models shall pass through Bedrock Guardrails configured to filter personal data and harmful content. |

## 6.3 Scalability

Serverless components, meaning Lambda, DynamoDB and SQS, shall scale automatically with load without any infrastructure change.
Query access patterns beyond the primary key shall be served by global secondary indexes rather than table scans, as set out in Section 4.14.
No component shall hold session state in memory between invocations, so that any function instance can serve any request.

## 6.4 Availability and Reliability

The system shall rely on AWS managed services with multi availability zone durability by default. No custom failover logic is required for the MVP.
A failed submission message shall be retried up to three times and then preserved in a dead letter queue rather than discarded.
A notification failure shall never cause the loss of an application that was successfully written.
Infrastructure shall be reproducible from the CDK source alone, so that a complete redeploy into a clean account is possible without manual reconstruction, with the documented exception of the Amplify hosting connection.

## 6.5 Usability

Application forms shall present only the fields and attachments relevant to the selected opportunityType, so that no applicant is asked for a document the position does not need.
Validation errors shall name every field that failed rather than stopping at the first one.
An applicant shall be able to see the current status of every application they have submitted from a single screen.
Where an application can no longer be edited, the edit control shall remain visible but disabled, with the reason stated.
The dashboard shall be usable on a mobile browser, since a significant share of applicants will not be at a desktop.
Every screen and message shall be available in English and French.

## 6.6 Maintainability

All infrastructure shall be defined as code through AWS CDK in Python, so deployment is repeatable and infrastructure changes are version controlled.
Lambda functions and infrastructure constructs shall be grouped by business domain in separate files, so that fewer stacks does not mean a larger file to read.
Stacks shall be split by whether a resource holds data, so that the application layer can be redeployed without touching stored data.
The repository shall carry a CLAUDE.md synchronisation file recording the current phase, completed tasks and active task.

## 6.7 Cost

Cost is a real constraint on a student project and is therefore stated as a requirement rather than left implicit.
The system shall remain within AWS Free Tier allowances for the expected MVP load, with DynamoDB on demand billing, Lambda invocations, and S3 storage being the three lines most likely to move first.
No component requiring a persistently running resource, such as a NAT gateway, a provisioned database instance or an always on container, shall be introduced into the MVP architecture.
Each per request service, namely Bedrock, Textract, SMS and the WebSocket API, shall have its expected monthly cost estimated at the expected volume before the phase that introduces it is released.
An AWS Budgets alarm shall warn the owner when monthly spend passes a set amount.
AI results shall be computed once per CV, application or posting and stored, so that viewing a result again costs nothing.

## 6.8 Data Protection and Privacy

Cameroon's Law No. 2024/017 on personal data protection has been in force since 23 June 2026. Offerline holds CVs, academic records, identity documents and messages, so the law shapes several requirements. Decision 8.5 records the question of processing personal data outside Cameroon.

| ID | Requirement |
| --- | --- |
| NFR-8.1 | The system shall collect explicit consent before collecting personal data, with no option pre-selected, and shall ask separately for discoverability, talent partner representation and AI scoring. |
| NFR-8.2 | The system shall collect only the data each feature needs. |
| NFR-8.3 | The system shall let a user download their data, correct it, delete their account, and object to profiling by opting out of AI scoring. |
| NFR-8.4 | The system shall process production personal data outside Cameroon only once decision 8.5 is settled and any authorisation it requires has been obtained. |
| NFR-8.5 | The system shall keep each kind of data for the period in the retention table below, and delete it afterwards. |
| NFR-8.6 | The project shall keep a breach response procedure that notifies the regulator and affected users. |
| NFR-8.7 | The project shall keep a record of each processing activity, its purpose and its legal basis. |

| Data | Retention |
| --- | --- |
| Application documents and messages | Twenty four months after the application reaches a final status, or until the applicant deletes their account. |
| Verification documents | Ninety days after the admin decision. Identity document images until the check is recorded. |
| AI and parsing results | Deleted with the CV, application or posting they describe. |
| Notifications | Ninety days. |
| Certificates and evaluations | Until revoked, or until the intern asks for deletion. |
| Export files | Seven days. |

## 6.9 Responsible AI

| ID | Requirement |
| --- | --- |
| NFR-9.1 | AI output shall be advisory. Every decision about an application, a company or a talent partner shall be made by a person. |
| NFR-9.2 | Before each AI feature is released, it shall be tested for bias across English and French CVs, Cameroonian names and different kinds of school, with the results recorded. |
| NFR-9.3 | Every score shall be explained by reasons tied to fields of the posting. |
| NFR-9.4 | The model and prompt version behind every result shall be recorded, so a result can be explained later. |
| NFR-9.5 | Data sent to a foundation model shall be used only to produce the response to that request. |
| NFR-9.6 | When the AI service is unavailable, every workflow shall continue with results shown as pending. |

# 7. System Architecture

Figure 7.1 shows the version 2 target architecture. Components marked v2 are introduced by this version. The frontend is hosted in a separate AWS account, and the whole backend lives in one account and one region.
Figure 7.1: Cloud architecture, SRS v2.0

## 7.1 CDK Stack Breakdown

Version 1 is deployed as two CDK stacks, and version 2 adds a third for AI. The first two are split by whether a resource holds data that cannot be recreated, rather than by which AWS service it belongs to. That axis is the one that matters in practice: it keeps every irreplaceable resource behind a retain policy, and it leaves the application layer free to be torn down and redeployed without risk.

| CDK stack | Responsibility | Status |
| --- | --- | --- |
| persistence_stack.py | The DynamoDB tables with their global secondary indexes, the Applications stream and the TTL attributes, the S3 documents bucket, and the Cognito user pool with its groups, its Google identity provider and the group assignment trigger. Every resource carries a retain removal policy outside development. Version 2 adds nine tables, the TalentPartners group, and a mutable email attribute. | Version 1 deployed. Version 2 changes planned. |
| application_stack.py | The domain Lambda functions, the API Gateway REST API and Cognito authorizer, the submission queue and its dead letter queue, the SNS topic, the SES configuration and the scheduled rules. Version 2 adds the verification, messaging, placement and partner functions and the WebSocket API. | Version 1 deployed. Version 2 changes planned. |
| ai_stack.py | The ai_service function, the analysis queue and its dead letter queue, and the permissions to call Bedrock and Textract. Can be switched off by a context flag, leaving every workflow running with AI results pending. | Planned, Phase 1. |

The dependency runs one way. The persistence stack exposes table, bucket and user pool references, the AI stack consumes them, and the application stack consumes both. Keeping it to a single boundary means one set of cross stack references rather than six, which matters because CloudFormation locks an exported value for as long as another stack imports it.
One resource sits on the durable side for a reason worth recording. The function that places a new account into its Cognito group is defined in the persistence stack rather than beside the other handlers, because a trigger has to be attached to the user pool and the pool lives there. Attaching it from the application stack would make the pool depend on a stack that already depends on the pool, which CloudFormation refuses. The function holds no state, so the boundary the split is built on is unaffected.
The Lambda functions are grouped by business domain.

| Function | Responsibility | Since |
| --- | --- | --- |
| auth_service | Profile, CV library, consents and portfolio. | Version 1 |
| company_service | Companies, company page, admin moderation and onboarding. | Version 1 |
| verification_service | Verification documents, the admin verification queue and the Trusted badge. | Phase 1 |
| jobs_service | Postings, pipeline, analytics, applicants directory, bulk actions, export and talent search. | Version 1 |
| application_service | Submission, amendment, status, reinstatement, interviews and invitations. | Version 1 |
| messaging_service | Message threads, WebSocket connections and reports. | Phase 2 |
| placement_service | Placements, evaluations and certificates. | Phase 2 |
| partner_service | Talent partners, rosters, presentations and mandates. | Phase 2 |
| ai_service | CV parsing, match scores, the co-pilot, the fraud scan, pre-screening and the other AI features. | Phase 1 |
| notification_service | Notification centre and the Applications stream consumer. | Version 1 |
| processor_service | Submission queue consumer and scheduled sweeps. | Version 1 |
| identity_trigger | Places each new account in its Cognito group. | Version 1 |

## 7.2 Runtime Flows

These flows carry most of the system behaviour. They are described here in sequence because these are the flows that become the sequence diagrams listed in Appendix D.

### 7.2.1 Sign in with Google

The browser redirects to the Cognito hosted sign in. For applicants, Cognito federates to Google, receives the identity assertion, and issues its own tokens carrying the group claims. Company and admin accounts authenticate with email and password against the same pool. On the first authenticated call the auth service Lambda finds no record and creates one, a Users record for an applicant or a Companies record for a newly registered company. Every later call simply validates and proceeds.

### 7.2.2 Document upload

The browser asks the API for a presigned upload URL, naming the kind of document it intends to upload. The storage service Lambda validates the request, generates a presigned PUT URL scoped to a specific key under the right prefix, and returns the URL together with the key. The browser uploads the file straight to S3. Nothing about the file passes through Lambda, and the URL stops working after fifteen minutes.

### 7.2.3 Application submission

The browser posts the application with the object keys it received from the upload step. The ingestion service Lambda validates the payload against the posting documentRequirements list, confirms the posting is published and inside its deadline, confirms no earlier application exists for the same applicant and posting, writes the Applications record with SUBMITTED status and its first history entry, places a message on the SQS queue, and returns an acknowledgement. The processor service Lambda consumes the queue message, performs document parsing, and publishes to SNS for the recruiter alert. SES delivers the confirmation email to the applicant. If the processor fails three times the message lands in the dead letter queue, where it can be inspected without the applicant having lost their submission.

### 7.2.4 Status change

A recruiter calls the status endpoint. The application service Lambda checks the transition against the state model in Appendix A, checks that the caller company owns the posting, appends the new entry to statusHistory and updates the current status in a single conditional write. The DynamoDB stream on the Applications table triggers the notification service, which sends the applicant an email through SES. Because the notification is driven by the stream rather than by the request, a failure to send email cannot roll back a status change that has already been recorded.
An interview follows the same path. The application service Lambda appends the interview to the application and sets INTERVIEW_SCHEDULED, and the notification service builds an iCalendar attachment and sends it to both parties through SES. A bulk status change writes each application under its own condition and queues the resulting notifications, so a request covering fifty applications returns immediately and no single refusal stops the rest. An export is generated into the documents bucket under an exports prefix and returned as a presigned URL rather than as a response body, which keeps it clear of the Lambda response size limit.

### 7.2.5 CV parsing and match scoring

When an application is accepted, the processor service places a message on the analysis queue. The AI service reads the CV from S3, extracts its text with a library, or with Textract when the file is scanned, and stores the parsed result in the Analyses table under the CV's key. It then sends the posting and the parsed content, without the applicant's name or other identifying fields, to a Bedrock model, and stores the score with its strengths, gaps, model and prompt version. The score is copied to the application so the pipeline can sort by it. A failure retries three times and then lands in the analysis dead letter queue, and the application shows its score as pending.

### 7.2.6 Company verification

The owner uploads each document through a presigned URL to the company-verification prefix and confirms it. The verification service queues a pre-screen, in which the AI service extracts the company name and numbers and records any mismatch with the form. The admin opens the verification queue, reads each document in the page beside the findings, records a decision per item and approves or rejects the company. An EventBridge rule deletes the documents ninety days later.

### 7.2.7 Messaging

A signed in user's browser opens a WebSocket connection with its Cognito token, and the messaging service records it. A message is posted through the REST API and written to the Messages table. The messaging service then pushes it through the WebSocket API to each participant's open connections, and writes a notification for participants who are offline.

### 7.2.8 Presenting a candidate

A talent partner presents a roster member for a posting, and the partner service records the presentation and notifies the applicant. When the applicant confirms and chooses their documents, the application service creates the application with source PRESENTATION and the partner's identifier, through the same submission path as any other application.

## 7.3 Deployment View

There is no server to describe. The deployed system consists of static frontend assets served by Amplify from a CDN, regional API Gateway REST and WebSocket endpoints, Lambda functions invoked on demand, and the managed data and AI services behind them. The backend lives in a single AWS account and the us-east-1 region. The frontend is hosted by Amplify in a separate AWS account, which is why the backend's allowed origins list names the Amplify domain.
Deployment happens in two independent paths. A push to the GitHub frontend branch triggers an Amplify build and deploy. A CDK deploy from the developer machine updates the backend stacks. These paths are separate on purpose, because the frontend changes far more often than the infrastructure does.

# 8. Open Decisions

The items below were raised during design discussion and were not settled when this version was issued. Each one carries a recommendation and a point by which it needs deciding, so that none of them quietly becomes a decision by default.

## 8.1 Document Parsing Approach

The current plan stores internal or mock credentials in Secrets Manager and parses uploaded PDFs in Lambda using an open source Python library such as pypdf or pdfplumber. The alternative is Amazon Textract, which performs document and form extraction natively and plugs directly into the existing S3 and Lambda flow.
Textract removes the work of writing and maintaining a parser, which is real work inside a four week window, and it handles scanned documents that a text extraction library cannot read at all. Against that, it carries a per page charge where the library does not, and it introduces a dependency the project does not currently have.

| Field | Detail |
| --- | --- |
| Recommendation | Keep the in house parser for the MVP and treat Textract as the upgrade path. The parser only needs to pull text and keywords from a CV, which is within reach of pypdf, and Secrets Manager usage is itself part of what the project sets out to demonstrate. |
| Trigger to revisit | If scanned or image based CVs appear in testing, or if parser accuracy becomes a source of bug reports. |
| Decide by | End of Week 2, before the application stack is built out. |
| Owner | Chike |
| Status | Decided in version 2.0. Text documents are parsed with a library and scanned ones with Textract, as FR-17.1 and FR-17.2 state. |

## 8.2 Calendar Integration Approach

Interview invitations carry an iCalendar attachment, which every common calendar application understands. The alternative is synchronising directly with a recruiter Google or Outlook calendar through its API, which would show free and busy time and update the entry in place when an interview moves.

| Field | Detail |
| --- | --- |
| Recommendation | Ship iCalendar attachments. Direct synchronisation needs a second authorisation flow per recruiter account, with tokens to store and refresh, and it buys little while interview volumes are low. |
| Trigger to revisit | If recruiters ask to see availability inside the platform, or if rescheduling by attachment proves confusing in testing. |
| Decide by | End of Week 3. |
| Owner | Chike |
| Status | Decided. iCalendar attachments shipped in version 1. |

## 8.3 Dedicated Analytics Events

Time in stage analytics are computed on read from statusHistory for the MVP, as stated in FR-10.4. If this becomes costly, a dedicated analytics events table populated through a DynamoDB stream could precompute the figures.

| Field | Detail |
| --- | --- |
| Recommendation | Compute on read for the MVP. At expected volumes the cost is negligible, and precomputing early would lock in an aggregation shape before anyone has looked at which numbers recruiters actually use. |
| Trigger to revisit | If an analytics response exceeds the NFR-1.1 target, or if a single company exceeds roughly a thousand applications. |
| Decide by | Not required for the MVP. Recorded for the maintainer. |
| Owner | Chike |

## 8.4 Multi Seat Recruiter Accounts

In version 1 a recruiter account was the company itself, which meant several members of staff at one company share a single set of credentials. That is normal for small organisations but it had two costs: access cannot be revoked for one person without changing the password for everyone, and the changedBy field on every status history entry records the company rather than the individual who acted.

| Field | Detail |
| --- | --- |
| Status | Decided in version 2.0. Company team accounts replace shared credentials, as Section 3.15 states. |
| Recommendation | Accept shared credentials for the MVP and keep the changedBy field in the schema even though it will always hold the company identifier. If individual staff logins are added later, the field is already there and no data has to be migrated. |
| Trigger to revisit | If a company asks to give staff separate logins, or if an audit of who rejected a candidate becomes necessary. |
| Decide by | Not required for the MVP. Recorded for the maintainer. |
| Owner | Chike |

## 8.5 Data Residency and Cross Border Transfer

Offerline's backend, and the Bedrock models it calls, run in the us-east-1 region. As reported, Law No. 2024/017 allows personal data to leave Cameroon only to a country offering equal or better protection, and with the regulator's prior authorisation. This applies to version 1 as deployed as much as to version 2.

| Field | Detail |
| --- | --- |
| Recommendation | Take legal advice from a practitioner in Cameroon before version 2 processes production data, and record the answer here. Keep the stack region a context setting so the backend can move if the answer requires it. |
| Trigger to revisit | The legal answer, or a change in available AWS regions or the regulator's guidance. |
| Decide by | Before the Phase 1 release. |
| Owner | Chike, with legal advice |
| Status | Open |

## 8.6 AI Provider and Models

AI features need a foundation model for scoring and drafting, and text extraction for scanned documents.

| Field | Detail |
| --- | --- |
| Recommendation | Amazon Bedrock with Bedrock Guardrails, and Amazon Textract. Both run inside the backend account and keep data within its IAM boundary. Choose specific models by cost and French language quality during Phase 1. |
| Trigger to revisit | Cost estimates above budget, or poor results on French CVs. |
| Decide by | Start of Phase 1. |
| Owner | Chike |
| Status | Recommended |

## 8.7 Business Model

Who pays decides which features are premium, which affects requirements such as talent search limits and the talent pool.

| Field | Detail |
| --- | --- |
| Recommendation | Keep every applicant facing service free. Consider company plans paid through Mobile Money for premium features, decided before Phase 2. |
| Trigger to revisit | Running costs exceeding the free tier. |
| Decide by | Before the Phase 2 release. |
| Owner | Chike |
| Status | Open |

## 8.8 Mandatory Verification Documents

Section 3.16 lists the documents a registered business in Cameroon holds. The exact names, formats and validity periods, whether any can be checked through an official online service, and what universities, associations and foreign companies hold instead still need confirming.

| Field | Detail |
| --- | --- |
| Recommendation | Carry out a full search of official sources, including the CFCE, the trade register and the Directorate General of Taxes, and confirm the list with a practitioner. |
| Trigger to revisit | Admins finding documents they cannot judge, or companies unable to provide one. |
| Decide by | Before the Phase 1 release. |
| Owner | Chike |
| Status | Open |

## 8.9 Message Transport

Messages can be delivered by the page refreshing a REST endpoint, or pushed over a WebSocket connection.

| Field | Detail |
| --- | --- |
| Recommendation | Build the REST routes first, so messaging works with notifications alone, and add the WebSocket API to meet the two second delivery target in FR-20.3. |
| Trigger to revisit | WebSocket costs above estimate. |
| Decide by | Start of Phase 2. |
| Owner | Chike |
| Status | Recommended |

## 8.10 Name of the Talent Partner Role

Version 1 uses the name Recruiters for the Cognito group of company accounts, and company team members keep that group. Independent recruiters need a distinct name in the code and the interface.

| Field | Detail |
| --- | --- |
| Decision | Talent partner, with the Cognito group TalentPartners. |
| Status | Decided in version 2.0. |

# 9. Future Work Deferred

The following were discussed and deliberately left out of scope. They are recorded so a reader can see they were considered rather than missed.
Abuse and rate limiting protection. API Gateway usage plans and throttling on public endpoints such as sign up and application submission, and a CAPTCHA on public facing forms. This is the most significant of the deferrals and should be the first thing added after the MVP is accepted.
Dedicated search infrastructure such as OpenSearch, replacing the filter expression used for keyword matching and adding full text search across posting descriptions, which the current design cannot do.
Saved or bookmarked postings for applicants.
Two way calendar synchronisation in place of iCalendar attachments, as discussed in Section 8.2.
Community spaces: questions on company pages answered by the company, and interview experience notes left after a final status. Planned as Phase 4 once there are enough active users, and only with report and moderation tools in place.
A mock interview practice assistant for applicants.
Payments and company plans, pending decision 8.7.
Talent partner commission tracking on the platform.

# 10. Verification and Acceptance

A requirement that cannot be checked is not really a requirement. This section states how each group of requirements will be demonstrated, so that the delivered system can be assessed against something concrete.

| Method | Meaning |
| --- | --- |
| Unit test | Automated test of a single handler or helper in isolation, with AWS calls mocked. |
| Integration test | Automated test against deployed AWS resources in a development stack. |
| CDK assertion | Test against the synthesised CloudFormation template, used for configuration properties such as encryption and public access blocking. |
| Manual demonstration | A walkthrough performed against the deployed system, used where the requirement is about user experience. |
| Inspection | Review of source or configuration, used where behaviour cannot be observed at runtime. |

| Requirement group | Verification method | Evidence produced |
| --- | --- | --- |
| FR-1.x Authentication | Integration test and manual demonstration | A sign in through Google and through email, plus a rejected call to a protected route without a token. |
| FR-2.x Profile | Unit test and manual demonstration | Profile created, updated, and a CV replaced with the newer version showing. |
| FR-3.x Company | Integration test | A pending company cannot publish, an approved one can, and a suspended one has its postings unpublished. |
| FR-4.x Postings | Unit test and integration test | Lifecycle transitions, deadline expiry, and a cross company edit attempt refused. |
| FR-5.x Submission | Integration test | A submission missing a required document rejected, a duplicate rejected, and a successful upload landing in S3 without passing through Lambda. |
| FR-6.x Status | Unit test | Every permitted transition accepted and every forbidden one refused, checked against Appendix A. |
| FR-7.x Storage | CDK assertion and integration test | Bucket public access blocked, encryption on, and an unauthorised download URL request refused. |
| FR-8.x Notifications | Integration test and manual demonstration | An email received on status change and a message landing in the dead letter queue after three failures. |
| FR-9.x Moderation | Integration test | Approval, rejection and suspension performed by an admin and refused for a non admin, a company created by an admin able to sign in and publish, and a second decision leaving the first one still readable in the history. |
| FR-10.x Analytics | Unit test | Funnel and acceptance rate figures computed correctly from a fixture set of status histories. |
| FR-11.x Validation | Unit test | Each row of the Section 3.11 table exercised and the correct status code returned. |
| NFR-1.x Performance | Manual measurement | Response times recorded against the stated targets under representative load. |
| NFR-2.x Security | CDK assertion and inspection | IAM policies reviewed for least privilege, no credential present in source, encryption confirmed in the template. |
| FR-13.x Interviews | Integration test | An interview scheduled, rescheduled and cancelled, with the account calendar showing the new time and nothing for the cancelled one. |
| FR-15.x Company teams | Integration test | An owner invites, changes and removes a member, the last owner cannot be removed, a Viewer is refused a write, and a pre version 2 company keeps its postings with its original login as owner. |
| FR-16.1 to FR-16.3 Verification documents | Integration test and inspection | Required registration fields and file metadata are validated; Owners can upload, list and read; Admins can read; Recruiters, Viewers, other-company Owners and unauthenticated requests are refused; generated keys and IAM scope use the private company-verification prefix. |
| FR-17.x CV parsing | Unit test against a fixture set | English, French and scanned CVs parsed, suggestions accepted one at a time, and one parse per stored CV. |
| FR-18.x AI assistance | Unit test, integration test and the NFR-9.2 bias test | Scores with reasons tied to posting fields, an opted out applicant left unscored, no status change by the AI, a flagged posting held, and every result carrying model and prompt versions. |
| FR-19.x Talent partners | Integration test | A presentation reaching the company only after the applicant confirms, a mandate granting and ending access, and a blocked partner refused. |
| FR-20.x Messaging | Integration test and manual measurement | A thread opening at UNDER_REVIEW, delivery to an online user within two seconds, a report reaching the queue, and a thread read only after thirty days. |
| FR-21.x Discovery | Integration test | Only open profiles found, contact details hidden until a response, and the twenty first invitation in a day refused. |
| FR-22.x Completion | Integration test and manual demonstration | A placement through to a certificate, the public page showing it, and a revoked certificate shown as revoked. |
| FR-24.x Language | Manual demonstration | Every screen and an email in each language. |
| NFR-8.x Data protection | Inspection and manual demonstration | Consent screens, a data download and an account deletion, the retention schedule in configuration, and the records of processing. |
| NFR-9.x Responsible AI | Inspection and test | The bias test results, the stored versions, and every workflow working with the AI stack switched off. |

Acceptance of the MVP requires that every requirement marked Must has been demonstrated by its stated method, that no Must requirement has been silently dropped, and that every item still open in Section 8 has either been decided or explicitly carried forward with a reason.

# Appendix A: State Models

## A.1 Application Status Transitions

This is the authoritative state model referenced by FR-6.6. It becomes the state machine diagram listed in Appendix D.

| From status | Permitted next status | Actor |
| --- | --- | --- |
| SUBMITTED | UNDER_REVIEW, REJECTED | Recruiter |
| SUBMITTED | WITHDRAWN | Applicant |
| UNDER_REVIEW | INTERVIEW_SCHEDULED, OFFER_EXTENDED, REJECTED | Recruiter |
| UNDER_REVIEW | WITHDRAWN | Applicant |
| INTERVIEW_SCHEDULED | OFFER_EXTENDED, REJECTED | Recruiter |
| INTERVIEW_SCHEDULED | WITHDRAWN | Applicant |
| OFFER_EXTENDED | OFFER_ACCEPTED, OFFER_DECLINED | Applicant |
| OFFER_EXTENDED | REJECTED | Recruiter |
| OFFER_EXTENDED | WITHDRAWN | Applicant |
| OFFER_ACCEPTED | None. Final state. | None |
| OFFER_DECLINED | None. Final state. | None |
| REJECTED | None. Final state. | None |
| WITHDRAWN | None. Final state. | None |

In plain terms, a recruiter drives an application forward through review, interview and offer or rejects it at any of those points. An applicant can withdraw from any state that is not already final, and only the applicant can accept or decline an offer that has been extended to them. Nothing in this table moves backwards, which keeps the history unambiguous.
Reinstatement is the one way out of REJECTED, and it sits outside this table on purpose. It is a separate operation, available to a recruiter, which returns the application to the stage it had reached before the rejection, UNDER_REVIEW at the earliest, and appends to the history without removing the rejection. FR-6.11 to FR-6.13 state it.

## A.2 Placement Lifecycle

A placement follows an accepted internship. It becomes the state machine for Section 3.22.

| From status | Permitted next status | Actor |
| --- | --- | --- |
| SCHEDULED | IN_PROGRESS, ENDED_EARLY | Recruiter |
| IN_PROGRESS | COMPLETED, ENDED_EARLY | Recruiter |
| COMPLETED | EVALUATED | Recruiter, on recording the evaluation |
| ENDED_EARLY | EVALUATED | Recruiter, on recording the evaluation |
| EVALUATED | None. Final state. A certificate may be issued or revoked. | None |

# Appendix B: Default Document Set by Opportunity Type

The default set offered when each opportunity type is chosen. A recruiter adjusts these per posting, so a given posting may ask for fewer documents or for ones not listed here. Section 3.5 carries the same table in context.

| Document or field | FULL_TIME_JOB | PROFESSIONAL_INTERNSHIP | ACADEMIC_INTERNSHIP |
| --- | --- | --- | --- |
| CV | Required | Required | Required |
| Cover letter | Required | Required | Optional |
| Work experience | Required | Optional | Optional |
| Portfolio links | Optional | Optional | Optional |
| Availability window | Not applicable | Required | Required |
| University name | Not applicable | Optional | Required |
| Field of study | Not applicable | Optional | Required |
| Academic level | Not applicable | Optional | Required |
| Transcript | Not applicable | Not applicable | Required |
| School authorisation letter | Not applicable | Not applicable | Required |

# Appendix C: Requirements Traceability Matrix

This matrix links each feature area back to the use case that exercises it and forward to the component that implements it. It is what allows a reviewer to confirm that nothing specified has been left without an owner in the codebase.

| Feature area | Use case | CDK stack | Lambda service |
| --- | --- | --- | --- |
| 3.1 Authentication | UC-01 | persistence_stack.py, application_stack.py | auth_service, identity_service |
| 3.2 Applicant profile | UC-01, UC-04 | persistence_stack.py, application_stack.py | auth_service |
| 3.3 Company management | UC-02, UC-07 | persistence_stack.py, application_stack.py | company_service |
| 3.4 Posting management | UC-03 | persistence_stack.py, application_stack.py | jobs_service |
| 3.5 Application submission | UC-04 | application_stack.py, persistence_stack.py | application_service |
| 3.6 Status tracking | UC-05, UC-06, UC-16 | persistence_stack.py, application_stack.py | application_service |
| 3.7 Document storage | UC-04, UC-05 | persistence_stack.py | auth_service, application_service |
| 3.8 Notifications | UC-04, UC-05 | application_stack.py | notification_service, processor_service |
| 3.9 Admin moderation | UC-02, UC-07 | application_stack.py | company_service |
| 3.10 Analytics | UC-08 | application_stack.py | jobs_service |
| 3.11 Validation | All | application_stack.py | All services |
| 3.12 Notification centre | All | persistence_stack.py, application_stack.py | notification_service |
| 3.13 Interview scheduling | UC-05 | application_stack.py | application_service, notification_service |
| 3.14 Bulk actions and export | UC-08 | application_stack.py | jobs_service |
| 3.15 Company teams | UC-09 | persistence_stack.py, application_stack.py | company_service, auth_service |
| 3.16 Verification documents, FR-16.1 to FR-16.3 | UC-02 | persistence_stack.py, application_stack.py | company_service |
| 3.17 CV parsing | UC-10 | ai_stack.py | ai_service |
| 3.18 AI assistance | UC-03, UC-10 | ai_stack.py, application_stack.py | ai_service, jobs_service |
| 3.19 Talent partners | UC-11, UC-12 | persistence_stack.py, application_stack.py | partner_service, application_service |
| 3.20 Messaging | UC-13 | persistence_stack.py, application_stack.py | messaging_service |
| 3.21 Discovery and invitations | UC-14 | persistence_stack.py, application_stack.py | jobs_service, application_service |
| 3.22 Completion and certificates | UC-15 | persistence_stack.py, application_stack.py | placement_service |
| 3.23 Portfolio | UC-01 | persistence_stack.py, application_stack.py | auth_service |
| 3.24 Language | All | application_stack.py | All services |

# Appendix D: UML Diagram Set

The diagrams below are listed with the section of this SRS each is derived from, so that no diagram has to be invented from scratch and none can drift away from the requirements. The as built set was delivered in November 2026 as SVG and PNG files. The use case diagram and the cloud architecture diagram are drawn for version 2.0 and appear in this document as Figures 3.1 and 7.1. The others show version 1 as built and are revised for version 2 as each phase is designed.

| Diagram | Purpose | Derived from |
| --- | --- | --- |
| Use case diagram (Figure 3.1) | The four actors, Google and the AI service as secondary actors, and every use case, marking those new in version 2.0. Drawn for version 2.0. | Section 3.25 |
| Cloud architecture diagram (Figure 7.1) | Every AWS service with the official AWS icons, the flows between them, and the version 2 components. Drawn for version 2.0. | Section 7 |
| Entity relationship diagram | The tables and their relationships. As built, to revise for version 2. | Sections 4.1 to 4.15 |
| Data flow diagrams, levels 0 to 2 | Context, the main processes and the application pipeline. As built, to revise for version 2. | Sections 3 and 7 |
| Class diagram | Users, Companies, Jobs, Applications, StatusHistory, Interview, Notification and Cv with attributes, multiplicities and relationships. As built, to revise for version 2. | Sections 4.1 to 4.15 |
| Sequence diagram: Google sign in | Browser, Cognito, Google, API Gateway and the auth service across first sign in and record creation. | Section 7.2.1 |
| Sequence diagram: document upload | Browser, API Gateway, storage service and S3, showing that the file never passes through Lambda. | Section 7.2.2 |
| Sequence diagram: application submission | Browser, ingestion service, DynamoDB, SQS, processor service, SNS and SES, including the dead letter path. | Section 7.2.3 |
| Sequence diagram: status change | Recruiter, jobs service, DynamoDB stream, notification service and SES. | Section 7.2.4 |
| Sequence diagram: interview scheduling | Recruiter, jobs service, the application record, notification service and the SES invitation carrying its iCalendar attachment. | Section 3.13 |
| State machine diagram | The application status lifecycle with the actor for each transition, and reinstatement. As built. A placement state machine follows in Phase 2. | Appendix A |
| Sequence diagram: reinstatement | Recruiter, application service, the stream, notification service and SES. As built. | Section 3.6 |
| Activity diagram | The company verification flow from registration through admin decision to first published posting. | UC-02 and UC-03 |
| Deployment diagram | Amplify, API Gateway, Lambda, DynamoDB, S3, SQS, SNS and SES within one region and account. | Section 7.3 |
| Component diagram | The two CDK stacks and the one way dependency between them. | Section 7.1 |

If the set has to be reduced for a submission, the use case diagram, the cloud architecture diagram, the class diagram and the state machine diagram are the four that carry the most information and should be kept.

# Appendix E: Release Plan

Position as at the date of this document.

| Release | Focus | Status |
| --- | --- | --- |
| Version 1 | Identity, data architecture, the application stack, notifications, interviews in rounds, analytics, the applicants directory, reinstatement, bulk actions and export, and the frontend for applicants, companies and admins. | Delivered and deployed to the development account |
| Phase 1 | Company team accounts, verification documents, CV parsing, match scores, the co-pilot and fraud scan, the admin verification queue and audit log. Decisions 8.5, 8.6 and 8.8 due. | Partially delivered; company and talent-partner verification review is implemented, other Phase 1 features remain planned |
| Phase 2 | Messaging, discovery and invitations, completion and certificates, talent partner rosters and mandates, English and French, SMS, the Trusted badge. Decisions 8.7 and 8.9 due. | Planned |
| Phase 3 | Partners drafting postings, partner analytics, portfolio, talent pool, interview scorecards and self scheduling. | Planned |
| Phase 4 | Community features from Section 9. | Planned |

The local project folder is job-internship-tracker, tracked with a CLAUDE.md synchronisation file that records the current phase and task state so that tooling and collaborators stay aligned with the position described here.

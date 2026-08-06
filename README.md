# Recruitment Management Module

## Module Overview

The Recruitment Management Module is a complete backend solution developed using Django, Django REST Framework, and PostgreSQL. It automates the organization's hiring process from job creation to employee onboarding.

The module provides APIs for job management, candidate applications, interview scheduling, offer generation, and onboarding while following enterprise backend architecture and best practices.

---

# Technology Stack

- Python 3.12+
- Django
- Django REST Framework
- PostgreSQL
- JWT Authentication
- Django ORM

---

# Features

## 1. Job Position Management

- Create Job Positions
- Update Job Positions
- Delete Job Positions
- List Available Jobs
- Search Jobs
- Filter Jobs
- Job Status Management
- Vacancy Management

### Job Details

- Job Code
- Title
- Department
- Employment Type
- Experience Required
- Salary Range
- Location
- Vacancies
- Description
- Status

---

## 2. Candidate Management

Supports complete candidate lifecycle.

### Features

- Apply for Job
- Resume Upload
- Candidate Profile
- Skills Management
- Experience Tracking
- Expected Salary
- Candidate Source
- Candidate Status Tracking

### Candidate Status

- Applied
- Shortlisted
- Interview Scheduled
- Interviewed
- Selected
- Rejected
- Offered
- Joined

---

## 3. Interview Management

Complete interview workflow.

### Features

- Schedule Interview
- Assign Interviewer
- Interview Type
- Interview Feedback
- Rating
- Interview Status

### Interview Types

- HR Interview
- Technical Interview
- Manager Interview

### Interview Status

- Scheduled
- Completed
- Cancelled

---

## 4. Offer Management

Manage candidate offers.

### Features

- Generate Offer
- Offer Acceptance
- Offer Rejection
- Expiry Validation
- Salary Management
- Joining Date

### Offer Status

- Pending
- Accepted
- Rejected
- Expired

---

## 5. Employee Onboarding

Automatically converts selected candidates into employees.

### Features

- Employee Creation
- User Account Creation
- Employee ID Generation
- Department Assignment
- Designation Assignment
- Salary Assignment
- Joining Date
- Onboarding Checklist

### Default Checklist

- Document Verification
- System Access
- Official Email Creation
- ID Card Generation
- Asset Allocation

---

# Business Workflow

```
Create Job
      │
      ▼
Candidate Applies
      │
      ▼
Resume Screening
      │
      ▼
Interview Scheduled
      │
      ▼
Interview Completed
      │
      ▼
Offer Generated
      │
      ▼
Offer Accepted
      │
      ▼
Employee Onboarding
      │
      ▼
Employee Created
      │
      ▼
User Account Created
```

---

# Module Structure

```
recruitment/

├── migrations/
├── services/
│   ├── recruitment_service.py
│   ├── interview_service.py
│   ├── offer_service.py
│   └── onboarding_service.py
│
├── tests/
│   ├── test_models.py
│   ├── test_serializers.py
│   ├── test_services.py
│   └── test_api.py
│
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── permissions.py
├── admin.py
└── apps.py
```

---

# Database Models

## JobPosition

Stores job openings.

### Fields

- job_code
- title
- department
- employment_type
- experience_required
- salary_min
- salary_max
- vacancies
- location
- description
- status

---

## Candidate

Stores candidate information.

### Fields

- candidate_id
- job_position
- first_name
- last_name
- email
- phone
- resume
- skills
- experience
- expected_salary
- current_company
- source
- status

---

## Interview

Stores interview details.

### Fields

- candidate
- interviewer
- interview_type
- scheduled_date
- feedback
- rating
- status

---

## Offer

Stores employment offers.

### Fields

- candidate
- offered_salary
- joining_date
- expiry_date
- notes
- status

---

## OnboardingChecklist

Stores onboarding tasks.

### Fields

- candidate
- task_name
- status

---

# Service Layer

The module follows Service Layer Architecture.

## RecruitmentService

- create_job()
- update_job()
- delete_job()
- apply_candidate()

---

## InterviewService

- schedule_interview()
- submit_feedback()

---

## OfferService

- generate_offer()
- accept_offer()
- reject_offer()

---

## OnboardingService

- onboard_employee()
- complete_task()
- get_pending_tasks()
- get_completed_tasks()

---

# API Endpoints

## Jobs

```
GET     /api/v1/recruitment/jobs/
POST    /api/v1/recruitment/jobs/
GET     /api/v1/recruitment/jobs/{id}/
PUT     /api/v1/recruitment/jobs/{id}/
DELETE  /api/v1/recruitment/jobs/{id}/
```

---

## Candidates

```
GET     /api/v1/recruitment/candidates/
POST    /api/v1/recruitment/candidates/
GET     /api/v1/recruitment/candidates/{id}/
PUT     /api/v1/recruitment/candidates/{id}/
DELETE  /api/v1/recruitment/candidates/{id}/
```

---

## Interviews

```
GET     /api/v1/recruitment/interviews/
POST    /api/v1/recruitment/interviews/
PUT     /api/v1/recruitment/interviews/{id}/
```

---

## Offers

```
GET     /api/v1/recruitment/offers/
POST    /api/v1/recruitment/offers/
PUT     /api/v1/recruitment/offers/{id}/
```

---

## Onboarding

```
POST /api/v1/recruitment/onboarding/
```

---

# Business Validations

- Unique Job Code
- Unique Candidate Email
- Resume Required
- Offer must be Accepted before Onboarding
- Prevent Duplicate Employees
- Prevent Duplicate User Accounts
- Auto Employee ID Generation
- Auto Onboarding Checklist Creation

---

# Security

- JWT Authentication
- Role-Based Access Control (RBAC)
- HR Permissions
- Admin Permissions
- Authenticated API Access

---

# Testing

Implemented comprehensive unit testing.

## Test Coverage

### Service Tests

- Create Job
- Apply Candidate
- Schedule Interview
- Submit Feedback
- Generate Offer
- Accept Offer
- Employee Onboarding

### API Tests

- Job CRUD APIs
- Candidate APIs
- Interview APIs
- Offer APIs
- Onboarding APIs

### Test Command

```bash
python manage.py test recruitment.tests -v 2
```

---

# Integration

The Recruitment module integrates with:

- Accounts Module
- Employee Module
- Department Module
- Authentication Module

---

# Project Status

**Module:** Recruitment Management

**Architecture:** Enterprise Service Layer

**Database:** PostgreSQL

**Authentication:** JWT

**API:** Django REST Framework

**Testing:** Completed

**Status:** Production Ready

---

# Author

**Enterprise HRMS Backend Project**

**Module:** Recruitment Management

**Framework:** Django + Django REST Framework

**Database:** PostgreSQL
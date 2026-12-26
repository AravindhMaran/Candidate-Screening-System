# Database Design

Every table also has these columns, left out of the diagram to keep it readable:

| Column | Purpose |
|---|---|
| `created_at`, `modified_at` | When the row was created and last changed (UTC) |
| `created_by`, `modified_by` | Which user did it; can be empty |
| `is_active` | `false` means soft-deleted |

PK = primary key, FK = foreign key, UK = unique.

## Diagram

```mermaid
erDiagram
    users ||--o{ resumes : uploads
    users ||--o{ applications : submits
    users |o--o{ applications : overrides
    skills ||--o{ skill_aliases : "also known as"
    skills ||--o{ job_skills : "asked for in"
    skills |o--o{ resume_skills : "recognised as"
    job_openings ||--o{ job_skills : needs
    job_openings ||--o{ questions : has
    job_openings ||--o{ applications : receives
    questions ||--|{ question_options : has
    resumes ||--o| personal_info : has
    resumes ||--o{ work_experiences : has
    resumes ||--o{ educations : has
    resumes ||--o{ resume_skills : has
    resumes ||--o{ certificates : has
    resumes ||--o{ achievements : has
    resumes ||--o{ applications : "used in"
    applications ||--o{ application_skills : "match details"
    applications ||--o| quiz_attempts : has
    quiz_attempts ||--o{ quiz_answers : has
    quiz_attempts ||--o{ quiz_events : logs
    questions ||--o{ quiz_answers : "answered in"
    question_options |o--o{ quiz_answers : "chosen in"

    users {
        int id PK
        string email UK
        string google_id UK "empty until first login"
        string full_name
        string role "user or admin"
        datetime last_login_at
    }
    skills {
        int id PK
        string name UK
    }
    skill_aliases {
        int id PK
        int skill_id FK
        string alias UK
    }
    job_openings {
        int id PK
        string title
        text description
        string status "draft, open or closed"
        int min_match_percent
        int pass_percent "admin only"
        int time_limit_minutes
    }
    job_skills {
        int id PK
        int job_opening_id FK
        int skill_id FK
        bool is_required
    }
    questions {
        int id PK
        int job_opening_id FK
        text question_text
        int position "order in the Excel file"
    }
    question_options {
        int id PK
        int question_id FK
        string label "A to D in the Excel file"
        text option_text
        bool is_correct "never sent to users"
    }
    resumes {
        int id PK
        int user_id FK
        string original_filename
        string stored_path
        string file_hash
        int file_size
        string status "parsed, wrong_format or failed"
        text raw_text
    }
    personal_info {
        int id PK
        int resume_id FK, UK
        string full_name
        string email
        string phone
        string linkedin_url
    }
    work_experiences {
        int id PK
        int resume_id FK
        string job_title
        string company
        date start_date
        date end_date
        bool is_current
        text description
    }
    educations {
        int id PK
        int resume_id FK
        string degree
        string institution
        int start_year
        int end_year
        string grade
    }
    resume_skills {
        int id PK
        int resume_id FK
        int skill_id FK "empty if not a known skill"
        string name
    }
    certificates {
        int id PK
        int resume_id FK
        string name
        string issuer
        int year
    }
    achievements {
        int id PK
        int resume_id FK
        text description
    }
    applications {
        int id PK
        int user_id FK
        int job_opening_id FK
        int resume_id FK
        int match_percent
        bool is_matched
        int override_by FK "admin who allowed the quiz"
        datetime override_at
    }
    application_skills {
        int id PK
        int application_id FK
        string skill_name
        bool is_required
        bool is_found
    }
    quiz_attempts {
        int id PK
        int application_id FK, UK
        string status "in_progress, submitted, expired or blocked"
        datetime started_at
        datetime expires_at
        datetime submitted_at
        int score "admin only"
        int total_questions
    }
    quiz_answers {
        int id PK
        int quiz_attempt_id FK
        int question_id FK
        int option_id FK "empty until answered"
        int position "shuffled question order"
        json option_order "shuffled option ids"
    }
    quiz_events {
        int id PK
        int quiz_attempt_id FK
        string event_type "left_page, right_click or copy_paste"
    }
```

## Unique pairs

| Table | Columns that must be unique together |
|---|---|
| `job_skills` | job_opening_id, skill_id |
| `question_options` | question_id, label |
| `applications` | user_id, job_opening_id |
| `quiz_answers` | quiz_attempt_id, question_id |

## Rules

1. A user can apply once per opening and has one quiz attempt per application.
2. Match % is the skills found divided by all skills listed for the opening. A match needs every required skill and at least `min_match_percent`.
3. An admin can let an unmatched candidate take the quiz. `override_by` and `override_at` record this, and `is_matched` stays unchanged.
4. Everyone gets all the questions for the opening. The backend shuffles the questions and options once, when the quiz starts, and saves the order. Refreshing the page keeps the same order.
5. Answers are sent as option ids, not letters, so shuffling does not affect scoring.
6. Questions cannot be changed once anyone has started the quiz for that opening.
7. Only admins can see scores, the pass mark and match results.
8. A resume in the wrong format does not create an application, so the user can upload again.
9. Users cannot delete a resume they have applied with. Only admins can.
10. Hard-deleting a user also removes their resumes, PDF files, applications and quiz data.
11. The first row in `quiz_events` for an attempt gives a warning. The second sets the attempt to `blocked` and scores the saved answers. Events within 2 seconds of the last recorded one are the same action and are not saved.

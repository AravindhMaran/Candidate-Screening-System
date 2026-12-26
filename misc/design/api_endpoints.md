# API Endpoints

**Status:** locked.

Every URL starts with `/api/v1`. The prefix is set once in `main.py`. The tables below show full URLs.

## Access

| Section | Who can use it |
|---|---|
| Login | Anyone for `login` and `callback`; logged-in users for `me` and `logout` |
| User | Logged-in users, for their own data only |
| Admin | Admins only |

## Login

| Method | URL | What it does |
|---|---|---|
| GET | `/api/v1/auth/google/login` | Sends the user to Google |
| GET | `/api/v1/auth/google/callback` | Google returns here; starts the session |
| GET | `/api/v1/auth/me` | Who is logged in, and their role |
| POST | `/api/v1/auth/logout` | Ends the session |

Google redirect URI for local development: `http://localhost:8000/api/v1/auth/google/callback`

## User

### Openings and applications

| Method | URL | What it does |
|---|---|---|
| GET | `/api/v1/openings` | List open job openings |
| GET | `/api/v1/openings/{id}` | One opening |
| POST | `/api/v1/openings/{id}/applications` | Upload a PDF: parses, matches and applies in one step |
| GET | `/api/v1/applications` | My applications |
| GET | `/api/v1/applications/{id}` | One application |

### Resumes

| Method | URL | What it does |
|---|---|---|
| GET | `/api/v1/resumes` | My resumes |
| GET | `/api/v1/resumes/{id}` | Extracted details |
| GET | `/api/v1/resumes/{id}/file` | Download my PDF |
| DELETE | `/api/v1/resumes/{id}` | Delete, if not used in an application |

### Quiz

| Method | URL | What it does |
|---|---|---|
| GET | `/api/v1/applications/{id}/quiz` | Instructions before starting; questions, saved answers and time left after |
| POST | `/api/v1/applications/{id}/quiz/start` | Shuffles the questions and options, and starts the timer |
| PUT | `/api/v1/applications/{id}/quiz/answers/{question_id}` | Save one answer |
| POST | `/api/v1/applications/{id}/quiz/submit` | Finish the quiz |
| POST | `/api/v1/applications/{id}/quiz/events` | Report leaving the page, right-click, copy or paste; replies `warning`, `blocked` or `ignored` |

## Admin

### Openings

| Method | URL | What it does |
|---|---|---|
| GET | `/api/v1/admin/openings` | List all openings |
| POST | `/api/v1/admin/openings` | Create an opening |
| GET | `/api/v1/admin/openings/{id}` | View an opening |
| PATCH | `/api/v1/admin/openings/{id}` | Edit, including skills and status |
| DELETE | `/api/v1/admin/openings/{id}` | Delete an opening |

### Skills

| Method | URL | What it does |
|---|---|---|
| GET | `/api/v1/admin/skills` | List skills and their aliases |
| POST | `/api/v1/admin/skills` | Add a skill with its aliases |
| PATCH | `/api/v1/admin/skills/{id}` | Edit a skill |
| DELETE | `/api/v1/admin/skills/{id}` | Delete a skill |

### Questions

| Method | URL | What it does |
|---|---|---|
| GET | `/api/v1/admin/questions/template` | Download the Excel template |
| GET | `/api/v1/admin/openings/{id}/questions` | List an opening's questions |
| POST | `/api/v1/admin/openings/{id}/questions/preview` | Check the Excel file and show errors and warnings; saves nothing |
| POST | `/api/v1/admin/openings/{id}/questions/import` | Save the questions, replacing any existing ones |
| PATCH | `/api/v1/admin/questions/{id}` | Edit one question |
| DELETE | `/api/v1/admin/questions/{id}` | Delete one question |

### Candidates

| Method | URL | What it does |
|---|---|---|
| GET | `/api/v1/admin/openings/{id}/applications` | Candidates and scores; `?matched=true` or `false` to filter |
| GET | `/api/v1/admin/applications/{id}` | Full view: details, skills found, score, answers, rule breaks and whether they were blocked |
| POST | `/api/v1/admin/applications/{id}/allow-quiz` | Let an unmatched candidate take the quiz |
| DELETE | `/api/v1/admin/applications/{id}` | Delete an application |
| GET | `/api/v1/admin/resumes/{id}/file` | Download the PDF |
| PATCH | `/api/v1/admin/resumes/{id}` | Correct parsed details |
| DELETE | `/api/v1/admin/resumes/{id}` | Delete a resume |

### Users and dashboard

| Method | URL | What it does |
|---|---|---|
| GET | `/api/v1/admin/users` | List users |
| GET | `/api/v1/admin/users/{id}` | View a user |
| PATCH | `/api/v1/admin/users/{id}` | Change role or active status |
| DELETE | `/api/v1/admin/users/{id}` | Delete a user |
| GET | `/api/v1/admin/stats` | Dashboard totals |

Admin deletes are soft by default. Adding `?permanent=true` makes them permanent.

## Response format

Every JSON response has the same shape. File downloads and the Google login redirects are the exceptions.

Success:

```json
{
  "request_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "timestamp": "2026-12-23T10:30:45Z",
  "code": 200,
  "message": "Openings loaded.",
  "data": []
}
```

Error:

```json
{
  "request_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "timestamp": "2026-12-23T10:30:45Z",
  "code": 409,
  "error_code": "ALREADY_APPLIED",
  "message": "You have already applied for this opening.",
  "data": null
}
```

## Rules

1. **Excel import:** errors, such as a missing correct answer, block the import. Options that stop making sense when shuffled, such as "All of the above" or "Both A and B", only give a warning.
2. **Nothing leaks to users:** scores, match results and correct answers never appear in user responses. The upload response only says what to show next: `quiz` or `received`.
3. **An unmatched resume is not an error.** It returns a success response with `received`. A resume in the wrong format is an error, and the user can upload again.
4. **Time limit:** the backend enforces it. Answers are saved one by one, so if time runs out or the browser closes, the saved answers are scored.
5. **Publishing:** an opening cannot be set to `open` without at least one skill and one question.
6. **Locked questions:** questions cannot be imported, edited or deleted once anyone has started the quiz for that opening.
7. **Allowed by an admin:** the candidate sees "Quiz available" on their dashboard. The system does not send emails.
8. **Corrected details:** editing a resume does not run the match again. The admin uses `allow-quiz` instead.
9. **One warning, then blocked:** the backend counts rule breaks. The first replies `warning`. The second replies `blocked`, ends the quiz and scores the saved answers. Repeats within 2 seconds reply `ignored`. After a block, saving an answer or submitting returns the error `QUIZ_BLOCKED`.
10. **Blocked by mistake:** an admin can permanently delete the application, so the candidate can apply again.

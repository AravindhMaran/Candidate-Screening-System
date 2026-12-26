# Implementation Plan

**Status:** the code for all eight phases has been written. This plan is kept as a record. To set up and run the project, see `README.md`.

This plan turns the agreed design into build steps. It does not repeat the design; see `TECH_STACK.md` and, in `misc/design/`, `project_flow.md`, `database_diagram.md` and `api_endpoints.md`.

## How we will work

- **Eight phases, each ending in something you can run and check.** From phase 3, each phase builds the backend and its screens together, so problems show up early.
- **Stop after every phase.** You review it and approve the next one.
- **A phase is finished only when** its tests pass, all earlier tests still pass, Ruff and the TypeScript check are clean, and you have tried it in the browser where it has a screen.
- **Changes to the design** are made in the design files first, then in code.

| Phase | What you will be able to do at the end | Needs |
|---|---|---|
| 1. Backend foundation | Start the API and see a health check and standard errors | Nothing |
| 2. Database | Create all 19 tables and the first admin | Phase 1 |
| 3. Login and frontend setup | Sign in with Google as a user or admin | Phase 2, Google client ID |
| 4. Openings and skills | Create and publish-check openings as an admin | Phase 3 |
| 5. Questions from Excel | Import questions and publish an opening | Phase 4 |
| 6. Resume upload and matching | Apply with a PDF and get matched or not | Phase 5 |
| 7. Quiz | Take the timed quiz, with one warning then a block | Phase 6 |
| 8. Admin results and final checks | Review candidates and run the full demo | Phase 7 |

## Needed before we start

| Item | Who | Needed by |
|---|---|---|
| Approval of this plan | You | Phase 1 |
| Google OAuth client ID and secret, with your test accounts added | You | Phase 3 |
| Reviewer feedback on `project_flow.pdf` | Reviewers | Phase 6 at the latest |
| One resume filled in with Word and saved as PDF | You | Phase 6 |

If the Google client ID is late, phase 3 can continue with a development-only login. It is off by default and the app refuses to start if it is on in production mode.

## Phase 1: Backend foundation

**Build**

1. Create the agreed folders, `pyproject.toml`, `.env.example` and `.gitignore`.
2. Install the Python libraries with `uv` into a virtual environment inside `Backend`. Exact versions are recorded in `uv.lock`.
3. `config/settings.py`: read settings from `.env`, and stop with a clear message if one is missing.
4. `utils/logger/logger.py`: log to the terminal with a `request_id`.
5. `utils/exceptions/`: `CustomAppException`, the error codes and the global handlers.
6. `schemas/response_schema.py`: the standard success and error format.
7. `main.py`: create the app, set the `/api/v1` prefix and add `GET /api/v1/health`.

**Tests:** a success, a `CustomAppException`, invalid data, an unknown URL and an unexpected bug all return the standard format. The bug's details never reach the response.

**Done when:** `uv run uvicorn src.main:app --reload` starts and the health check works.

## Phase 2: Database

**Build**

1. `database/database.py`: connection and sessions. SQLite ignores foreign keys unless told otherwise, so we switch them on for every connection.
2. `models/base_model.py`: `id` and the five audit columns, filled in automatically.
3. All 19 tables, one model file per table, with the unique rules from the design.
4. Alembic and the first migration, using batch mode because SQLite cannot change most columns directly.
5. `repositories/base_repository.py`: common queries that hide soft-deleted rows, plus soft and permanent delete.
6. `scripts/create_admin.py`: add the first admin by email.
7. `scripts/seed_skills.py`: add a starting list of skills and their other names.

**Tests:** audit columns are filled in; soft-deleted rows are hidden; duplicate applications are refused; permanently deleting a user removes their data but leaves records they only created or edited; the migration runs on an empty database.

**Done when:** one command creates the database and the script creates an admin.

## Phase 3: Login and frontend setup

**Backend**

1. `auth_router.py` and `auth_service.py`: Google sign-in with Authlib, and the user lookup described in the design.
2. A signed, HTTP-only session cookie.
3. `dependencies/`: `get_db`, `get_current_user` and `require_admin`.
4. The admin user URLs: list, view, change role, deactivate and delete. An admin cannot remove or demote themselves, so there is always one left.

**Frontend**

1. Create the Vite project in the agreed structure and install the npm packages.
2. The API client, which understands our standard format and error codes.
3. Shared components: button, input, table, modal, message and loading state.
4. Login page, user and admin layouts, and protected routes.
5. The admin users page.

During development, Vite forwards `/api` to the backend, so the browser sees one site and cookies work normally. Always open the app at `localhost`, not `127.0.0.1`, or the cookie will not be shared.

**Tests:** a new user is created once; a pre-added admin is recognised; an unverified email is refused; a deactivated user is blocked on their next request; a normal user gets 403 on every admin URL. Google is replaced by a stand-in during tests.

**Done when:** you can sign in with Google as an admin and as a user, and each sees the right pages.

## Phase 4: Openings and skills

**Backend**

1. Admin URLs for skills and their other names.
2. Admin URLs for openings, including required and optional skills, minimum match, pass mark and time limit.
3. Status rules: an opening cannot be published without at least one skill and one question.
4. User URLs that show only open openings, without the pass mark or minimum match.

**Frontend:** admin pages for skills and openings; user pages for the list of openings and one opening.

**Tests:** percentages must be 0 to 100; another name cannot belong to two skills; publishing without questions is refused; users never receive admin-only fields.

**Done when:** an admin can create a draft opening, and publishing it is refused because it has no questions yet.

## Phase 5: Questions from Excel

**Backend**

1. The downloadable Excel template.
2. `question_import_service.py`: read the file and return errors and warnings with row numbers.
3. Preview, which saves nothing, and import, which checks the file again and saves everything or nothing.
4. View, edit and delete questions, refused once anyone has started that quiz.

**Frontend:** upload, preview with errors and warnings by row, confirm, and a list with editing.

**Tests:** one file for each error and warning in the design; numbers stay as typed ("10", not "10.0"); a failure halfway saves nothing; importing again replaces the old questions; a renamed non-Excel file is refused.

**Done when:** you can import a file, fix a bad one using the messages, and publish the opening.

## Phase 6: Resume upload and matching

This is the riskiest phase, so the parser is built and tested on its own first, before any screens.

**Step A: template and test resumes**

1. `scripts/make_template.py`: the Word template.
2. `scripts/make_mock_resumes.py`: the test PDFs below.

| Test resume | Expected result |
|---|---|
| Good match | Matched |
| Missing one required skill | Not matched |
| Mechanical background | Not matched |
| Fresher with empty optional sections | Accepted |
| "Skills" instead of "Technical Skills" | Accepted |
| Missing the Education heading | Wrong format |
| Headings only, no details | Wrong format |
| Template with the sample text left in | Wrong format |
| Invoice or article | Wrong format |
| Scanned PDF | Failed |
| Password-protected, damaged, or a renamed file | Failed |

**Step B: parser**

1. `file_check_service.py`: the file and text checks.
2. `resume_parser_service.py`: find sections, check our format and extract the details.
3. `skill_matching_service.py`: other names, whole words, and symbols such as C++ and C#.

**Step C: upload and storage**

1. `storage_service.py`: save, open and delete PDFs under random names.
2. The upload URL, in this order: opening is open and not already applied for, file checks, parsing, matching, then saving.
3. User URLs for their own applications and resumes.

**Frontend:** upload page with the sample and template download, clear messages when the format is wrong, the "received" page, and the user's dashboard with extracted details.

**Tests:** every resume above; the skill examples from the design; a second application is refused; a wrong format does not use up the application; one user cannot open another's resume; a failed save leaves no PDF behind; responses never include the match result.

**Done when:** all test resumes give the expected result, and so does the one you made in Word.

## Phase 7: Quiz

**Backend**

1. Start: check permission, shuffle once, save the order and set the end time. Starting twice returns the same quiz.
2. Load the quiz: questions in the saved order, saved answers and time left.
3. Save an answer, submit, and score.
4. When time has run out, score the saved answers.
5. Rule breaks: ignore repeats within 2 seconds, warn on the first, block on the second.

**Frontend:** instructions with the rules, question page with previous and next, a timer based on the server's time, the warning message, and the submitted and blocked pages.

**Tests:** the order survives a refresh; correct answers never appear in any response; answers after the end time or a block are refused; an option from another question is refused; an unmatched candidate cannot start; scoring is right after shuffling; two different rule breaks block; repeats within 2 seconds do not. Tests control the clock, so they do not have to wait.

**Done when:** you have finished one quiz normally, let one run out of time, and been blocked in one.

## Phase 8: Admin results and final checks

**Build**

1. Candidate list for each opening, with filters for matched and not matched, and score, pass or fail, and status.
2. Candidate page: details, skills found and missing, answers, rule breaks and PDF download.
3. Correct parsed details, allow the quiz, and delete.
4. Dashboard totals.
5. `README.md`: how to set up and run everything.

**Final checks**

- Run the whole flow from the business diagram, start to finish, in the browser.
- Check every URL in `api_endpoints.md` as a visitor, a user, another user and an admin.
- Look through user responses for scores, match results or correct answers.
- Look through the logs for resume text or login details.
- Set up the project in a new folder using only the `README.md`.

**Done when:** all the checks pass and you can give the demo without help.

## Risks

| Risk | What we will do |
|---|---|
| PDFs saved from Word may give slightly different text from our generated ones | Test with real Word PDFs before building the upload screen |
| Google sign-in is not ready or is restricted by the company | Use the development-only login until it is |
| Rule-break detection differs between browsers | Test in Chrome and Edge, and say which browsers are supported |
| Git is not installed on this computer, so there is no history to go back to | Save a dated copy of the project after each approved phase, or ask IT for Git |
| Two people act at the same moment, such as a double click on Apply | The database enforces the unique rules, not only the code |

## Open questions and when they matter

These are the questions in section 10 of `project_flow.md`. If there is no answer by the phase shown, we use the default.

| Question | Phase | Default |
|---|---|---|
| Are the resume checks too strict? | 6 | As designed |
| Are the file limits right? | 6 | 5 MB, 100 characters |
| Is listing every skill a problem? | 6 | Rely on the quiz |
| Limit repeated uploads? | 6 | No limit |
| Warn if the resume email differs from the login email? | 8 | No warning |
| Can candidates finish if the opening closes? | 7 | Yes |
| Is one warning fair, and does right-click count? | 7 | One warning; it counts |

## Not included

AI parsing, scanned resumes, questions from PDF, emails, cloud storage and putting the app on a public server.

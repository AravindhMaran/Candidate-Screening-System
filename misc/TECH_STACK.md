# Tech Stack

Candidate screening system: users sign in, apply to a job opening with a PDF resume, and take a multiple-choice quiz if the resume matches the opening. Admins manage openings and review candidates.

**Status:** in use. The versions below were the latest published on 23 December 2026. The exact versions installed are pinned in `Backend/uv.lock` and `Frontend/package-lock.json`.

## Overview

| Layer | Choice |
|---|---|
| Backend | Python 3.14, FastAPI |
| Frontend | React, TypeScript, Vite |
| Database | SQLite, through SQLAlchemy |
| Login | Google sign-in (OpenID Connect) |
| Resume parsing | pdfplumber and our own rules, for resumes in our sample format |
| Question import | Excel (`.xlsx`), through openpyxl |
| File storage | Local `uploads/` folder |

## Backend

| Library | Version | License | Used for |
|---|---|---|---|
| FastAPI | 0.168.4 | MIT | REST API |
| Uvicorn | 0.58.0 | BSD-3-Clause | Running the API server |
| SQLAlchemy | 2.1.10 | MIT | Database models and queries, including the shared audit columns |
| Alembic | 1.20.1 | MIT | Database schema changes |
| Pydantic | 2.14.4 | MIT | Validating requests, responses and parsed resume data |
| pydantic-settings | 2.16.4 | MIT | Loading settings and secrets from `.env` |
| python-multipart | 0.0.37 | Apache-2.0 | Receiving file uploads |

### Login

| Library | Version | License | Used for |
|---|---|---|---|
| Authlib | 1.10.0 | BSD-3-Clause | Google sign-in |
| HTTPX | 0.29.0 | BSD-3-Clause | Authlib's requests to Google; also used in API tests |
| itsdangerous | 2.2.0 | BSD | Signing the session cookie |

### Resume parsing and question import

| Library | Version | License | Used for |
|---|---|---|---|
| pdfplumber | 0.11.11 | MIT | Reading text and its position from PDFs |
| openpyxl | 3.1.5 | MIT | Reading quiz questions from Excel |

Users see a sample resume on the upload screen and can download it as a Word template. They fill it in, save it as a PDF and upload it.

All resume details are found with our own rules, using Python's built-in `re` module and a list of known skills and their variants (such as "JS" and "JavaScript").

## Frontend

| Library | Version | License | Used for |
|---|---|---|---|
| React and React DOM | 19.3.1 | MIT | User interface |
| TypeScript | 7.1.2 | Apache-2.0 | Type checking |
| Vite | 8.4.5 | MIT | Development server and builds |
| React Router | 8.5.5 | MIT | Page navigation and admin-only routes |
| TanStack Query | 5.108.9 | MIT | Loading and caching API data |
| Tailwind CSS | 4.3.5 | MIT | Styling |

Supporting packages: `@vitejs/plugin-react`, `@tailwindcss/vite`, `@types/react` and `@types/react-dom`.

## Development and testing only

The running app does not need these.

| Tool | Version | License | Used for |
|---|---|---|---|
| pytest | 9.2.0 | MIT | Backend tests |
| Ruff | 0.17.8 | MIT | Python linting and formatting |
| Vitest | 5.1.2 | MIT | Frontend tests, with `jsdom` and `@testing-library/react` |
| python-docx | 1.2.0 | MIT | Creating the Word resume template |
| ReportLab | 5.2.0 | BSD | Generating mock PDF resumes for testing |

## What you need to run it

- Python 3.14
- Node.js 22.22 or later (24 or 26 recommended)
- A Google OAuth client ID and secret, which are free to create in Google Cloud Console
- Internet access for Google sign-in

SQLite comes with Python, so there is no database to install. No GPU, AI model or paid API is needed.

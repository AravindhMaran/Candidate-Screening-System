# Candidate Screening System

Admins post job openings with a quiz. Candidates sign in with Google and upload a PDF resume. If their skills match the opening, they take a timed quiz. Only admins see match results and scores.

| Folder | What is in it |
|---|---|
| `Backend/` | The API: Python, FastAPI and SQLite |
| `Frontend/` | The website: React, TypeScript and Vite |
| `misc/` | Everything that is not code: the design documents, the plan, and sample questions and resumes to try |

Start with `misc/design/project_flow.md` to understand the project.

## What you need

- Python, to install uv. The project itself uses Python 3.14, which `uv sync` downloads if you do not have it
- Node.js 22.22.2 or later in version 22, 24.15 or later in version 24, or 26 or later. Check with `node --version`
- uv, which installs the Python libraries: `python -m pip install --user uv`
- A Google OAuth client ID and secret (see below)
- Chrome or Edge

## Google sign-in

In [Google Cloud Console](https://console.cloud.google.com/), under **Google Auth Platform**:

1. Create an OAuth client of type **Web application**.
2. Add this authorized redirect URI, exactly: `http://localhost:8000/api/v1/auth/google/callback`
3. While the app is in testing, add the Google account of everyone who will sign in as a test user.

## Set up the backend

The commands here are for Windows PowerShell. Start in the project folder.

```powershell
cd Backend
python -m uv sync
Copy-Item .env.example .env
```

Create a session secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `.env` and fill in `SESSION_SECRET`, `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. Never share this file.

Create the database, the skills list and the first admin. **Before running the last command, replace `name@example.com` and `Full Name`** with the Google account and name of the admin:

```powershell
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m scripts.seed_skills
.venv\Scripts\python.exe -m scripts.create_admin name@example.com "Full Name"
```

If you used the wrong email, run the last command again with the right one. You can then delete the wrong account under **Users**.

## Set up the frontend

Open a second terminal in the project folder.

```powershell
cd Frontend
npm.cmd ci
```

## Run it

In the first terminal, inside `Backend`:

```powershell
.venv\Scripts\python.exe -m uvicorn src.main:app --reload
```

In the second, inside `Frontend`:

```powershell
npm.cmd run dev
```

Open <http://localhost:5173>. Use `localhost`, not `127.0.0.1`, or signing in will not work.

In development, the API can also be tried at <http://localhost:8000/docs>.

## Try the whole flow

You need two Google accounts: the admin, and a candidate. A second browser or a private window lets you stay signed in as both.

1. **Admin:** under **Openings**, create an opening. For the sample resumes, add the skills React, JavaScript and CSS, and make React required.
2. **Admin:** open its **Questions** and import `misc/sample_questions/react_questions.xlsx`.
3. **Admin:** publish the opening.
4. **Candidate:** open it and upload a resume. `misc/sample_resumes/good_match.pdf` matches this opening, and `mechanical_background.pdf` in the same folder does not.
5. **Candidate:** take the quiz. Leaving the page for more than 2 seconds, right-clicking, copying, cutting or pasting gives one warning. The second time, whichever it is, ends the quiz.
6. **Admin:** see the result under **Candidates**.

Each candidate can apply once for each opening. To let someone try again, an admin deletes their application permanently.

## Run the checks

In `Backend`:

```powershell
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m ruff check src scripts
```

In `Frontend`:

```powershell
npm.cmd test
npm.cmd run typecheck
```

## Where the data is

| Data | Place |
|---|---|
| Database | `Backend/data/app.db` |
| Uploaded PDFs | `Backend/storage/resumes/` |
| Settings and secrets | `Backend/.env` |

All three are private and are left out of Git. To back up the project, stop the backend and copy all three.

## If something goes wrong

| Problem | What to do |
|---|---|
| `Missing or invalid settings` | Fill in the settings it names in `Backend/.env` |
| Google says `redirect_uri_mismatch` | Check the redirect URI in Google Cloud Console, character by character |
| Google says access is blocked | Add the account as a test user |
| `no such table` | Run `.venv\Scripts\python.exe -m alembic upgrade head` |
| Port 8000 or 5173 is in use | Close the other terminal that is running the app |
| `uv trampoline failed` | The project folder was moved or renamed. Use the commands in this file, which still work |
| `No module named uv` | Install it with `python -m pip install --user uv`. If it is already installed, the terminal is using the project's own Python: type `deactivate`, then try again |
| `The module '.venv' could not be loaded` | Check that you are in `Backend`, then run `python -m uv sync` to create `.venv` |
| `Cannot find native binding` | Node.js is probably too old. Update it, open a new terminal, then run `npm.cmd ci` again. Do not delete `package-lock.json` |
| `running scripts is disabled` | Type `npm.cmd` instead of `npm` |

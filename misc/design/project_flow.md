# Candidate Screening System: Business and Technical Flow

**Status:** built. This document describes the design that the code follows.

Admins post job openings with a quiz. Candidates upload a resume, and only those whose resume matches the opening take the quiz. Candidates never see their match result or score.

**For reviewers:** please check that each flow makes sense and look for missing cases. Section 10 lists the points where we most want your opinion.

## 1. Business flow

```mermaid
flowchart TD
    subgraph ADMIN["Admin prepares the opening"]
        A1["A team asks for people<br/>e.g. four developers"] --> A2["Create a job opening<br/>with the skills needed"]
        A2 --> A3["Upload quiz questions<br/>from Excel"]
        A3 --> A4["Publish the opening"]
    end
    subgraph USER["Candidate applies"]
        U1["Sign in with Google"] --> U2["Choose an opening"]
        U2 --> U3["Upload resume PDF<br/>in our sample format"]
        U3 --> U4{"Valid resume in<br/>our format?"}
        U4 -- "No" --> U5["Explain what is wrong"]
        U5 --> U3
        U4 -- "Yes" --> U6{"Skills match<br/>the opening?"}
        U6 -- "Yes" --> U7["Take the timed quiz"]
        U6 -- "No" --> U8["Your response<br/>has been received"]
        U7 --> U8
    end
    subgraph REVIEW["Admin reviews"]
        R1["See matched and unmatched<br/>candidates, with scores"] --> R2["If a good candidate was missed,<br/>allow them to take the quiz"]
    end
    A4 --> U2
    U8 --> R1
    R2 -.-> U7
```

- **Wrong format is different from not matched.** A candidate with the wrong format can upload again. A candidate who does not match has used their one application for that opening.
- **The final message does not reveal the match result.** It is the same whether or not they matched. Only a candidate blocked during the quiz sees a different one (section 8).
- **The admin can correct a wrong rejection** by allowing that candidate to take the quiz.

## 2. How the system is put together

```mermaid
flowchart LR
    B["Browser<br/>React"] --> R["Router<br/>receives the request"]
    R --> D["Dependencies<br/>logged in? admin?"]
    D --> S["Service<br/>rules and logic"]
    S --> P["Repository<br/>database queries"]
    P --> DB[("SQLite")]
    S --> F["storage/resumes<br/>PDF files"]
    S -. "any error" .-> E["Global error handler<br/>one error format"]
    E -.-> B
```

The backend uses Python and FastAPI. Every request follows the same path, and all URLs start with `/api/v1`. Resume details are found with our own rules, not AI.

## 3. Login

```mermaid
sequenceDiagram
    actor U as User
    participant B as Backend
    participant G as Google
    participant D as Database
    U->>B: Click Sign in with Google
    B->>G: Send user to Google
    U->>G: Sign in
    G->>B: Return a one-time code
    B->>G: Exchange the code for identity details
    G-->>B: Google ID, email and name
    B->>D: Find the user, or create one
    alt Account is deactivated
        B-->>U: Login refused
    else Account is active
        B-->>U: Signed session cookie
    end
```

1. We never see or store a password. Google confirms who the user is.
2. We look for the user by Google ID, then by verified email. If neither exists, we create a normal user.
3. The first admin is added by a script on the server. Nobody can sign up as an admin.
4. The browser gets a signed cookie that page scripts cannot read. On every request, the backend loads the user again, so a deactivated user is blocked immediately.

## 4. Excel questions to database

The admin downloads our Excel template. Each row is one question:

| Question | Option A | Option B | Option C | Option D | Correct Answer |
|---|---|---|---|---|---|
| What is 3 + 2 * 2 in Python? | 10 | 8 | 7 | 12 | C |

```mermaid
flowchart TD
    X1["Admin uploads the Excel file"] --> X2{"Is it .xlsx, within the size limit,<br/>with our column headings?"}
    X2 -- "No" --> X3["Reject the file<br/>and explain why"]
    X2 -- "Yes" --> X4["Read each row with openpyxl<br/>Trim spaces, skip blank rows"]
    X4 --> X5["Check every row"]
    X5 --> X6["Show a preview with errors<br/>and warnings. Nothing is saved."]
    X6 --> X7{"Any errors?"}
    X7 -- "Yes" --> X8["Admin fixes the file"]
    X8 --> X1
    X7 -- "No" --> X9["Admin confirms the import"]
    X9 --> X10["Check the file again, then<br/>save everything together"]
    X10 --> X11[("questions and<br/>question_options")]
```

**What we check in each row**

| Problem | Result |
|---|---|
| Question is empty | Error |
| One of the four options is empty | Error |
| Correct answer is not A, B, C or D | Error |
| Two options in the same question are identical | Error |
| The same question appears twice | Warning |
| An option says "All of the above" or "Both A and B" | Warning, because options are shuffled |

Errors block the import and show the row number. Warnings do not.

**How one row is stored**

The example above becomes one row in `questions` and four rows in `question_options`:

| Table | What is saved |
|---|---|
| `questions` | id 1, "What is 3 + 2 * 2 in Python?", position 1 |
| `question_options` | question 1, label A, "10", correct: no |
| `question_options` | question 1, label B, "8", correct: no |
| `question_options` | question 1, label C, "7", correct: **yes** |
| `question_options` | question 1, label D, "12", correct: no |

- **All or nothing:** everything is saved in one database transaction. If one row fails, none are saved.
- **A new import replaces the old questions** for that opening.
- **Questions lock** once anyone has started the quiz, so earlier scores stay correct.
- **We do not keep the Excel file,** only the questions.

## 5. Checking that the PDF is a resume in our format

A candidate could upload any PDF, such as an invoice or a book chapter. The upload has to pass four checks, in this order. The first failure stops the process.

```mermaid
flowchart TD
    P1["Candidate uploads a file"] --> P2{"1. Is it really a PDF<br/>within the size limit?"}
    P2 -- "No" --> E1["Please upload a PDF"]
    P2 -- "Yes" --> P3{"2. Can we open it<br/>and read text?"}
    P3 -- "No" --> E2["This looks scanned, damaged<br/>or password-protected"]
    P3 -- "Yes" --> P4{"3. Are all our section<br/>headings there?"}
    P4 -- "No" --> E3["Use the sample format<br/>Missing: Education"]
    P4 -- "Yes" --> P5{"4. Are the key details<br/>filled in?"}
    P5 -- "No" --> E4["Use the sample format<br/>Missing: email address"]
    P5 -- "Yes" --> P6["Accepted as a resume<br/>Continue to extraction"]
```

| Check | What we look at |
|---|---|
| **1. Real PDF** | The file ends in `.pdf`, its content starts with `%PDF`, and it is no larger than 5 MB. Checking the content catches other files renamed to `.pdf`. |
| **2. Readable text** | pdfplumber can open it, and it has at least 100 characters of text. A scanned resume is only a picture, so it has almost none. |
| **3. Our headings** | All five headings are present, each on its own line: Work Experience, Education, Technical Skills, Certificates, Achievements and Awards. |
| **4. Key details** | There is a name, email and phone number, at least one education entry in our layout, and at least one skill. Sample text left in the template is rejected. |

**Our sample format**

```
FULL NAME
Email: ...  |  Phone: ...  |  LinkedIn: ...
WORK EXPERIENCE
Job Title | Company | Jan 2023 - Present
- What you did
EDUCATION
Degree | College | 2019 - 2023 | 8.2 CGPA
TECHNICAL SKILLS
Python, SQL, React
CERTIFICATES
Certificate Name | Issuer | 2024
ACHIEVEMENTS AND AWARDS
- Award or achievement
```

- **Small differences are fine:** any letter case, and common alternatives such as "Skills" for "Technical Skills".
- **Some sections can be empty:** Work Experience, Certificates and Achievements need the heading, but freshers may have nothing to put under them.
- **Why other PDFs fail:** an invoice or article will not have our five headings. A page with only the headings fails check 4.
- **What this cannot do:** it checks the layout, not the truth. Someone could still write false details in the right format.
- **Rejected files are not kept.** We record that an upload failed and why, but not the file or its text. The candidate can try again.

## 6. Extracting and saving the details

```mermaid
flowchart LR
    T1["Text from<br/>the PDF"] --> T2["Split into sections<br/>using the headings"]
    T2 --> T3["Read each section<br/>with its own rules"]
    T3 --> T4["Check the<br/>extracted data"]
    T4 --> T5["Save the PDF<br/>on disk"]
    T5 --> T6[("Save the details<br/>in the database")]
```

| Section | How we read it | Saved in |
|---|---|---|
| Top of the page | First line is the name; patterns find the email, phone and LinkedIn link | `personal_info` |
| Work Experience | Split each job line at the vertical bars into title, company and dates; lines starting with a dash are the description | `work_experiences` |
| Education | Split at the vertical bars into degree, college, years and grade | `educations` |
| Technical Skills | Split at commas | `resume_skills` |
| Certificates | Split at the vertical bars into name, issuer and year | `certificates` |
| Achievements | One entry per line | `achievements` |

- **The PDF is stored in** `storage/resumes/` under a random name. The database keeps the original name and the path.
- **The full text is kept too,** so nothing is lost if a line cannot be split. An admin can correct the details.
- **If saving to the database fails,** the PDF is removed, so the two never disagree.

## 7. Matching the resume to the opening

```mermaid
flowchart TD
    M1["Take the opening's skill list"] --> M2["Look for each skill and its<br/>other names in the resume"]
    M2 --> M3{"All required<br/>skills found?"}
    M3 -- "No" --> M6["Not matched"]
    M3 -- "Yes" --> M4{"Match % at or above<br/>the minimum?"}
    M4 -- "No" --> M6
    M4 -- "Yes" --> M5["Matched: go to the quiz"]
    M5 --> M7[("Save the result and<br/>each skill found or missing")]
    M6 --> M7
```

**Match % = skills found ÷ all skills listed for the opening**

Example: an opening needs Python (required), SQL (required), React (optional) and Docker (optional), with a minimum of 60%.

| Candidate | Skills found | Match % | Result |
|---|---|---|---|
| Asha | Python, SQL, React | 75% | Matched |
| Ravi | Python, React, Docker | 75% | Not matched: SQL is required |
| Meena | AutoCAD, SolidWorks | 0% | Not matched |

- **Other names count:** "JS" counts as JavaScript. Admins manage this list.
- **Whole words only:** "JavaScript" does not count as "Java".
- **Very short names,** such as C, R and Go, are only looked for in Technical Skills, to avoid false matches.
- **We save which skills were found,** so the admin can see why someone did not match.

## 8. Taking the quiz

```mermaid
sequenceDiagram
    actor C as Candidate
    participant F as Frontend
    participant B as Backend
    participant D as Database
    C->>F: Click Start Assessment
    F->>B: Start quiz
    B->>B: Is this candidate allowed? Already started?
    B->>D: Save the shuffled order and end time
    B-->>F: Questions without correct answers
    loop Each answer
        C->>F: Choose an option
        F->>B: Send the option id
        B->>B: Is there time left?
        B->>D: Save the answer
    end
    C->>F: Click Submit
    F->>B: Submit quiz
    B->>D: Work out and save the score
    B-->>F: Your response has been received
```

- **Shuffling happens in the backend,** once, when the quiz starts. Both the questions and their options are shuffled. The order is saved, so refreshing the page does not change it.
- **Answers are sent as option ids, not letters,** so shuffling does not affect the score.
- **The backend controls the time.** Changing the timer in the browser does not give extra time.
- **If time runs out or the browser closes,** the saved answers still count. The score is worked out the next time the candidate or an admin opens that quiz.
- **Scoring:** one mark per correct answer, with no negative marks. The candidate passes if their percentage reaches the opening's pass mark. Only admins see this.

**One warning, then blocked**

```mermaid
flowchart TD
    C1["Candidate leaves the page,<br/>right-clicks, copies or pastes"] --> C2["Browser tells the backend"]
    C2 --> C3{"Within 2 seconds of<br/>the last one recorded?"}
    C3 -- "Yes" --> C4["Ignore it: same action"]
    C3 -- "No" --> C5[("Record it in<br/>quiz_events")]
    C5 --> C6{"First or second?"}
    C6 -- "First" --> C7["Show the only warning<br/>The quiz continues"]
    C6 -- "Second" --> C8["Block: end the quiz and<br/>score the saved answers"]
```

- **The rule is shown before the quiz starts,** on the instructions page.
- **Any two actions count,** even if they are different, such as one tab switch and one right-click. Right-click, copy and paste are also prevented from working.
- **The backend does the counting,** so refreshing the page does not reset it.
- **What the candidate sees:** "Your quiz has ended because the test rules were broken twice." Only this quiz ends. They can still log in and apply for other openings.
- **What the admin sees:** the status "Blocked", the score so far, and what happened and when.
- **Avoiding unfair blocks:** losing focus only counts if it lasts more than 2 seconds, so a brief pop-up is ignored. Refreshing the page does not count, because the browser reports an absence only when the candidate comes back to the same page.
- **If someone is blocked by mistake,** an admin can permanently delete the application, and the candidate can apply again.
- **What this cannot catch:** a phone or second computer. A skilled person could also stop the browser from reporting. It discourages cheating but cannot fully prevent it.

## 9. When something goes wrong

Every expected error is raised as a `CustomAppException`. One global handler turns it into a standard response:

```json
{
  "request_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "timestamp": "2026-12-23T10:30:45Z",
  "code": 422,
  "error_code": "RESUME_WRONG_FORMAT",
  "message": "Please use the sample format. Missing: Education.",
  "data": null
}
```

- **Unexpected bugs** return a general message. The details go only to our logs, with the same `request_id`.
- **Not matching is not an error.** It is a normal result, so it returns a success response.
- **Logs never contain** resume text or login details.

## 10. What we would like reviewers to check

1. **Resume checks:** are the five headings and key details in section 5 too strict, too loose or about right?
2. **Limits:** we suggest 5 MB for files and at least 100 characters of text. Are these reasonable?
3. **Matching:** we look for skills in the whole resume, so someone could simply list every skill. Is the quiz enough to catch this?
4. **Repeated uploads:** a candidate can retry a wrong format as often as they like. Should we limit this?
5. **Different email:** should we warn the admin if the email in the resume is not the one used to log in?
6. **Closing an opening:** should candidates who have already started the quiz be allowed to finish? We suggest yes.
7. **One warning:** is it fair to block a candidate on the second action, and should right-click count the same as leaving the page?

## Related documents

- `database_diagram.md`: all tables and how they connect
- `api_endpoints.md`: all API URLs

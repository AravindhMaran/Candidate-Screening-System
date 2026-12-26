const sample = `ASHA VERMA
Email: asha@example.com  |  Phone: +91 98400 12345  |  LinkedIn: linkedin.com/in/asha

WORK EXPERIENCE
Frontend Developer | Bluepeak Software | Jan 2023 - Present
• Built the customer dashboard in React

EDUCATION
B.Tech Computer Science | Anna University | 2017 - 2021 | 8.2 CGPA

TECHNICAL SKILLS
JavaScript, React, HTML, CSS

CERTIFICATES
Meta Front-End Developer | Coursera | 2022

ACHIEVEMENTS AND AWARDS
• Won the 2020 college hackathon`;

/** Shows the layout a resume must follow, with the template to download. */
export function SampleFormat() {
  return (
    <div className="space-y-3">
      <p>
        Your resume must follow our format. The easiest way is to fill in{" "}
        <a
          href="/resume_template.docx"
          download
          className="focus-ring rounded-sm text-link underline underline-offset-2"
        >
          our Word template
        </a>{" "}
        and save it as a PDF.
      </p>
      <ul className="list-outside list-disc space-y-1 pl-5 text-sm text-muted">
        <li>Keep all five headings, even if you have nothing to write under one.</li>
        <li>Keep the vertical bars ( | ) between the parts of a line.</li>
        <li>Remove any sample text that you do not replace.</li>
      </ul>
      <details className="rounded-md border border-line bg-surface text-sm">
        <summary className="focus-ring cursor-pointer rounded-md px-3.5 py-2 font-medium hover:bg-hover">
          See a sample resume
        </summary>
        <pre className="border-t border-line px-3.5 py-3 font-sans text-sm break-words whitespace-pre-wrap">
          {sample}
        </pre>
      </details>
    </div>
  );
}

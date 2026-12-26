import { Download } from "lucide-react";
import type { ReactNode } from "react";

import type { ResumeDetails } from "@/types/resume";
import { formatMonth } from "@/utils/formatDate";

/** Joins the parts that are known, such as company and dates. */
function joined(...parts: (string | number | null)[]): string {
  return parts.filter((part) => part !== null && part !== "").join(" · ");
}

function jobDates(job: ResumeDetails["work_experiences"][number]): string | null {
  if (!job.start_date) return null;
  const end = job.is_current ? "Present" : job.end_date && formatMonth(job.end_date);
  return [formatMonth(job.start_date), end].filter(Boolean).join(" – ");
}

function studyYears(study: ResumeDetails["educations"][number]): string {
  const end = study.end_year ?? (study.start_year ? "Present" : null);
  return [study.start_year, end].filter(Boolean).join(" – ");
}

interface ResumeViewProps {
  resume: ResumeDetails;
  /** Where the PDF can be downloaded. */
  fileUrl: string;
}

/** What was read from the resume, laid out like a sheet of paper. */
export function ResumeView({ resume, fileUrl }: ResumeViewProps) {
  const person = resume.personal_info;
  return (
    <div className="mx-auto max-w-[52rem]">
      <p className="mb-2.5 flex items-center justify-between gap-4">
        <span className="section-title">Resume</span>
        <a
          href={fileUrl}
          download
          className="focus-ring flex min-w-0 items-center gap-1.5 rounded-sm text-sm text-link hover:underline"
        >
          <Download aria-hidden="true" className="size-4 shrink-0" />
          <span className="min-w-0 break-all">{resume.original_filename}</span>
        </a>
      </p>
      <article className="space-y-6 rounded-sm border border-line bg-surface px-5 py-6 leading-relaxed break-words sm:px-11 sm:py-9">
        <header>
          <h2 className="text-[1.3125rem] leading-tight font-bold tracking-tight">
            {person.full_name}
          </h2>
          <p className="mt-1 text-muted">{joined(person.email, person.phone)}</p>
          {person.linkedin_url && (
            <a
              href={person.linkedin_url}
              target="_blank"
              rel="noreferrer"
              className="focus-ring rounded-sm break-all text-link hover:underline"
            >
              {person.linkedin_url}
            </a>
          )}
        </header>
        <Section title="Work experience" isEmpty={resume.work_experiences.length === 0}>
          {resume.work_experiences.map((job, index) => (
            <div key={index}>
              <p className="font-semibold">{job.job_title}</p>
              <p className="text-sm text-muted">{joined(job.company, jobDates(job))}</p>
              {job.description && (
                <ul className="mt-1 list-outside list-disc space-y-0.5 pl-5">
                  {job.description.split("\n").map((line, number) => (
                    <li key={number}>{line}</li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </Section>
        <Section title="Education" isEmpty={resume.educations.length === 0}>
          {resume.educations.map((study, index) => (
            <div key={index}>
              <p className="font-semibold">{study.degree}</p>
              <p className="text-sm text-muted">
                {joined(study.institution, studyYears(study), study.grade)}
              </p>
            </div>
          ))}
        </Section>
        <Section title="Technical skills" isEmpty={resume.skills.length === 0}>
          <p>{resume.skills.join(", ")}</p>
        </Section>
        <Section title="Certificates" isEmpty={resume.certificates.length === 0}>
          {resume.certificates.map((certificate, index) => (
            <div key={index}>
              <p className="font-semibold">{certificate.name}</p>
              <p className="text-sm text-muted">{joined(certificate.issuer, certificate.year)}</p>
            </div>
          ))}
        </Section>
        <Section title="Achievements and awards" isEmpty={resume.achievements.length === 0}>
          <ul className="list-outside list-disc space-y-0.5 pl-5">
            {resume.achievements.map((achievement, index) => (
              <li key={index}>{achievement}</li>
            ))}
          </ul>
        </Section>
      </article>
    </div>
  );
}

interface SectionProps {
  title: string;
  isEmpty: boolean;
  children: ReactNode;
}

function Section({ title, isEmpty, children }: SectionProps) {
  return (
    <section>
      <h3 className="section-title mb-2 border-b border-line pb-1">{title}</h3>
      {isEmpty ? (
        <p className="text-muted">Nothing listed.</p>
      ) : (
        <div className="space-y-3">{children}</div>
      )}
    </section>
  );
}

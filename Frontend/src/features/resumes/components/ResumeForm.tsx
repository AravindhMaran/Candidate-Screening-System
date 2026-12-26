import { Plus, X } from "lucide-react";
import { type FormEvent, type ReactNode, useState } from "react";

import { Button, ButtonLink } from "@/components/Button";
import { Checkbox } from "@/components/Checkbox";
import { FormBar } from "@/components/FormBar";
import { Input, TextArea } from "@/components/Input";
import { Message } from "@/components/Message";
import { type ResumeCorrections, useCorrectResume } from "@/features/resumes/api/resumes";
import type { ResumeDetails } from "@/types/resume";

const newJob = {
  job_title: "",
  company: null,
  start_date: null,
  end_date: null,
  is_current: false,
  description: null,
};
const newStudy = { degree: "", institution: null, start_year: null, end_year: null, grade: null };
const newCertificate = { name: "", issuer: null, year: null };

const lines = (text: string) => text.split("\n").filter((line) => line.trim() !== "");
const toYear = (text: string) => (text === "" ? null : Number(text));
/** Dates are saved as the first day of the month. */
const toDate = (month: string) => (month === "" ? null : `${month}-01`);
const toMonth = (date: string | null) => date?.slice(0, 7) ?? "";

interface ResumeFormProps {
  resume: ResumeDetails;
  cancelTo: string;
  onSaved: () => void;
}

export function ResumeForm({ resume, cancelTo, onSaved }: ResumeFormProps) {
  const [person, setPerson] = useState(resume.personal_info);
  const [jobs, setJobs] = useState(resume.work_experiences);
  const [studies, setStudies] = useState(resume.educations);
  const [skills, setSkills] = useState(resume.skills.join("\n"));
  const [certificates, setCertificates] = useState(resume.certificates);
  const [achievements, setAchievements] = useState(resume.achievements.join("\n"));
  const correctResume = useCorrectResume(resume.id);

  function save(event: FormEvent) {
    event.preventDefault();
    const corrections: ResumeCorrections = {
      personal_info: person,
      work_experiences: jobs,
      educations: studies,
      skills: lines(skills),
      certificates,
      achievements: lines(achievements),
    };
    correctResume.mutate(corrections, { onSuccess: onSaved });
  }

  return (
    <form onSubmit={save} className="flex flex-1 flex-col bg-surface">
      <div className="grid grid-cols-1 flex-1 lg:grid-cols-2">
        <div className="gutter space-y-8 py-6">
          <fieldset className="grid grid-cols-1 min-w-0 gap-4 sm:grid-cols-2">
            <legend className="section-title mb-3">Personal details</legend>
            <Input
              label="Full name"
              required
              value={person.full_name}
              onChange={(event) => setPerson({ ...person, full_name: event.target.value })}
            />
            <Input
              label="Email"
              type="email"
              required
              value={person.email}
              onChange={(event) => setPerson({ ...person, email: event.target.value })}
            />
            <Input
              label="Phone"
              required
              value={person.phone}
              onChange={(event) => setPerson({ ...person, phone: event.target.value })}
            />
            <Input
              label="LinkedIn address"
              type="url"
              value={person.linkedin_url ?? ""}
              onChange={(event) => setPerson({ ...person, linkedin_url: event.target.value })}
            />
          </fieldset>

          <Rows title="Work experience" noun="job" rows={jobs} blank={newJob} onChange={setJobs}>
            {(job, change) => (
              <>
                <Input
                  label="Job title"
                  required
                  value={job.job_title}
                  onChange={(event) => change({ job_title: event.target.value })}
                />
                <Input
                  label="Company"
                  value={job.company ?? ""}
                  onChange={(event) => change({ company: event.target.value })}
                />
                <Input
                  label="Start month"
                  type="month"
                  value={toMonth(job.start_date)}
                  onChange={(event) => change({ start_date: toDate(event.target.value) })}
                />
                <Input
                  label="End month"
                  type="month"
                  disabled={job.is_current}
                  value={toMonth(job.end_date)}
                  onChange={(event) => change({ end_date: toDate(event.target.value) })}
                />
                <Checkbox
                  className="sm:col-span-2"
                  checked={job.is_current}
                  onChange={(event) =>
                    change({
                      is_current: event.target.checked,
                      end_date: event.target.checked ? null : job.end_date,
                    })
                  }
                >
                  Works here now
                </Checkbox>
                <TextArea
                  label="Description"
                  className="sm:col-span-2"
                  rows={3}
                  value={job.description ?? ""}
                  onChange={(event) => change({ description: event.target.value })}
                />
              </>
            )}
          </Rows>

          <Rows
            title="Education"
            noun="education"
            rows={studies}
            blank={newStudy}
            onChange={setStudies}
          >
            {(study, change) => (
              <>
                <Input
                  label="Degree"
                  required
                  value={study.degree}
                  onChange={(event) => change({ degree: event.target.value })}
                />
                <Input
                  label="Institution"
                  value={study.institution ?? ""}
                  onChange={(event) => change({ institution: event.target.value })}
                />
                <YearInput
                  label="Start year"
                  value={study.start_year}
                  onChange={(start_year) => change({ start_year })}
                />
                <YearInput
                  label="End year"
                  value={study.end_year}
                  onChange={(end_year) => change({ end_year })}
                />
                <Input
                  label="Grade"
                  value={study.grade ?? ""}
                  onChange={(event) => change({ grade: event.target.value })}
                />
              </>
            )}
          </Rows>
        </div>
        <div className="gutter space-y-8 border-line py-6 max-lg:border-t lg:border-l">
          <TextArea
            label="Technical skills"
            hint="One on each line"
            rows={6}
            value={skills}
            onChange={(event) => setSkills(event.target.value)}
          />

          <Rows
            title="Certificates"
            noun="certificate"
            rows={certificates}
            blank={newCertificate}
            onChange={setCertificates}
          >
            {(certificate, change) => (
              <>
                <Input
                  label="Certificate"
                  required
                  value={certificate.name}
                  onChange={(event) => change({ name: event.target.value })}
                />
                <Input
                  label="Issued by"
                  value={certificate.issuer ?? ""}
                  onChange={(event) => change({ issuer: event.target.value })}
                />
                <YearInput
                  label="Year"
                  value={certificate.year}
                  onChange={(year) => change({ year })}
                />
              </>
            )}
          </Rows>

          <TextArea
            label="Achievements and awards"
            hint="One on each line"
            rows={4}
            value={achievements}
            onChange={(event) => setAchievements(event.target.value)}
          />
        </div>
      </div>
      {correctResume.error && (
        <div className="gutter pb-4">
          <Message kind="error">{correctResume.error.message}</Message>
        </div>
      )}
      <FormBar>
        <ButtonLink to={cancelTo} variant="secondary">
          Cancel
        </ButtonLink>
        <Button type="submit" disabled={correctResume.isPending}>
          Save changes
        </Button>
      </FormBar>
    </form>
  );
}

interface YearInputProps {
  label: string;
  value: number | null;
  onChange: (value: number | null) => void;
}

function YearInput({ label, value, onChange }: YearInputProps) {
  return (
    <Input
      label={label}
      type="number"
      min={1900}
      max={2100}
      value={value ?? ""}
      onChange={(event) => onChange(toYear(event.target.value))}
    />
  );
}

interface RowsProps<T> {
  title: string;
  noun: string;
  rows: T[];
  blank: T;
  onChange: (rows: T[]) => void;
  children: (row: T, change: (values: Partial<T>) => void) => ReactNode;
}

/** A list whose rows can be added, changed and removed. */
function Rows<T>({ title, noun, rows, blank, onChange, children }: RowsProps<T>) {
  return (
    <section className="space-y-3">
      <h2 className="section-title">{title}</h2>
      {rows.map((row, index) => (
        <fieldset
          key={index}
          className="min-w-0 rounded-lg border border-line bg-sunken px-4 pt-1.5 pb-4"
        >
          <legend className="px-1 text-sm text-muted">
            {title} {index + 1}
          </legend>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {children(row, (values) =>
              onChange(rows.map((other) => (other === row ? { ...row, ...values } : other))),
            )}
          </div>
          <div className="mt-4 flex justify-end">
            <Button
              variant="secondary"
              aria-label={`Remove ${noun} ${index + 1}`}
              onClick={() => onChange(rows.filter((other) => other !== row))}
            >
              <X aria-hidden="true" />
              Remove
            </Button>
          </div>
        </fieldset>
      ))}
      <Button variant="secondary" onClick={() => onChange([...rows, { ...blank }])}>
        <Plus aria-hidden="true" />
        Add {noun}
      </Button>
    </section>
  );
}

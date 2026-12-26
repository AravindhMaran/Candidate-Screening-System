import { fireEvent, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { fakeApi } from "../../tests/api";
import { open } from "../../tests/open";

const opening = { id: 7, title: "React Developer", description: "Build pages.", skills: [] };
const application = {
  id: 3,
  opening_id: 7,
  opening_title: "React Developer",
  resume_id: 5,
  applied_at: "2026-12-23T10:00:00Z",
  next: "received",
};
const replies = {
  "GET /auth/me": { data: { id: 2, email: "u@example.com", full_name: "A User", role: "user" } },
  "GET /openings/7": { data: opening },
  "GET /applications": { data: [] as unknown[] },
  "GET /applications/3": { data: application },
};

async function chooseResume() {
  const file = new File(["%PDF"], "asha.pdf", { type: "application/pdf" });
  fireEvent.change(await screen.findByLabelText("Resume"), { target: { files: [file] } });
  await screen.findByText("asha.pdf");
}

describe("applying", () => {
  it("uploads the resume and shows that it was received", async () => {
    const fetchMock = fakeApi({
      ...replies,
      "POST /openings/7/applications": { status: 201, data: application },
    });
    const router = open("/openings/7");
    const submit = await screen.findByRole<HTMLButtonElement>("button", {
      name: "Submit application",
    });
    expect(submit.disabled).toBe(true);
    const template = screen.getByRole("link", { name: "our Word template" });
    expect(template.getAttribute("href")).toBe("/resume_template.docx");

    await chooseResume();
    fireEvent.click(submit);
    await screen.findByRole("heading", { name: "Your response has been received" });
    expect(router.state.location.pathname).toBe("/applications/3");
    const [, request] = fetchMock.mock.calls.find(([, options]) => options?.method === "POST")!;
    const sent = (request?.body as unknown as FormData).get("file") as File;
    expect([sent.name, await sent.text()]).toEqual(["asha.pdf", "%PDF"]);
  });

  it("explains a wrong format and allows another try", async () => {
    const message = "Please use the sample format. Missing: Education heading.";
    fakeApi({
      ...replies,
      "POST /openings/7/applications": { status: 422, error_code: "RESUME_WRONG_FORMAT", message },
    });
    open("/openings/7");
    await chooseResume();
    fireEvent.click(screen.getByRole("button", { name: "Submit application" }));
    expect((await screen.findByRole("alert")).textContent).toBe(message);
    await chooseResume();
    await waitFor(() => expect(screen.queryByRole("alert")).toBeNull());
  });

  it("does not offer to apply twice", async () => {
    fakeApi({ ...replies, "GET /applications": { data: [application] } });
    open("/openings/7");
    const link = await screen.findByRole("link", { name: "View application" });
    expect(link.getAttribute("href")).toBe("/applications/3");
    expect(screen.queryByLabelText("Resume")).toBeNull();
  });
});

describe("my applications", () => {
  it("shows what comes next, and nothing about the match", async () => {
    const other = { ...application, id: 4, opening_title: "Python Developer", next: "quiz" };
    fakeApi({ ...replies, "GET /applications": { data: [other, application] } });
    open("/applications");
    await screen.findByText("Quiz available");
    screen.getByText("Received");
    expect(document.body.textContent).not.toMatch(/match|score/i);
  });

  it("tells a matched candidate about the quiz", async () => {
    fakeApi({ ...replies, "GET /applications/3": { data: { ...application, next: "quiz" } } });
    open("/applications/3");
    await screen.findByRole("heading", { name: "Your quiz is available" });
  });

  it("shows what was read from the resume", async () => {
    fakeApi({
      ...replies,
      "GET /resumes/5": {
        data: {
          id: 5,
          original_filename: "asha.pdf",
          created_at: "2026-12-23T10:00:00Z",
          personal_info: {
            full_name: "Asha Verma",
            email: "asha@example.com",
            phone: "9840012345",
            linkedin_url: null,
          },
          work_experiences: [
            {
              job_title: "Developer",
              company: "Acme",
              start_date: "2023-01-01",
              end_date: null,
              is_current: true,
              description: "Built pages\nFixed bugs",
            },
          ],
          educations: [
            {
              degree: "B.Tech",
              institution: "Anna University",
              start_year: 2017,
              end_year: 2021,
              grade: "8.2 CGPA",
            },
          ],
          skills: ["React"],
          certificates: [],
          achievements: [],
        },
      },
    });
    open("/resumes/5");
    await screen.findByRole("heading", { name: "Asha Verma" });
    screen.getByText("Acme · Jan 2023 – Present");
    screen.getByText("Anna University · 2017 – 2021 · 8.2 CGPA");
    screen.getByText("Fixed bugs");
    expect(screen.getAllByText("Nothing listed.")).toHaveLength(2);
    const file = screen.getByRole("link", { name: "asha.pdf" });
    expect(file.getAttribute("href")).toBe("/api/v1/resumes/5/file");
  });
});

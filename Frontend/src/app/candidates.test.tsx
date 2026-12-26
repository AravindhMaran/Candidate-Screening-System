import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { fakeApi } from "../../tests/api";
import { chooseInMenu } from "../../tests/menu";
import { open } from "../../tests/open";

const summary = {
  id: 3,
  full_name: "Asha Verma",
  email: "asha@example.com",
  applied_at: "2026-12-23T10:00:00Z",
  match_percent: 66,
  is_matched: true,
  can_take_quiz: true,
  quiz_status: "blocked",
  score: 7,
  total_questions: 12,
  has_passed: false,
  is_active: true,
};
const unmatched = {
  ...summary,
  id: 4,
  full_name: "Ravi Kumar",
  is_matched: false,
  can_take_quiz: false,
  quiz_status: null,
  score: null,
  total_questions: null,
  has_passed: null,
};
const deleted = { ...summary, id: 5, full_name: "Old Person", is_active: false };
const resume = {
  id: 9,
  original_filename: "asha.pdf",
  created_at: "2026-12-23T10:00:00Z",
  personal_info: { full_name: "Asha Verma", email: "a@b.com", phone: "98400", linkedin_url: null },
  work_experiences: [
    {
      job_title: "Developer",
      company: "Bluepeak",
      start_date: "2023-01-01",
      end_date: "2024-02-01",
      is_current: false,
      description: null,
    },
  ],
  educations: [],
  skills: ["React", "SQL"],
  certificates: [],
  achievements: ["Won a prize"],
};
const details = {
  ...summary,
  opening_id: 7,
  opening_title: "React Developer",
  min_match_percent: 60,
  pass_percent: 50,
  skills: [
    { skill_name: "React", is_required: true, is_found: true },
    { skill_name: "Figma", is_required: false, is_found: false },
  ],
  allowed_by: null,
  allowed_at: null,
  quiz: {
    started_at: "2026-12-23T10:00:00Z",
    ended_at: "2026-12-23T10:10:00Z",
    answers: [
      {
        question_text: "What is JSX?",
        options: [
          { option_text: "A syntax", is_correct: true, is_selected: false },
          { option_text: "A database", is_correct: false, is_selected: true },
        ],
      },
    ],
    rule_breaks: [
      { event_type: "left_page", created_at: "2026-12-23T10:05:00Z" },
      { event_type: "copy_paste", created_at: "2026-12-23T10:10:00Z" },
    ],
  },
  resume,
};
const unmatchedDetails = { ...details, ...unmatched, quiz: null };
const LIST = "/admin/openings/7/applications";
const replies: Parameters<typeof fakeApi>[0] = {
  "GET /auth/me": { data: { id: 1, email: "x@example.com", full_name: "Admin", role: "admin" } },
  "GET /admin/openings/7": { data: { id: 7, title: "React Developer" } },
  [`GET ${LIST}`]: { data: [summary, unmatched, deleted] },
  [`GET ${LIST}?matched=false`]: { data: [unmatched] },
  "GET /admin/applications/3": { data: details },
  "GET /admin/applications/4": { data: unmatchedDetails },
};

function click(name: string, within_ = screen as Pick<typeof screen, "getByRole">) {
  fireEvent.click(within_.getByRole("button", { name }));
}

function calls(fetchMock: ReturnType<typeof fakeApi>, method: string) {
  return fetchMock.mock.calls.filter(([, options]) => options?.method === method);
}

describe("dashboard", () => {
  it("shows the totals and links to the candidates", async () => {
    const totals = { applications: 41, matched: 32, finished: 23, passed: 14, blocked: 5 };
    const opening = { ...totals, id: 7, title: "React Developer", status: "open" };
    fakeApi({
      ...replies,
      "GET /admin/stats": { data: { ...totals, open_openings: 6, openings: [opening] } },
    });
    open("/admin");
    expect((await screen.findByText("Open openings")).parentElement?.textContent).toContain("6");
    expect(screen.getAllByText("41")).toHaveLength(2);
    const link = screen.getByRole("link", { name: "Candidates for React Developer" });
    expect(link.getAttribute("href")).toBe("/admin/openings/7/candidates");
  });
});

describe("candidate list", () => {
  it("shows results and filters", async () => {
    fakeApi(replies);
    open("/admin/openings/7/candidates");
    const row = within((await screen.findByText("Asha Verma")).closest("tr")!);
    row.getByText("Blocked");
    row.getByText("Not passed");
    expect(row.getByText(/7 of 12/).textContent).toContain("(58%)");
    within(screen.getByText("Ravi Kumar").closest("tr")!).getByText("Not offered");
    expect(screen.queryByText("Old Person")).toBeNull();
    fireEvent.click(screen.getByLabelText("Show deleted"));
    screen.getByText("Old Person");

    fireEvent.click(screen.getByRole("radio", { name: "Not matched" }));
    await waitFor(() => expect(screen.queryByText("Asha Verma")).toBeNull());
    screen.getByText("Ravi Kumar");
  });
});

describe("candidate page", () => {
  it("shows skills, answers, rule breaks and the PDF", async () => {
    fakeApi(replies);
    open("/admin/applications/3");
    await screen.findByText("Found");
    screen.getByText("Missing");
    screen.getByText(/Left the page/);
    screen.getByText(/Copied or pasted/);
    within(screen.getByText("A database").closest("li")!).getByText("Their answer");
    within(screen.getByText("A syntax").closest("li")!).getByText("Correct answer");
    const file = screen.getByRole("link", { name: "asha.pdf" });
    expect(file.getAttribute("href")).toBe("/api/v1/admin/resumes/9/file");
    expect(screen.queryByRole("button", { name: "Allow the quiz" })).toBeNull();
  });

  it("allows the quiz for an unmatched candidate", async () => {
    const live: typeof replies = { ...replies, "POST /admin/applications/4/allow-quiz": {} };
    const fetchMock = fakeApi(live);
    open("/admin/applications/4");
    await screen.findByRole("button", { name: "Allow the quiz" });
    live["GET /admin/applications/4"] = {
      data: {
        ...unmatchedDetails,
        can_take_quiz: true,
        allowed_by: "The Admin",
        allowed_at: "2026-12-23T11:00:00Z",
      },
    };
    click("Allow the quiz");
    await screen.findByText(/The Admin allowed the quiz/);
    expect(screen.queryByRole("button", { name: "Allow the quiz" })).toBeNull();
    expect(calls(fetchMock, "POST")).toHaveLength(1);
  });

  it.each([
    ["Delete", ""],
    ["Delete permanently", "?permanent=true"],
  ])("asks first, then: %s", async (button, query) => {
    const fetchMock = fakeApi({ ...replies, [`DELETE /admin/applications/3${query}`]: {} });
    const router = open("/admin/applications/3");
    await screen.findByText("Found");
    chooseInMenu("Asha Verma", "Delete application");
    expect(calls(fetchMock, "DELETE")).toHaveLength(0);
    click(button, within(screen.getByRole("dialog")));
    await waitFor(() =>
      expect(router.state.location.pathname).toBe("/admin/openings/7/candidates"),
    );
    expect(calls(fetchMock, "DELETE")).toHaveLength(1);
  });

  it("only offers a permanent delete once deleted", async () => {
    fakeApi({
      ...replies,
      "GET /admin/applications/3": { data: { ...details, is_active: false } },
    });
    open("/admin/applications/3");
    await screen.findByText("This application has been deleted.");
    chooseInMenu("Asha Verma", "Delete application");
    const dialog = within(screen.getByRole("dialog"));
    expect(dialog.queryByRole("button", { name: "Delete" })).toBeNull();
    dialog.getByRole("button", { name: "Delete permanently" });
  });
});

describe("correcting details", () => {
  it("sends every section and goes back", async () => {
    const fetchMock = fakeApi({ ...replies, "PATCH /admin/resumes/9": { data: resume } });
    const router = open("/admin/applications/3/edit");
    const change = (label: string, value: string) =>
      fireEvent.change(screen.getByLabelText(label), { target: { value } });
    await screen.findByLabelText("Full name");
    change("Full name", "Asha V");
    expect(screen.getByLabelText<HTMLInputElement>("Start month").value).toBe("2023-01");
    change("Start month", "2022-06");
    fireEvent.click(screen.getByLabelText("Works here now"));
    change("Technical skills", "React\n\nPython\n");
    click("Add certificate");
    change("Certificate", "AWS");
    change("Year", "2023");
    click("Add education");
    click("Remove education 1");
    click("Save changes");
    await waitFor(() => expect(router.state.location.pathname).toBe("/admin/applications/3"));

    expect(JSON.parse(String(calls(fetchMock, "PATCH")[0]?.[1]?.body))).toEqual({
      personal_info: { ...resume.personal_info, full_name: "Asha V" },
      work_experiences: [
        {
          ...resume.work_experiences[0],
          start_date: "2022-06-01",
          end_date: null,
          is_current: true,
        },
      ],
      educations: [],
      skills: ["React", "Python"],
      certificates: [{ name: "AWS", issuer: null, year: 2023 }],
      achievements: ["Won a prize"],
    });
  });

  it("keeps the form when saving is refused", async () => {
    const refused = { status: 422, error_code: "VALIDATION_ERROR", message: "Check the dates." };
    fakeApi({ ...replies, "PATCH /admin/resumes/9": refused });
    open("/admin/applications/3/edit");
    fireEvent.change(await screen.findByLabelText("Full name"), { target: { value: "New name" } });
    click("Save changes");
    await screen.findByText("Check the dates.");
    expect(screen.getByLabelText<HTMLInputElement>("Full name").value).toBe("New name");
  });
});

import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { fakeApi } from "../../tests/api";
import { chooseInMenu } from "../../tests/menu";
import { open } from "../../tests/open";

const admin = { id: 1, email: "admin@example.com", full_name: "The Admin", role: "admin" };
const user = { id: 2, email: "user@example.com", full_name: "A User", role: "user" };
const skills = [
  { id: 1, name: "Python", aliases: ["Python3"], is_active: true },
  { id: 2, name: "React", aliases: ["ReactJS"], is_active: true },
  { id: 3, name: "COBOL", aliases: [], is_active: false },
];
const opening = {
  id: 7,
  title: "Python Developer",
  description: "Build APIs.",
  skills: [{ skill_id: 1, name: "Python", is_required: true }],
};
const adminOpening = {
  ...opening,
  status: "draft",
  min_match_percent: 55,
  pass_percent: 65,
  time_limit_minutes: 20,
  question_count: 0,
  questions_locked: false,
  is_active: true,
  created_at: "2026-12-23T10:00:00Z",
};
const totals = { applications: 8, matched: 6, finished: 4, passed: 3, blocked: 0 };
const stats = {
  ...totals,
  open_openings: 1,
  openings: [{ ...totals, id: 8, title: "", status: "open" }],
};
const replies = {
  "GET /auth/me": { data: admin },
  "GET /admin/skills": { data: skills },
  "GET /admin/openings": { data: [adminOpening] },
  "GET /admin/openings/7": { data: adminOpening },
  "GET /admin/stats": { data: stats },
};

/** The body of the only request sent with this method. */
async function sent(fetchMock: ReturnType<typeof fakeApi>, method: string) {
  const calls = () => fetchMock.mock.calls.filter(([, options]) => options?.method === method);
  await waitFor(() => expect(calls()).toHaveLength(1));
  return JSON.parse(String(calls()[0]?.[1]?.body));
}

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function click(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}

describe("skills page", () => {
  it("adds a skill with other names", async () => {
    const fetchMock = fakeApi({ ...replies, "POST /admin/skills": { status: 201 } });
    open("/admin/skills");
    await screen.findByText("Python");
    click("Add skill");
    type("Name", "Go");
    type("Other names (optional)", " Golang, , Go lang ");
    click("Save");
    expect(await sent(fetchMock, "POST")).toEqual({ name: "Go", aliases: ["Golang", "Go lang"] });
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });

  it("keeps the window open when a name is taken", async () => {
    const taken = { status: 409, error_code: "SKILL_NAME_TAKEN", message: "Already used." };
    fakeApi({ ...replies, "PATCH /admin/skills/1": taken });
    open("/admin/skills");
    const row = within((await screen.findByText("Python")).closest("tr")!);
    fireEvent.click(row.getByRole("button", { name: "Edit" }));
    const aliases = screen.getByLabelText<HTMLInputElement>("Other names (optional)");
    expect(aliases.value).toBe("Python3");
    click("Save");
    expect((await screen.findByRole("alert")).textContent).toBe("Already used.");
    screen.getByRole("dialog");
  });

  it("searches other names and hides deleted skills", async () => {
    fakeApi(replies);
    open("/admin/skills");
    await screen.findByText("Python");
    expect(screen.queryByText("COBOL")).toBeNull();
    fireEvent.click(screen.getByLabelText("Show deleted"));
    screen.getByText("COBOL");
    type("Search by any name", "reactjs");
    screen.getByText("React");
    expect(screen.queryByText("Python")).toBeNull();
  });
});

describe("admin openings", () => {
  it("creates a draft", async () => {
    const fetchMock = fakeApi({ ...replies, "POST /admin/openings": { status: 201 } });
    const router = open("/admin/openings/new");
    await screen.findByLabelText("Job title");
    expect(screen.queryByRole("option", { name: "COBOL" })).toBeNull();
    type("Job title", "Web Developer");
    type("Description", "Build pages.");
    for (const id of ["1", "2"]) {
      type("Choose a skill", id);
      click("Add skill");
    }
    expect(screen.queryByRole("option", { name: "React" })).toBeNull();
    fireEvent.click(screen.getByLabelText("React is required"));
    type("Quiz pass mark (%)", "75");
    click("Create draft");
    expect(await sent(fetchMock, "POST")).toEqual({
      title: "Web Developer",
      description: "Build pages.",
      min_match_percent: 60,
      pass_percent: 75,
      time_limit_minutes: 30,
      skills: [
        { skill_id: 1, is_required: true },
        { skill_id: 2, is_required: false },
      ],
    });
    await waitFor(() => expect(router.state.location.pathname).toBe("/admin/openings"));
  });

  it("does not send a percentage over 100", async () => {
    const fetchMock = fakeApi(replies);
    open("/admin/openings/7");
    await screen.findByLabelText("Job title");
    type("Minimum match (%)", "101");
    click("Save changes");
    expect(fetchMock.mock.calls.some(([, options]) => options?.method === "PATCH")).toBe(false);
  });

  it("starts editing from the saved details", async () => {
    const fetchMock = fakeApi({ ...replies, "PATCH /admin/openings/7": { data: adminOpening } });
    open("/admin/openings/7");
    await screen.findByLabelText("Job title");
    click("Remove Python");
    click("Save changes");
    expect(await sent(fetchMock, "PATCH")).toEqual({
      title: "Python Developer",
      description: "Build APIs.",
      min_match_percent: 55,
      pass_percent: 65,
      time_limit_minutes: 20,
      skills: [],
    });
  });

  it("shows why an opening cannot be published", async () => {
    const refused = { status: 409, error_code: "OPENING_NOT_READY", message: "Needs a question." };
    const fetchMock = fakeApi({ ...replies, "PATCH /admin/openings/7": refused });
    open("/admin/openings");
    await screen.findByRole("heading", { name: "Python Developer" });
    chooseInMenu("Python Developer", "Publish");
    expect((await screen.findByRole("alert")).textContent).toBe("Needs a question.");
    expect(await sent(fetchMock, "PATCH")).toEqual({ status: "open" });
  });

  it("shows the opening chosen in the list", async () => {
    const other = { ...adminOpening, id: 8, title: "Data Analyst", status: "open" };
    fakeApi({ ...replies, "GET /admin/openings": { data: [adminOpening, other] } });
    const router = open("/admin/openings");
    await screen.findByRole("heading", { name: "Python Developer" });
    fireEvent.click(await screen.findByRole("button", { name: /Data Analyst.*8 applied/ }));
    await screen.findByRole("heading", { name: "Data Analyst" });
    expect(screen.queryByRole("heading", { name: "Python Developer" })).toBeNull();
    const link = screen.getByRole("link", { name: "View candidates" });
    expect(link.getAttribute("href")).toBe("/admin/openings/8/candidates");
    expect(router.state.location.pathname).toBe("/admin/openings");
  });

  it("still shows the openings when the numbers cannot be loaded", async () => {
    const failed = { status: 500, error_code: "INTERNAL_ERROR", message: "Failed." };
    const open_ = { ...adminOpening, status: "open" };
    fakeApi({
      ...replies,
      "GET /admin/openings": { data: [open_] },
      "GET /admin/stats": failed,
    });
    open("/admin/openings");
    await screen.findByRole("heading", { name: "Python Developer" });
    await screen.findByText(/The numbers could not be loaded/, undefined, { timeout: 4000 });
  });

  it("shows an error for an opening that does not exist", async () => {
    const missing = { status: 404, error_code: "OPENING_NOT_FOUND", message: "Not found." };
    fakeApi({ ...replies, "GET /admin/openings/7": missing });
    open("/admin/openings/7");
    expect((await screen.findByRole("alert")).textContent).toBe("Not found.");
    expect(screen.queryByLabelText("Job title")).toBeNull();
  });
});

describe("candidate openings", () => {
  it("goes from the list to one opening", async () => {
    fakeApi({
      "GET /auth/me": { data: user },
      "GET /openings": { data: [opening] },
      "GET /openings/7": { data: opening },
      "GET /applications": { data: [] },
    });
    open("/openings");
    fireEvent.click(await screen.findByRole("link", { name: "Python Developer" }));
    await screen.findByRole("heading", { name: "Required skills" });
    expect(screen.queryByRole("heading", { name: "Good to have" })).toBeNull();
  });
});

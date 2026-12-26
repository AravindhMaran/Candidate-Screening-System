import { act, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { fakeApi } from "../../tests/api";
import { open } from "../../tests/open";

const PAGE = "/applications/3/quiz";
const question = (id: number, selected: number | null = null) => ({
  id,
  question_text: `Question text ${id}`,
  options: [1, 2, 3, 4].map((n) => ({ id: id * 10 + n, option_text: `Option ${id}-${n}` })),
  selected_option_id: selected,
});
const base = {
  opening_title: "React Developer",
  question_count: 2,
  time_limit_minutes: null,
  seconds_left: null,
  warning_used: false,
  questions: [] as unknown[],
};
const notStarted = { ...base, status: "not_started", time_limit_minutes: 30 };
const running = {
  ...base,
  status: "in_progress",
  seconds_left: 1800,
  questions: [question(1), question(2, 23)],
};
const ended = (status: string) => ({ ...base, status });
const replies: Parameters<typeof fakeApi>[0] = {
  "GET /auth/me": { data: { id: 2, email: "u@example.com", full_name: "A User", role: "user" } },
  "GET /applications/3/quiz": { data: running },
  "PUT /applications/3/quiz/answers/1": {},
};

function bodies(fetchMock: ReturnType<typeof fakeApi>, path: string) {
  return fetchMock.mock.calls
    .filter(([url]) => String(url).endsWith(path))
    .map(([, options]) => JSON.parse(String(options?.body)));
}

describe("taking the quiz", () => {
  it("shows the rules, then starts", async () => {
    fakeApi({
      ...replies,
      "GET /applications/3/quiz": { data: notStarted },
      "POST /applications/3/quiz/start": { data: running },
    });
    open(PAGE);
    await screen.findByText("30 minutes");
    screen.getByText("one warning");
    fireEvent.click(screen.getByRole("button", { name: "Start quiz" }));
    await screen.findByText("Question text 1");
    expect(screen.getByRole("timer").textContent).toMatch(/30:00|29:5\d/);
  });

  it("saves answers, moves between questions and submits", async () => {
    const fetchMock = fakeApi({
      ...replies,
      "POST /applications/3/quiz/submit": { data: ended("submitted") },
    });
    open(PAGE);
    fireEvent.click(await screen.findByLabelText("Option 1-2"));
    await screen.findByRole("button", { name: "Question 1, answered" });
    fireEvent.click(screen.getByLabelText("Option 1-4"));
    await waitFor(() =>
      expect(bodies(fetchMock, "/answers/1")).toEqual([{ option_id: 12 }, { option_id: 14 }]),
    );

    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(screen.getByLabelText<HTMLInputElement>("Option 2-3").checked).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Previous" }));
    expect(screen.getByLabelText<HTMLInputElement>("Option 1-4").checked).toBe(true);

    fireEvent.click(screen.getByRole("button", { name: "Question 2, answered" }));
    fireEvent.click(screen.getByRole("button", { name: "Submit quiz" }));
    screen.getByText(/answered every question/);
    fireEvent.click(screen.getByRole("button", { name: "Submit" }));
    await screen.findByText("Your response has been received");
  });

  it("says how many questions are not answered", async () => {
    fakeApi(replies);
    open(PAGE);
    fireEvent.click(await screen.findByRole("button", { name: "Next" }));
    fireEvent.click(screen.getByRole("button", { name: "Submit quiz" }));
    screen.getByText(/have not answered 1 question\./);
    fireEvent.click(screen.getByRole("button", { name: "Go back" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("goes back to the saved answer if saving fails", async () => {
    fakeApi({
      ...replies,
      "PUT /applications/3/quiz/answers/1": {
        status: 500,
        error_code: "INTERNAL_ERROR",
        message: "Something went wrong.",
      },
    });
    open(PAGE);
    fireEvent.click(await screen.findByLabelText("Option 1-2"));
    await screen.findByText(/was not saved/);
    await waitFor(() =>
      expect(screen.getByLabelText<HTMLInputElement>("Option 1-2").checked).toBe(false),
    );
  });

  it.each([
    ["submitted", /Thank you/],
    ["expired", /time ran out/],
    ["blocked", /broken twice/],
  ])("explains a quiz that was %s", async (status, message) => {
    fakeApi({ ...replies, "GET /applications/3/quiz": { data: ended(status) } });
    open(PAGE);
    await screen.findByText(message);
    expect(screen.queryByRole("timer")).toBeNull();
  });

  it("asks the backend when the time runs out", async () => {
    const live = {
      ...replies,
      "GET /applications/3/quiz": { data: { ...running, seconds_left: 1 } },
    };
    fakeApi(live);
    open(PAGE);
    await screen.findByText("Question text 1");
    live["GET /applications/3/quiz"] = { data: ended("expired") } as never;
    await screen.findByText(/time ran out/, {}, { timeout: 3000 });
  });
});

describe("test rules", () => {
  const EVENTS = "/quiz/events";
  const withResult = (result: string): typeof replies => ({
    ...replies,
    "POST /applications/3/quiz/events": { data: { result } },
  });

  beforeEach(() => {
    vi.spyOn(document, "hasFocus").mockReturnValue(true);
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  async function leaveFor(milliseconds: number) {
    const start = Date.now();
    const time = vi.spyOn(Date, "now");
    time.mockReturnValue(start);
    fireEvent.blur(window);
    time.mockReturnValue(start + milliseconds);
    await act(async () => void fireEvent.focus(window));
    time.mockRestore();
  }

  it("prevents a right-click and shows the only warning", async () => {
    const fetchMock = fakeApi(withResult("warning"));
    open(PAGE);
    // fireEvent returns false when the browser's own menu was prevented.
    expect(fireEvent.contextMenu(await screen.findByText("Question text 1"))).toBe(false);
    await screen.findByRole("heading", { name: "This is your only warning" });
    fireEvent.click(screen.getByRole("button", { name: "Continue the quiz" }));
    screen.getByText(/used your only warning/);
    expect(bodies(fetchMock, EVENTS)).toEqual([{ event_type: "right_click" }]);
  });

  it.each(["copy", "cut", "paste"] as const)("prevents %s and reports it", async (type) => {
    const fetchMock = fakeApi(withResult("warning"));
    open(PAGE);
    expect(fireEvent[type](await screen.findByText("Question text 1"))).toBe(false);
    await screen.findByRole("heading", { name: "This is your only warning" });
    expect(bodies(fetchMock, EVENTS)).toEqual([{ event_type: "copy_paste" }]);
  });

  it("reports an absence of more than two seconds, on coming back", async () => {
    const fetchMock = fakeApi(withResult("warning"));
    open(PAGE);
    await screen.findByText("Question text 1");
    await leaveFor(2000);
    expect(bodies(fetchMock, EVENTS)).toEqual([]);
    await leaveFor(2001);
    await waitFor(() => expect(bodies(fetchMock, EVENTS)).toEqual([{ event_type: "left_page" }]));
  });

  it("shows that the quiz ended when the backend blocks it", async () => {
    const live = withResult("blocked");
    fakeApi(live);
    open(PAGE);
    const text = await screen.findByText("Question text 1");
    live["GET /applications/3/quiz"] = { data: ended("blocked") };
    fireEvent.contextMenu(text);
    await screen.findByText(/broken twice/);
  });

  it("still shows the warning after a refresh", async () => {
    fakeApi({
      ...replies,
      "GET /applications/3/quiz": { data: { ...running, warning_used: true } },
    });
    open(PAGE);
    await screen.findByText(/used your only warning/);
  });

  it("does not watch before the quiz starts or after it ends", async () => {
    for (const status of ["not_started", "submitted"]) {
      const quiz = status === "submitted" ? ended(status) : notStarted;
      const fetchMock = fakeApi({ ...replies, "GET /applications/3/quiz": { data: quiz } });
      open(PAGE);
      const text = await screen.findByText(status === "submitted" ? /Thank you/ : "30 minutes");
      expect(fireEvent.contextMenu(text)).toBe(true);
      expect(bodies(fetchMock, EVENTS)).toEqual([]);
    }
  });
});

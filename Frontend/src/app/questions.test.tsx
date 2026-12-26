import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { fakeApi } from "../../tests/api";
import { open } from "../../tests/open";

const PAGE = "/admin/openings/7/questions";
const options = ["10", "8", "7", "12"].map((option_text, index) => ({
  label: "ABCD"[index],
  option_text,
  is_correct: index === 2,
}));
const questions = [
  { id: 1, question_text: "What is 3 + 2 * 2?", options, is_active: true },
  { id: 2, question_text: "An old question", options, is_active: false },
];
const opening = {
  id: 7,
  title: "Python Developer",
  description: "Build APIs.",
  skills: [],
  status: "draft",
  min_match_percent: 60,
  pass_percent: 60,
  time_limit_minutes: 30,
  question_count: 1,
  questions_locked: false,
  is_active: true,
  created_at: "2026-12-23T10:00:00Z",
};
const replies = {
  "GET /auth/me": { data: { id: 1, email: "a@example.com", full_name: "Admin", role: "admin" } },
  "GET /admin/openings/7": { data: opening },
  "GET /admin/openings/7/questions": { data: questions },
};
const preview = {
  questions: [{ row: 2, question_text: "A new question", options }],
  errors: [],
  warnings: [{ row: 2, message: "Check option D." }],
};

function chooseFile() {
  const file = new File(["excel"], "quiz.xlsx");
  fireEvent.change(screen.getByLabelText("Excel file"), { target: { files: [file] } });
}

function requests(fetchMock: ReturnType<typeof fakeApi>, method: string) {
  return fetchMock.mock.calls.filter(([, request]) => request?.method === method);
}

describe("importing questions", () => {
  it("shows a preview, then imports the same file", async () => {
    const fetchMock = fakeApi({
      ...replies,
      "POST /admin/openings/7/questions/preview": { data: preview },
      "POST /admin/openings/7/questions/import": { data: [questions[0]] },
    });
    open(PAGE);
    await screen.findByText("What is 3 + 2 * 2?");
    chooseFile();
    await screen.findByText("A new question");
    screen.getByText("Row 2: Check option D.");
    screen.getByText(/replaces the 1 question/);
    expect(requests(fetchMock, "POST")).toHaveLength(1);

    fireEvent.click(screen.getByRole("button", { name: "Import 1 question" }));
    await screen.findByText("1 question imported.");
    expect(screen.queryByText("A new question")).toBeNull();
    const [, request] = requests(fetchMock, "POST")[1]!;
    const sent = (request?.body as unknown as FormData).get("file") as File;
    expect([sent.name, await sent.text()]).toEqual(["quiz.xlsx", "excel"]);
    expect(request?.headers).toBeUndefined();
  });

  it("does not offer to import a file with errors", async () => {
    const errors = [{ row: 2, message: "Option B is empty." }];
    fakeApi({
      ...replies,
      "POST /admin/openings/7/questions/preview": { data: { ...preview, errors } },
    });
    open(PAGE);
    await screen.findByText("What is 3 + 2 * 2?");
    chooseFile();
    await screen.findByText("Row 2: Option B is empty.");
    expect(screen.queryByRole("button", { name: /^Import/ })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(screen.queryByText("A new question")).toBeNull();
  });

  it("explains a file that cannot be used", async () => {
    fakeApi({
      ...replies,
      "POST /admin/openings/7/questions/preview": {
        status: 400,
        error_code: "INVALID_EXCEL_FILE",
        message: "Not a real .xlsx file.",
      },
    });
    open(PAGE);
    await screen.findByText("What is 3 + 2 * 2?");
    chooseFile();
    expect((await screen.findByRole("alert")).textContent).toBe("Not a real .xlsx file.");
  });
});

describe("question list", () => {
  it("changes the correct answer", async () => {
    const fetchMock = fakeApi({ ...replies, "PATCH /admin/questions/1": { data: questions[0] } });
    open(PAGE);
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
    const dialog = within(screen.getByRole("dialog"));

    fireEvent.change(dialog.getByLabelText("Option A"), { target: { value: "8 " } });
    dialog.getByText("Two options are the same.");
    fireEvent.change(dialog.getByLabelText("Option A"), { target: { value: "9" } });
    fireEvent.click(dialog.getByLabelText("Option A is correct"));
    fireEvent.click(dialog.getByRole("button", { name: "Save" }));

    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    const body = JSON.parse(String(requests(fetchMock, "PATCH")[0]?.[1]?.body));
    expect(body.question_text).toBe("What is 3 + 2 * 2?");
    expect(body.options.map((o: { is_correct: boolean }) => o.is_correct)).toEqual([
      true,
      false,
      false,
      false,
    ]);
    expect(body.options[0].option_text).toBe("9");
  });

  it("hides deleted questions until asked", async () => {
    fakeApi(replies);
    open(PAGE);
    await screen.findByText("What is 3 + 2 * 2?");
    expect(screen.queryByText("An old question")).toBeNull();
    fireEvent.click(screen.getByLabelText("Show deleted"));
    screen.getByText("An old question");
    screen.getByRole("button", { name: "Restore" });
  });

  it("offers no changes once the quiz has started", async () => {
    fakeApi({
      ...replies,
      "GET /admin/openings/7": { data: { ...opening, questions_locked: true } },
    });
    open(PAGE);
    await screen.findByText(/cannot be changed/);
    screen.getByText("What is 3 + 2 * 2?");
    expect(screen.queryByLabelText("Excel file")).toBeNull();
    expect(screen.queryByRole("button", { name: "Edit" })).toBeNull();
  });
});

import { fireEvent, screen } from "@testing-library/react";
import { afterEach, expect, it } from "vitest";

import { fakeApi } from "../../tests/api";
import { open } from "../../tests/open";

afterEach(() => {
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});

it("switches to dark mode and back, and remembers the choice", async () => {
  fakeApi({ "GET /auth/me": { status: 401, error_code: "NOT_LOGGED_IN" } });
  open("/login");
  fireEvent.click(await screen.findByRole("button", { name: "Dark mode" }));
  expect(document.documentElement.dataset.theme).toBe("dark");
  expect(localStorage.getItem("theme")).toBe("dark");
  fireEvent.click(await screen.findByRole("button", { name: "Light mode" }));
  expect(document.documentElement.dataset.theme).toBe("light");
  expect(localStorage.getItem("theme")).toBe("light");
});

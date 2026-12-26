import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { fakeApi } from "../../tests/api";
import { chooseInMenu } from "../../tests/menu";
import { open } from "../../tests/open";

const admin = { id: 1, email: "admin@example.com", full_name: "The Admin", role: "admin" };
const user = { id: 2, email: "user@example.com", full_name: "A User", role: "user" };
const details = { is_active: true, last_login_at: null, created_at: "2026-12-23T10:00:00Z" };
const users = [
  { ...admin, ...details },
  { ...user, ...details },
];
const signedOut = { status: 401, error_code: "NOT_LOGGED_IN", message: "Please sign in." };

describe("who can see what", () => {
  it.each(["/", "/openings", "/admin/users"])("sends a visitor from %s to login", async (path) => {
    fakeApi({ "GET /auth/me": signedOut });
    const router = open(path);
    const link = await screen.findByRole("link", { name: "Sign in with Google" });
    expect(link.getAttribute("href")).toBe("/api/v1/auth/google/login");
    expect(router.state.location.pathname).toBe("/login");
  });

  it.each(["/", "/login", "/admin/users"])("sends a user from %s to openings", async (path) => {
    const fetchMock = fakeApi({ "GET /auth/me": { data: user }, "GET /openings": { data: [] } });
    const router = open(path);
    await screen.findByRole("heading", { name: "Job openings" });
    expect(router.state.location.pathname).toBe("/openings");
    expect(fetchMock).not.toHaveBeenCalledWith("/api/v1/admin/users", expect.anything());
  });

  it.each(["/", "/login", "/openings"])("sends an admin from %s to the dashboard", async (path) => {
    fakeApi({ "GET /auth/me": { data: admin }, "GET /admin/stats": { data: { openings: [] } } });
    const router = open(path);
    await screen.findByText(/No openings yet/);
    expect(router.state.location.pathname).toBe("/admin/dashboard");
  });

  it("returns to login when the session ends", async () => {
    fakeApi({ "GET /auth/me": { data: admin }, "GET /admin/users": signedOut });
    const router = open("/admin/users");
    await screen.findByText("Welcome!");
    expect(router.state.location.pathname).toBe("/login");
  });
});

describe("login page", () => {
  it.each([
    ["ACCOUNT_DEACTIVATED", /has been deactivated/],
    ["LOGIN_FAILED", /could not sign you in/],
    ["<b>made up</b>", /could not sign you in/],
  ])("explains %s", async (code, message) => {
    fakeApi({ "GET /auth/me": signedOut });
    open(`/login?error=${encodeURIComponent(code)}`);
    expect((await screen.findByRole("alert")).textContent).toMatch(message);
  });

  it("explains when the server cannot be reached", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));
    open("/");
    expect((await screen.findByRole("alert")).textContent).toMatch(/could not reach the server/);
    screen.getByRole("button", { name: "Try again" });
  });

  it("signs out", async () => {
    fakeApi({
      "GET /auth/me": { data: user },
      "GET /openings": { data: [] },
      "POST /auth/logout": {},
    });
    open("/openings");
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
    await screen.findByText("Welcome!");
  });
});

describe("users page", () => {
  const replies = { "GET /auth/me": { data: admin }, "GET /admin/users": { data: users } };

  async function rowOf(email: string) {
    return within((await screen.findByText(email)).closest("tr")!);
  }

  it("offers no actions on your own account", async () => {
    fakeApi(replies);
    open("/admin/users");
    const row = await rowOf("admin@example.com");
    row.getByText("This is you");
    expect(row.queryAllByRole("button")).toHaveLength(0);
  });

  it("deactivates a user", async () => {
    const fetchMock = fakeApi({ ...replies, "PATCH /admin/users/2": { data: users[1] } });
    open("/admin/users");
    fireEvent.click((await rowOf("user@example.com")).getByRole("button", { name: "Deactivate" }));
    await waitFor(() =>
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/v1/admin/users/2",
        expect.objectContaining({ method: "PATCH", body: '{"is_active":false}' }),
      ),
    );
  });

  it("deletes only after confirming", async () => {
    const fetchMock = fakeApi({ ...replies, "DELETE /admin/users/2?permanent=true": {} });
    const deletions = () => fetchMock.mock.calls.filter(([, o]) => o?.method === "DELETE").length;
    open("/admin/users");
    await rowOf("user@example.com");

    chooseInMenu("A User", "Delete permanently");
    fireEvent.click(await screen.findByRole("button", { name: "Cancel" }));
    expect(deletions()).toBe(0);

    chooseInMenu("A User", "Delete permanently");
    fireEvent.click(await screen.findByRole("button", { name: "Delete permanently" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(deletions()).toBe(1);
  });

  it("shows the reason when a change is refused", async () => {
    const refused = { status: 409, error_code: "CANNOT_CHANGE_SELF", message: "Not allowed." };
    fakeApi({ ...replies, "PATCH /admin/users/2": refused });
    open("/admin/users");
    await rowOf("user@example.com");
    chooseInMenu("A User", "Make admin");
    expect((await screen.findByRole("alert")).textContent).toBe("Not allowed.");
  });

  it("filters by name or email", async () => {
    fakeApi(replies);
    open("/admin/users");
    const search = await screen.findByLabelText("Search by name or email");
    fireEvent.change(search, { target: { value: "USER@" } });
    expect(screen.queryByText("admin@example.com")).toBeNull();
    screen.getByText("user@example.com");
  });
});

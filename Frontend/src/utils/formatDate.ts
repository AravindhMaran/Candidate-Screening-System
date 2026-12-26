const formatter = new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeStyle: "short" });
const dateFormatter = new Intl.DateTimeFormat("en-IN", { dateStyle: "medium" });
const monthFormatter = new Intl.DateTimeFormat("en-IN", {
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

/** Show a plain date such as "2023-01-01" as "Jan 2023". */
export function formatMonth(value: string): string {
  return monthFormatter.format(new Date(value));
}

/** Show the day of a UTC time from the backend, in the user's own time zone. */
export function formatDate(value: string): string {
  return dateFormatter.format(new Date(value));
}

/** Show a UTC time from the backend in the user's own time zone. */
export function formatDateTime(value: string): string {
  return formatter.format(new Date(value));
}

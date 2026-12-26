export type Role = "user" | "admin";

export interface CurrentUser {
  id: number;
  email: string;
  full_name: string;
  role: Role;
}

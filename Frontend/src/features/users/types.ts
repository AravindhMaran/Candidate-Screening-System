export interface User {
  id: number;
  email: string;
  full_name: string;
  role: "user" | "admin";
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export type UserChanges = Partial<Pick<User, "role" | "is_active">>;

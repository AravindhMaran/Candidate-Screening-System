import { Ban, CircleCheck, RotateCcw, ShieldCheck, ShieldOff, Trash2, UserX } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";
import { DeleteModal } from "@/components/DeleteModal";
import { Menu } from "@/components/Menu";
import { Message } from "@/components/Message";
import { Cell, Row, RowActions, Table } from "@/components/Table";
import { useDeleteUser, useUpdateUser } from "@/features/users/api/users";
import type { User } from "@/features/users/types";
import { formatDateTime } from "@/utils/formatDate";

interface UsersTableProps {
  users: User[];
  currentUserId: number;
}

export function UsersTable({ users, currentUserId }: UsersTableProps) {
  const [userToDelete, setUserToDelete] = useState<User | null>(null);
  const updateUser = useUpdateUser();
  const deleteUser = useDeleteUser();
  const isSaving = updateUser.isPending || deleteUser.isPending;

  function actions(user: User) {
    const isAdmin = user.role === "admin";
    return (
      <RowActions>
        <Button
          variant="secondary"
          disabled={isSaving}
          onClick={() =>
            updateUser.mutate({ id: user.id, changes: { is_active: !user.is_active } })
          }
        >
          {user.is_active ? <UserX aria-hidden="true" /> : <RotateCcw aria-hidden="true" />}
          {user.is_active ? "Deactivate" : "Reactivate"}
        </Button>
        <Menu
          label={`More actions for ${user.full_name}`}
          disabled={isSaving}
          items={[
            {
              label: isAdmin ? "Remove admin" : "Make admin",
              icon: isAdmin ? ShieldOff : ShieldCheck,
              onSelect: () =>
                updateUser.mutate({ id: user.id, changes: { role: isAdmin ? "user" : "admin" } }),
            },
            {
              label: "Delete permanently",
              icon: Trash2,
              danger: true,
              onSelect: () => {
                deleteUser.reset();
                setUserToDelete(user);
              },
            },
          ]}
        />
      </RowActions>
    );
  }

  return (
    <div className="space-y-4">
      {updateUser.error && <Message kind="error">{updateUser.error.message}</Message>}
      <Table headings={["Name", "Role", "Status", "Last sign-in", "Actions"]}>
        {users.map((user) => (
          <Row key={user.id}>
            <Cell className="md:w-[36%]">
              <p className="font-semibold">{user.full_name}</p>
              <p className="text-sm text-muted">{user.email}</p>
            </Cell>
            <Cell label="Role">{user.role === "admin" ? "Admin" : "User"}</Cell>
            <Cell label="Status">
              <Badge
                color={user.is_active ? "green" : "grey"}
                icon={user.is_active ? CircleCheck : Ban}
              >
                {user.is_active ? "Active" : "Deactivated"}
              </Badge>
            </Cell>
            <Cell label="Last sign-in">
              {user.last_login_at ? formatDateTime(user.last_login_at) : "Never"}
            </Cell>
            <Cell>
              {user.id === currentUserId ? (
                <p className="py-2 text-sm text-muted md:pr-2 md:text-right">This is you</p>
              ) : (
                actions(user)
              )}
            </Cell>
          </Row>
        ))}
      </Table>

      {userToDelete && (
        <DeleteModal
          title="Delete this user permanently?"
          error={deleteUser.error}
          isDeleting={deleteUser.isPending}
          onConfirm={() =>
            deleteUser.mutate(userToDelete.id, { onSuccess: () => setUserToDelete(null) })
          }
          onClose={() => setUserToDelete(null)}
        >
          This removes <strong>{userToDelete.email}</strong> and all their resumes, applications and
          quiz results. It cannot be undone. To only stop them signing in, use Deactivate.
        </DeleteModal>
      )}
    </div>
  );
}

import { useQuery } from "@tanstack/react-query";
import { UserSearch } from "lucide-react";
import { useState } from "react";

import { Empty } from "@/components/Empty";
import { SearchInput } from "@/components/Input";
import { LoadError } from "@/components/LoadError";
import { Loading } from "@/components/Loading";
import { Page, PageBody } from "@/components/Page";
import { currentUserQuery } from "@/features/auth/api/auth";
import { usersQuery } from "@/features/users/api/users";
import { UsersTable } from "@/features/users/components/UsersTable";

export function UsersPage() {
  const { data: currentUser } = useQuery(currentUserQuery);
  const { data: users, isPending, error, refetch } = useQuery(usersQuery);
  const [search, setSearch] = useState("");

  const term = search.trim().toLowerCase();
  const matches = users?.filter((user) =>
    `${user.full_name} ${user.email}`.toLowerCase().includes(term),
  );

  return (
    <Page title="Users" note="Everyone who has signed in with Google.">
      <PageBody>
        {isPending && <Loading />}
        {error && <LoadError error={error} onRetry={refetch} />}
        {matches && currentUser && (
          <>
            <SearchInput label="Search by name or email" value={search} onChange={setSearch} />
            {matches.length > 0 ? (
              <UsersTable users={matches} currentUserId={currentUser.id} />
            ) : (
              <Empty icon={UserSearch}>No users match your search.</Empty>
            )}
          </>
        )}
      </PageBody>
    </Page>
  );
}

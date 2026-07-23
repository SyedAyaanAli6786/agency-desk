# AgencyDesk Design Document

## Schema-Enforced Tenant Isolation
To guarantee absolute tenant isolation at the database level, we rely on **PostgreSQL Row-Level Security (RLS)**.
Every tenant-scoped table (e.g., `projects`, `tasks`, `comments`, `time_entries`) includes a `tenant_id` column. We defined a universal RLS policy for these tables during migration:
```sql
CREATE POLICY tenant_isolation_policy ON <table_name> AS PERMISSIVE FOR ALL 
USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);
```
At the application layer, the FastAPI authentication dependency extracts the requested `X-Tenant-ID` from the client. Before running any business logic, it executes `SET LOCAL app.current_tenant_id = '...'` for the duration of the database transaction. 
This means even if a developer forgets to add `.filter(tenant_id == ...)` to a SQLAlchemy query, the database itself intercepts the query and restricts the returned rows strictly to the active tenant. A cross-tenant leak is impossible by design.

## Client Visibility
Internal content leaks are prevented by a combination of schema design and endpoint-level authorization.
- Tables like `tasks` and `comments` have an `is_internal` boolean flag.
- When a user with the `client_user` role requests tasks or comments, the API explicitly appends `.filter(models.Task.is_internal == False)` to the SQLAlchemy query.
- Furthermore, the API verifies that the client user is only accessing projects associated with their specific `client_id` (organization).

## Identity Model (One Person, Two Agencies)
The identity model separates global authentication from tenant-specific authorization using an association table (`tenant_users`).
- **Global:** The `users` table holds the unique email and password hash. A user logs in once and receives a JWT representing their global identity.
- **Tenant Context:** The `tenant_users` table links a `user_id` to a `tenant_id` and stores context-specific data: `role` (`agency_admin`, `agency_member`, `client_user`) and `client_id` (if they are a guest).
- When accessing the API, the frontend sends the JWT (who they are) and the `X-Tenant-ID` (where they want to operate). The backend verifies that a record exists in `tenant_users` for that specific combination. This cleanly allows `shared@example.com` to be an `agency_member` in Tenant A, and a `client_user` in Tenant B, with completely independent permissions.

## Edge Case Highlight: Invite Races & Double Acceptance
Handling invite races is notoriously tricky. If two admins invite the same email simultaneously, or a user clicks "Accept" twice in rapid succession, it can lead to duplicate accounts or crashed states.
I am proud of handling this robustly using database constraints:
1. **Idempotent Invites:** The `invites` table has a composite unique constraint on `(tenant_id, email)`. If a second admin tries to invite the same email, the database throws an IntegrityError, which the API catches and cleanly handles (e.g., by returning the existing pending invite or a 409 Conflict), preventing duplicate invite records.
2. **Safe Acceptance:** The `invites` table tracks `status = 'PENDING' | 'ACCEPTED'`. The acceptance endpoint uses a transaction to find the invite, verify it's `PENDING`, update it to `ACCEPTED`, and insert the `tenant_user` record. The `tenant_users` table itself has a composite primary key on `(tenant_id, user_id)`, ensuring a user can never be added to the same tenant twice, even if concurrent requests bypass the application-level status check.

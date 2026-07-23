BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> e7d8a0190520

CREATE TABLE tenants (
    id UUID NOT NULL, 
    name VARCHAR NOT NULL, 
    PRIMARY KEY (id)
);

CREATE TABLE users (
    id UUID NOT NULL, 
    email VARCHAR NOT NULL, 
    password_hash VARCHAR NOT NULL, 
    name VARCHAR NOT NULL, 
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE clients (
    id UUID NOT NULL, 
    tenant_id UUID NOT NULL, 
    name VARCHAR NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(tenant_id) REFERENCES tenants (id)
);

CREATE INDEX ix_clients_tenant_id ON clients (tenant_id);

CREATE TABLE invites (
    id UUID NOT NULL, 
    tenant_id UUID NOT NULL, 
    email VARCHAR NOT NULL, 
    role VARCHAR NOT NULL, 
    client_id UUID, 
    token VARCHAR NOT NULL, 
    status VARCHAR NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(client_id) REFERENCES clients (id), 
    FOREIGN KEY(tenant_id) REFERENCES tenants (id), 
    CONSTRAINT uq_tenant_email_invite UNIQUE (tenant_id, email), 
    UNIQUE (token)
);

CREATE INDEX ix_invites_tenant_id ON invites (tenant_id);

CREATE TABLE projects (
    id UUID NOT NULL, 
    tenant_id UUID NOT NULL, 
    client_id UUID NOT NULL, 
    name VARCHAR NOT NULL, 
    description TEXT, 
    PRIMARY KEY (id), 
    FOREIGN KEY(client_id) REFERENCES clients (id), 
    FOREIGN KEY(tenant_id) REFERENCES tenants (id)
);

CREATE INDEX ix_projects_tenant_id ON projects (tenant_id);

CREATE TABLE tenant_users (
    tenant_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    role VARCHAR NOT NULL, 
    client_id UUID, 
    PRIMARY KEY (tenant_id, user_id), 
    FOREIGN KEY(client_id) REFERENCES clients (id), 
    FOREIGN KEY(tenant_id) REFERENCES tenants (id), 
    FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE project_members (
    project_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    PRIMARY KEY (project_id, user_id), 
    FOREIGN KEY(project_id) REFERENCES projects (id), 
    FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE tasks (
    id UUID NOT NULL, 
    tenant_id UUID NOT NULL, 
    project_id UUID NOT NULL, 
    title VARCHAR NOT NULL, 
    description TEXT, 
    status VARCHAR NOT NULL, 
    priority VARCHAR NOT NULL, 
    assignee_id UUID, 
    due_date DATE, 
    is_internal BOOLEAN NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(assignee_id) REFERENCES users (id), 
    FOREIGN KEY(project_id) REFERENCES projects (id), 
    FOREIGN KEY(tenant_id) REFERENCES tenants (id)
);

CREATE INDEX ix_tasks_tenant_id ON tasks (tenant_id);

CREATE TABLE comments (
    id UUID NOT NULL, 
    tenant_id UUID NOT NULL, 
    task_id UUID NOT NULL, 
    author_id UUID NOT NULL, 
    content TEXT NOT NULL, 
    is_internal BOOLEAN NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(author_id) REFERENCES users (id), 
    FOREIGN KEY(task_id) REFERENCES tasks (id), 
    FOREIGN KEY(tenant_id) REFERENCES tenants (id)
);

CREATE INDEX ix_comments_tenant_id ON comments (tenant_id);

CREATE TABLE files (
    id UUID NOT NULL, 
    tenant_id UUID NOT NULL, 
    task_id UUID NOT NULL, 
    uploader_id UUID NOT NULL, 
    filename VARCHAR NOT NULL, 
    file_url VARCHAR NOT NULL, 
    status VARCHAR NOT NULL, 
    is_internal BOOLEAN NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(task_id) REFERENCES tasks (id), 
    FOREIGN KEY(tenant_id) REFERENCES tenants (id), 
    FOREIGN KEY(uploader_id) REFERENCES users (id)
);

CREATE INDEX ix_files_tenant_id ON files (tenant_id);

CREATE TABLE time_entries (
    id UUID NOT NULL, 
    tenant_id UUID NOT NULL, 
    task_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    duration_minutes INTEGER NOT NULL, 
    note TEXT, 
    date DATE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(task_id) REFERENCES tasks (id), 
    FOREIGN KEY(tenant_id) REFERENCES tenants (id), 
    FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE INDEX ix_time_entries_tenant_id ON time_entries (tenant_id);

ALTER TABLE clients ENABLE ROW LEVEL SECURITY;;

ALTER TABLE clients FORCE ROW LEVEL SECURITY;;

CREATE POLICY tenant_isolation_policy ON clients AS PERMISSIVE FOR ALL USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);;

ALTER TABLE invites ENABLE ROW LEVEL SECURITY;;

ALTER TABLE invites FORCE ROW LEVEL SECURITY;;

CREATE POLICY tenant_isolation_policy ON invites AS PERMISSIVE FOR ALL USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);;

ALTER TABLE projects ENABLE ROW LEVEL SECURITY;;

ALTER TABLE projects FORCE ROW LEVEL SECURITY;;

CREATE POLICY tenant_isolation_policy ON projects AS PERMISSIVE FOR ALL USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);;

ALTER TABLE tenant_users ENABLE ROW LEVEL SECURITY;;

ALTER TABLE tenant_users FORCE ROW LEVEL SECURITY;;

CREATE POLICY tenant_isolation_policy ON tenant_users AS PERMISSIVE FOR ALL USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);;

ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;;

ALTER TABLE tasks FORCE ROW LEVEL SECURITY;;

CREATE POLICY tenant_isolation_policy ON tasks AS PERMISSIVE FOR ALL USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);;

ALTER TABLE comments ENABLE ROW LEVEL SECURITY;;

ALTER TABLE comments FORCE ROW LEVEL SECURITY;;

CREATE POLICY tenant_isolation_policy ON comments AS PERMISSIVE FOR ALL USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);;

ALTER TABLE files ENABLE ROW LEVEL SECURITY;;

ALTER TABLE files FORCE ROW LEVEL SECURITY;;

CREATE POLICY tenant_isolation_policy ON files AS PERMISSIVE FOR ALL USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);;

ALTER TABLE time_entries ENABLE ROW LEVEL SECURITY;;

ALTER TABLE time_entries FORCE ROW LEVEL SECURITY;;

CREATE POLICY tenant_isolation_policy ON time_entries AS PERMISSIVE FOR ALL USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid);;

INSERT INTO alembic_version (version_num) VALUES ('e7d8a0190520') RETURNING alembic_version.version_num;

COMMIT;


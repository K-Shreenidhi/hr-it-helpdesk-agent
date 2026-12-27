CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE employees (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    department TEXT NOT NULL,
    is_hr BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE leave_balances (
    employee_id TEXT REFERENCES employees(id),
    leave_type TEXT NOT NULL,
    total INT NOT NULL,
    used INT NOT NULL,
    PRIMARY KEY (employee_id, leave_type)
);

CREATE TABLE tickets (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    employee_id TEXT REFERENCES employees(id),
    category TEXT NOT NULL CHECK (category IN ('HR', 'IT')),
    summary TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE policy_chunks (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source TEXT NOT NULL,
    section TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(384) NOT NULL
);

INSERT INTO employees VALUES
 ('E101', 'Asha Rao', 'asha@example.com', '9000000101', 'Engineering', FALSE),
 ('E102', 'Ravi Kumar', 'ravi@example.com', '9000000102', 'Sales', FALSE),
 ('E103', 'Meera Iyer', 'meera@example.com', '9000000103', 'HR', TRUE);

INSERT INTO leave_balances VALUES
 ('E101', 'casual', 12, 3), ('E101', 'sick', 10, 1), ('E101', 'earned', 18, 10),
 ('E102', 'casual', 12, 5), ('E102', 'sick', 10, 2), ('E102', 'earned', 18, 6),
 ('E103', 'casual', 12, 2), ('E103', 'sick', 10, 0), ('E103', 'earned', 18, 4);

-- The agent connects as this restricted role, never as admin
CREATE ROLE helpdesk_app LOGIN PASSWORD 'app_dev_pw';
GRANT USAGE ON SCHEMA public TO helpdesk_app;
GRANT SELECT ON employees, leave_balances, policy_chunks TO helpdesk_app;
GRANT SELECT, INSERT ON tickets TO helpdesk_app;

ALTER TABLE employees ENABLE ROW LEVEL SECURITY;
ALTER TABLE leave_balances ENABLE ROW LEVEL SECURITY;
ALTER TABLE tickets ENABLE ROW LEVEL SECURITY;

-- HR status is looked up from the employee ID, so the app cannot claim it.
-- SECURITY DEFINER lets the lookup read employees without triggering the
-- employees policy again (which would recurse forever).
CREATE FUNCTION current_user_is_hr() RETURNS BOOLEAN
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp
AS $$
    SELECT COALESCE((SELECT is_hr FROM public.employees
                     WHERE id = current_setting('app.employee_id', true)), FALSE)
$$;
REVOKE EXECUTE ON FUNCTION current_user_is_hr() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION current_user_is_hr() TO helpdesk_app;

CREATE POLICY own_or_hr ON employees FOR SELECT TO helpdesk_app
USING (id = current_setting('app.employee_id', true)
       OR current_user_is_hr());

CREATE POLICY own_or_hr ON leave_balances FOR SELECT TO helpdesk_app
USING (employee_id = current_setting('app.employee_id', true)
       OR current_user_is_hr());

CREATE POLICY own_or_hr ON tickets TO helpdesk_app
USING (employee_id = current_setting('app.employee_id', true)
       OR current_user_is_hr());
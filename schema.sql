CREATE TABLE roles (
    id          SERIAL PRIMARY KEY,
    role_name   VARCHAR(50) UNIQUE NOT NULL,
    permissions TEXT NOT NULL
);

CREATE TABLE users (
    id        SERIAL PRIMARY KEY,
    name      VARCHAR(100) NOT NULL,
    email     VARCHAR(150) UNIQUE NOT NULL,
    role_id   INT NOT NULL REFERENCES roles(id)
);

CREATE TABLE files (
    id          SERIAL PRIMARY KEY,
    filename    VARCHAR(255) NOT NULL,
    cloud_path  TEXT NOT NULL,
    owner_id    INT NOT NULL REFERENCES users(id),
    upload_date TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE file_metadata (
    file_id     INT PRIMARY KEY REFERENCES files(id) ON DELETE CASCADE,
    subject     VARCHAR(100),
    tags        TEXT,
    description TEXT
);

CREATE TABLE access_logs (
    log_id     SERIAL PRIMARY KEY,
    user_id    INT REFERENCES users(id),
    file_id    INT REFERENCES files(id) ON DELETE SET NULL,
    action     VARCHAR(30) NOT NULL,
    timestamp  TIMESTAMP NOT NULL DEFAULT NOW()
);

INSERT INTO roles (role_name, permissions) VALUES
 ('admin',   'all'),
 ('teacher', 'upload,edit,delete_own,view,download'),
 ('student', 'view,download');
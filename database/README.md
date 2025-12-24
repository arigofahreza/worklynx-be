# Worklynx PostgreSQL Database

Database schema untuk aplikasi Worklynx dengan PostgreSQL.

## 📋 Database Structure

### Core Tables

1. **users** - User management dengan OAuth support
2. **projects** - Project management
3. **project_members** - Project team members (Many-to-Many)
4. **tasks** - Task management dengan Kanban support
5. **calendar_events** - Calendar dengan Google Calendar sync
6. **event_attendees** - Event participants (Many-to-Many)

### Data Management Tables

7. **suppliers** - Supplier catalog
8. **materials** - Material catalog dengan stock management
9. **file_items** - File & folder management (NAS)

### Communication Tables

10. **comments** - Nested/threaded comments untuk tasks
11. **notifications** - User notifications
12. **activity_logs** - Audit trail untuk semua perubahan

## 🚀 Setup Instructions

### 1. Install PostgreSQL

**Windows:**
```powershell
# Download dari https://www.postgresql.org/download/windows/
# Atau gunakan chocolatey:
choco install postgresql
```

**Linux:**
```bash
sudo apt-get update
sudo apt-get install postgresql postgresql-contrib
```

**Mac:**
```bash
brew install postgresql
```

### 2. Create Database

```bash
# Login ke PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE worklynx;

# Create user (optional)
CREATE USER worklynx_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE worklynx TO worklynx_user;

# Exit
\q
```

### 3. Import Schema

```bash
# Import DDL
psql -U postgres -d worklynx -f schema.sql

# Atau menggunakan user yang dibuat
psql -U worklynx_user -d worklynx -f schema.sql
```

### 4. Verify Installation

```bash
# Connect to database
psql -U postgres -d worklynx

# List tables
\dt

# Describe table structure
\d users
\d tasks

# Exit
\q
```

## 🔧 Environment Variables

Update file `.env.local` di project:

```env
# Database
DATABASE_URL="postgresql://worklynx_user:your_password@localhost:5432/worklynx"

# Or separate variables
DB_HOST=localhost
DB_PORT=5432
DB_NAME=worklynx
DB_USER=worklynx_user
DB_PASSWORD=your_password

# Google OAuth (existing)
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret
NEXTAUTH_SECRET=your_nextauth_secret
NEXTAUTH_URL=http://localhost:3000
```

## 📊 Database Features

### Automatic Timestamps

Semua tabel utama memiliki:
- `created_at` - Auto-set saat insert
- `updated_at` - Auto-update saat update (via trigger)

### Indexes

Indexes sudah dibuat untuk:
- Foreign keys
- Frequently queried fields (status, priority, email, etc.)
- Search fields (name, code, etc.)

### Constraints

- Primary Keys: `id SERIAL PRIMARY KEY`
- Foreign Keys: `REFERENCES table(id) ON DELETE CASCADE/SET NULL`
- Check Constraints: untuk enum values (status, priority, etc.)
- Unique Constraints: untuk email, code, dll

### Views

3 views untuk query yang sering digunakan:
- `v_tasks_detailed` - Tasks dengan info project & assignee
- `v_unread_notifications` - Jumlah notifikasi belum dibaca per user
- `v_project_stats` - Statistik project (tasks, members, budget)

## 🔍 Common Queries

### Get User with Projects

```sql
SELECT 
    u.id,
    u.name,
    u.email,
    json_agg(
        json_build_object(
            'project_id', p.id,
            'project_name', p.name,
            'role', pm.role
        )
    ) AS projects
FROM users u
LEFT JOIN project_members pm ON pm.user_id = u.id
LEFT JOIN projects p ON p.id = pm.project_id
WHERE u.id = 1
GROUP BY u.id;
```

### Get Tasks by Project with Comments Count

```sql
SELECT 
    t.*,
    COUNT(c.id) AS comment_count,
    u.name AS assigned_to_name
FROM tasks t
LEFT JOIN comments c ON c.task_id = t.id
LEFT JOIN users u ON u.id = t.assigned_to
WHERE t.project_id = 1
GROUP BY t.id, u.name
ORDER BY t.created_at DESC;
```

### Get Nested Comments (Threaded)

```sql
-- Root comments
SELECT * FROM comments 
WHERE task_id = 1 AND parent_comment_id IS NULL
ORDER BY created_at;

-- Replies to a comment
SELECT * FROM comments 
WHERE parent_comment_id = 5
ORDER BY created_at;
```

### Get User Activity Log

```sql
SELECT 
    al.*,
    u.name AS user_name
FROM activity_logs al
LEFT JOIN users u ON u.id = al.user_id
WHERE al.entity_type = 'task' AND al.entity_id = 10
ORDER BY al.created_at DESC;
```

## 🔐 Security Best Practices

### Row-Level Security (Optional)

```sql
-- Enable RLS
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see tasks in their projects
CREATE POLICY tasks_project_members ON tasks
    FOR SELECT
    USING (
        project_id IN (
            SELECT project_id 
            FROM project_members 
            WHERE user_id = current_user_id()
        )
    );
```

### Backup Database

```bash
# Full backup
pg_dump -U postgres worklynx > worklynx_backup.sql

# Backup with compression
pg_dump -U postgres worklynx | gzip > worklynx_backup.sql.gz

# Restore
psql -U postgres worklynx < worklynx_backup.sql
```

## 📦 Migrations

Untuk perubahan schema di masa depan, gunakan migration tool seperti:

- **node-pg-migrate**
- **TypeORM migrations**
- **Prisma migrate**
- **Knex.js migrations**

### Example Migration Setup (node-pg-migrate)

```bash
# Install
npm install -g node-pg-migrate

# Create migration
node-pg-migrate create add-task-labels

# Run migrations
node-pg-migrate up

# Rollback
node-pg-migrate down
```

## 🔌 Database Client Libraries

### Node.js / Next.js

```bash
# PostgreSQL client
npm install pg

# Or use ORM
npm install prisma @prisma/client
# OR
npm install typeorm reflect-metadata
```

### Example Connection (pg)

```typescript
import { Pool } from 'pg';

const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
});

export default pool;
```

## 📈 Performance Tuning

### Analyze Queries

```sql
-- Explain query plan
EXPLAIN ANALYZE 
SELECT * FROM tasks WHERE status = 'in-progress';

-- Find slow queries
SELECT 
    query,
    calls,
    total_time,
    mean_time
FROM pg_stat_statements
ORDER BY mean_time DESC
LIMIT 10;
```

### Vacuum & Analyze

```bash
# Analyze tables for query optimization
ANALYZE;

# Vacuum to reclaim storage
VACUUM;

# Full vacuum (requires exclusive lock)
VACUUM FULL;
```

## 🆘 Troubleshooting

### Connection Issues

```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Start PostgreSQL
sudo systemctl start postgresql

# Check listening port
sudo netstat -plunt | grep postgres
```

### Reset Database

```bash
# Drop and recreate
psql -U postgres
DROP DATABASE worklynx;
CREATE DATABASE worklynx;
\q

# Re-import schema
psql -U postgres -d worklynx -f schema.sql
```

## 📚 Resources

- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [PostgreSQL Tutorial](https://www.postgresqltutorial.com/)
- [pg (node-postgres) Docs](https://node-postgres.com/)

## 🎯 Next Steps

1. ✅ Setup PostgreSQL database
2. ✅ Import schema
3. 🔄 Update Next.js untuk konek ke PostgreSQL
4. 🔄 Buat API routes untuk CRUD operations
5. 🔄 Update frontend untuk fetch dari API routes
6. 🔄 Implementasi authentication dengan database

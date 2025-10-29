# PostgreSQL Bulk Update Tool

A Streamlit-based tool for safely updating multiple tables across multiple PostgreSQL databases.

## Features

✅ **Connection Testing** - Test database connections before making changes
✅ **Multi-Database Support** - Update the same table across different databases
✅ **Before/After Preview** - View current values and compare with new values
✅ **Dry-Run Mode** - Test queries without committing changes
✅ **Transaction Safety** - Auto-rollback on errors
✅ **Intuitive UI** - Simple 4-step workflow

## Installation

```bash
pip install -r requirements_updater.txt
```

## Usage

```bash
streamlit run db_bulk_updater.py
```

## Workflow

### Step 1: Configure Connection
In the sidebar, enter your database credentials:
- Host
- Port
- Username
- Password

Click **"Test Connection"** to verify connectivity.

### Step 2: Select Targets
Add databases and tables you want to update:
```
Database: dev_reports_oct24
Tables:
configuration
users
```

### Step 3: Define Updates
For each table, define what to update using JSON format:

**Example:**
```json
SET: {"val": "localhost"}
WHERE: {"key": "GRPC_IAM_HOST"}
```

This will generate:
```sql
UPDATE configuration SET val = 'localhost' WHERE key = 'GRPC_IAM_HOST';
```

### Step 4: Preview & Verify
1. Review generated SQL queries
2. Click **"Fetch Current Values"** to see before/after comparison
3. Verify the changes are correct

### Step 5: Execute
1. Enable **Dry Run** for testing (recommended)
2. Click **"Execute All Updates"**
3. Review results

## Example Use Case

**Scenario:** Update GRPC host configuration in both dev and prod databases

**Configuration:**
```python
# Targets
Databases: dev_reports_oct24, prod_reports_oct24
Table: configuration

# Updates
SET: {"val": "localhost"}
WHERE: {"key": "GRPC_IAM_HOST"}
```

**Result:** Both databases get updated with a single configuration!

## Safety Tips

1. Always test connections first
2. Fetch current values to verify targets
3. Run in Dry-Run mode initially
4. Review results before disabling Dry-Run
5. Keep auto-rollback enabled

## Notes

- Same table in multiple DBs? Define update once, applies to all!
- All operations are transactional
- Errors trigger automatic rollback (if enabled)
- SQL injection prevention via parameterized queries
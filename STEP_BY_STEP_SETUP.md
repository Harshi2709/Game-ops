# Step-by-Step Setup Guide - Game Ops System

Complete setup instructions for Windows systems.

---

## Prerequisites Installation

### 1. Install Python (if not installed)

1. Download Python 3.9+ from https://www.python.org/downloads/
2. Run the installer
3. **IMPORTANT**: Check "Add Python to PATH" during installation
4. Click "Install Now"
5. Verify installation:
   ```cmd
   python --version
   ```
   Should show: `Python 3.9.x` or higher

### 2. Install Node.js (if not installed)

1. Download Node.js 18+ from https://nodejs.org/
2. Run the installer (choose LTS version)
3. Accept all defaults
4. Verify installation:
   ```cmd
   node --version
   npm --version
   ```

### 3. Install PostgreSQL (if not installed)

1. Download PostgreSQL 12+ from https://www.postgresql.org/download/windows/
2. Run the installer
3. During installation:
   - Set password for postgres user (remember this!)
   - Default port: 5432
   - Install pgAdmin (optional but recommended)
4. Verify installation:
   ```cmd
   psql --version
   ```

---

## Part 1: Database Setup

### Step 1.1: Start PostgreSQL Service

1. Open **Services** (Win + R, type `services.msc`)
2. Find "postgresql-x64-XX" service
3. Make sure it's **Running**
4. If not, right-click → **Start**

### Step 1.2: Create Database

**Option A: Using Command Line (psql)**

```cmd
# Open Command Prompt as Administrator
psql -U postgres

# You'll be prompted for password (the one you set during installation)
# Then run these commands in psql:

CREATE DATABASE game_ops;
\l
# (Should see game_ops in the list)

\q
# (Exit psql)
```

**Option B: Using pgAdmin (GUI)**

1. Open pgAdmin
2. Connect to PostgreSQL (enter your password)
3. Right-click "Databases" → "Create" → "Database"
4. Name: `game_ops`
5. Click "Save"

### Step 1.3: Verify Database Connection

```cmd
psql -U postgres -d game_ops -c "SELECT version();"
```

Should display PostgreSQL version without errors.

---

## Part 2: Backend Setup

### Step 2.1: Navigate to Backend Directory

```cmd
cd C:\Users\Admin\Desktop\Gaming_event\backend
```

### Step 2.2: Create Virtual Environment

```cmd
# Create virtual environment
python -m venv venv

# You should now see a 'venv' folder in backend directory
```

### Step 2.3: Activate Virtual Environment

```cmd
venv\Scripts\activate
```

✅ Your prompt should now show `(venv)` at the beginning:
```
(venv) C:\Users\Admin\Desktop\Gaming_event\backend>
```

**IMPORTANT**: Keep this terminal open with venv activated!

### Step 2.4: Install Python Dependencies

```cmd
pip install -r requirements.txt
```

This will install:
- FastAPI
- SQLAlchemy
- PostgreSQL driver
- scikit-learn
- pytest
- And more...

Wait for all packages to install (may take 2-3 minutes).

### Step 2.5: Configure Database Connection (Optional)

**Default connection** (if you used default postgres password):
```
postgresql://postgres:postgres@localhost:5432/game_ops
```

**If you used a different password**, set the DATABASE_URL:

```cmd
set DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/game_ops
```

Replace `YOUR_PASSWORD` with your actual postgres password.

### Step 2.6: Run Backend Server

```cmd
python main.py
```

✅ **Expected Output**:
```
2026-06-17 12:47:00 | INFO     | game_ops | setup_logging:50 | Logging configured - Level: INFO, File: C:\Users\Admin\Desktop\Gaming_event\backend\logs\game_ops.log
2026-06-17 12:47:00 | INFO     | game_ops | <module>:12 | Database tables created/verified
2026-06-17 12:47:00 | INFO     | game_ops | <module>:29 | FastAPI application initialized
INFO:     Started server process [XXXX]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

### Step 2.7: Verify Backend is Running

Open a **NEW Command Prompt** (keep the first one running!) and test:

```cmd
curl http://localhost:8000/health
```

✅ **Expected Response**:
```json
{"status":"healthy"}
```

**Or** open your browser and go to:
- `http://localhost:8000/docs` - API documentation (should load Swagger UI)
- `http://localhost:8000/health` - Should show `{"status":"healthy"}`

### Step 2.8: Check Logs (Optional)

Backend logs are saved in:
```
backend/logs/game_ops.log
```

You can view them:
```cmd
type logs\game_ops.log
```

---

## Part 3: Frontend Setup

### Step 3.1: Open New Terminal

**DO NOT close the backend terminal!**

Open a **NEW Command Prompt**:
1. Press `Win + R`
2. Type `cmd`
3. Press Enter

### Step 3.2: Navigate to Frontend Directory

```cmd
cd C:\Users\Admin\Desktop\Gaming_event\frontend
```

### Step 3.3: Install Node Dependencies

```cmd
npm install
```

This will install:
- React
- Vite
- Dependencies from package.json

Wait for installation (may take 2-3 minutes).

✅ You should see `node_modules` folder created.

### Step 3.4: Run Frontend Development Server

```cmd
npm run dev
```

✅ **Expected Output**:
```
VITE v5.x.x  ready in XXX ms

➜  Local:   http://localhost:3000/
➜  Network: use --host to expose
➜  press h to show help
```

### Step 3.5: Open Dashboard in Browser

Open your web browser and navigate to:
```
http://localhost:3000
```

✅ **You should see**:
- Game Ops Dashboard header
- Event stats banner (showing 0 matches initially)
- Navigation tabs (Leaderboard, Flagged Players, Matchmaking, Upload Data)

---

## Part 4: Load Sample Data

### Step 4.1: Open Third Terminal

Open **ANOTHER NEW Command Prompt** (keep backend and frontend running):

```cmd
cd C:\Users\Admin\Desktop\Gaming_event
```

### Step 4.2: Upload Sample Data

**Option A: Using PowerShell**
```powershell
# Open PowerShell (not cmd)
Invoke-WebRequest -Uri http://localhost:8000/api/submit-batch -Method POST -Form @{file=Get-Item .\seed_data.csv}
```

**Option B: Using the Dashboard**
1. Go to http://localhost:3000
2. Click "Upload Data" tab
3. Click "CSV Upload" option
4. Click file input
5. Select `seed_data.csv` from project root
6. Click "Upload CSV"

**Option C: Using curl (if installed)**
```cmd
curl -X POST http://localhost:8000/api/submit-batch -F "file=@seed_data.csv"
```

✅ **Expected Response**:
```json
{
  "total_processed": 70,
  "results": [...]
}
```

### Step 4.3: Verify Data Loaded

1. Go to http://localhost:3000
2. Check Event Stats banner:
   - Total Matches: 70
   - Players: 59
   - Flagged: ~3
3. Click "Leaderboard" tab - should show ranked players
4. Click "Flagged Players" tab - should show P003, P036, P046

---

## Part 5: Verification & Testing

### Test 1: Check Backend Logs

```cmd
cd backend
type logs\game_ops.log
```

Should show:
- Match submissions
- Validation decisions
- API requests

### Test 2: Check API Directly

```cmd
curl http://localhost:8000/api/stats/event
```

Should return event statistics JSON.

### Test 3: Test Dashboard Features

1. **Leaderboard Tab**:
   - Switch between Global and regions (India, SEA, etc.)
   - Verify players are ranked by score

2. **Flagged Players Tab**:
   - Should show suspicious matches
   - Try clearing one (click "Clear" button)
   - Should move to leaderboard

3. **Matchmaking Tab**:
   - Should show player groups
   - Groups organized by region and skill tier

4. **Upload Tab**:
   - Try submitting a single match manually
   - Fill in form and submit

### Test 4: Run Unit Tests

```cmd
cd backend
venv\Scripts\activate
pytest tests/ -v
```

✅ Should show 280+ tests passing with 90%+ coverage.

---

## Part 6: Stopping the System

### Stop Frontend
In the frontend terminal:
- Press `Ctrl + C`
- Confirm with `Y` if prompted

### Stop Backend
In the backend terminal:
- Press `Ctrl + C`
- Wait for graceful shutdown

### Deactivate Virtual Environment
```cmd
deactivate
```

---

## Troubleshooting

### Problem: Backend won't start

**Error**: `ModuleNotFoundError: No module named 'fastapi'`

**Solution**:
```cmd
cd backend
venv\Scripts\activate
pip install -r requirements.txt
```

---

**Error**: `psycopg2.OperationalError: could not connect to server`

**Solutions**:
1. Check PostgreSQL is running (Services)
2. Verify database exists:
   ```cmd
   psql -U postgres -l
   ```
3. Check DATABASE_URL:
   ```cmd
   set DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/game_ops
   ```

---

**Error**: `sqlalchemy.exc.ProgrammingError: (psycopg2.errors.UndefinedTable)`

**Solution**: Database tables not created. Restart backend server:
```cmd
cd backend
venv\Scripts\activate
python main.py
```
Tables are auto-created on startup.

---

### Problem: Frontend won't start

**Error**: `npm: command not found`

**Solution**: Install Node.js from https://nodejs.org/

---

**Error**: `Cannot find module 'react'`

**Solution**:
```cmd
cd frontend
npm install
```

---

**Error**: Frontend loads but shows "Cannot reach backend"

**Solutions**:
1. Verify backend is running: `http://localhost:8000/health`
2. Check backend terminal for errors
3. Restart backend

---

### Problem: CSV upload fails

**Error**: `400 Bad Request` or validation errors

**Solutions**:
1. Check CSV format matches:
   ```csv
   player_id,match_id,region,device,ping,score,kills,deaths,match_duration_seconds
   ```
2. Ensure match_id values are unique
3. Check all required columns present

---

### Problem: Tests fail

**Error**: `ImportError` or module errors

**Solution**:
```cmd
cd backend
venv\Scripts\activate
pip install pytest pytest-cov
pytest tests/ -v
```

---

**Error**: `Database locked` during tests

**Solution**: Tests use in-memory SQLite, no action needed. This is expected for concurrent test runs.

---

## Quick Reference: Daily Startup

Once everything is set up, use these commands to start the system:

### Terminal 1: Backend
```cmd
cd C:\Users\Admin\Desktop\Gaming_event\backend
venv\Scripts\activate
python main.py
```

### Terminal 2: Frontend
```cmd
cd C:\Users\Admin\Desktop\Gaming_event\frontend
npm run dev
```

### Open Browser
```
http://localhost:3000
```

---

## System URLs

| Service | URL | Purpose |
|---------|-----|---------|
| Frontend Dashboard | http://localhost:3000 | Main UI |
| Backend API | http://localhost:8000 | REST API |
| API Docs (Swagger) | http://localhost:8000/docs | Interactive API docs |
| Health Check | http://localhost:8000/health | Backend status |

---

## File Locations

| Item | Path |
|------|------|
| Backend Logs | `backend/logs/game_ops.log` |
| Database | PostgreSQL (localhost:5432/game_ops) |
| Sample Data | `seed_data.csv` (project root) |
| Virtual Environment | `backend/venv/` |
| Node Modules | `frontend/node_modules/` |

---

## Next Steps

After successful setup:

1. **Explore the Dashboard**: Try all tabs and features
2. **Read Documentation**: Check `README.md`, `ARCHITECTURE.md`
3. **Run Tests**: `pytest tests/ -v --cov=app`
4. **Check Logs**: See what's being logged in `backend/logs/`
5. **Submit Custom Matches**: Use Upload tab to test validation
6. **Review Flagged Players**: Practice clearing/banning suspects

---

## Getting Help

If you encounter issues not covered here:

1. Check logs: `backend/logs/game_ops.log`
2. Verify all services running
3. Review error messages carefully
4. Check `SETUP.md` for additional troubleshooting
5. Verify Python/Node/PostgreSQL versions

---

## Success Checklist

- [ ] PostgreSQL service running
- [ ] Database `game_ops` created
- [ ] Backend virtual environment activated
- [ ] Backend dependencies installed
- [ ] Backend server running on port 8000
- [ ] Backend health check passes
- [ ] Frontend dependencies installed
- [ ] Frontend server running on port 3000
- [ ] Dashboard loads in browser
- [ ] Sample data uploaded (70 matches)
- [ ] Event stats showing in dashboard
- [ ] All tabs working (Leaderboard, Flagged, Matchmaking, Upload)
- [ ] Unit tests pass with 90%+ coverage

**If all checked ✅ - System is ready!**

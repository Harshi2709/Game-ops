# Push to GitHub - Complete Guide

## Prerequisites

1. **Git installed** - Check: `git --version`
   - If not installed: Download from https://git-scm.com/download/win

2. **GitHub account** - Create one at https://github.com if you don't have

---

## Step-by-Step Instructions

### Step 1: Verify Git Installation

```powershell
git --version
```

Expected output: `git version 2.x.x`

If not installed, download and install Git for Windows.

---

### Step 2: Configure Git (First Time Only)

```powershell
# Set your name (will appear in commits)
git config --global user.name "Your Name"

# Set your email (use your GitHub email)
git config --global user.email "your.email@example.com"

# Verify configuration
git config --list
```

---

### Step 3: Initialize Git Repository (in your project folder)

```powershell
# Navigate to project root
cd C:\Users\Admin\Desktop\Gaming_event

# Initialize git repository
git init

# Check status
git status
```

You should see a list of untracked files (red color).

---

### Step 4: Verify .gitignore is Working

**IMPORTANT**: Check that sensitive files are ignored:

```powershell
# This should NOT show .env file or logs/ directory
git status
```

✅ **Good** - If you see:
- `backend/.env` is NOT listed (it's ignored)
- `backend/logs/` is NOT listed (it's ignored)
- `node_modules/` is NOT listed (it's ignored)

❌ **Bad** - If `.env` appears in the list:
- Make sure `.gitignore` exists in project root
- Make sure it contains `.env` entry

---

### Step 5: Stage All Files

```powershell
# Add all files to staging area
git add .

# Check what will be committed (should be green now)
git status
```

---

### Step 6: Create Initial Commit

```powershell
git commit -m "Initial commit: Game Ops System with three-tier anomaly detection"
```

Expected output: Shows number of files changed.

---

### Step 7: Create GitHub Repository

1. Go to https://github.com
2. Click **"New"** button (or the + icon → New repository)
3. Fill in:
   - **Repository name**: `game-ops-system` (or your choice)
   - **Description**: "Multiplayer event backend with anti-cheat ML and leaderboard system"
   - **Visibility**: 
     - ✅ **Public** (if you want to share/showcase)
     - ✅ **Private** (if you want to keep it private)
   - **DO NOT** initialize with README, .gitignore, or license (we already have these)
4. Click **"Create repository"**

GitHub will show you a page with commands - we'll use those next.

---

### Step 8: Connect Local Repository to GitHub

Copy the repository URL from GitHub (looks like `https://github.com/yourusername/game-ops-system.git`)

```powershell
# Add remote repository
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

# Verify remote was added
git remote -v
```

Expected output:
```
origin  https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git (fetch)
origin  https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git (push)
```

---

### Step 9: Push to GitHub

```powershell
# Push code to GitHub (main branch)
git push -u origin master
```

**OR** if your default branch is `main`:

```powershell
# Rename branch to main if needed
git branch -M main

# Push to main branch
git push -u origin main
```

**First time?** You'll be prompted to login to GitHub:
- A browser window will open
- Login with your GitHub credentials
- Authorize Git

---

### Step 10: Verify on GitHub

1. Go to your repository on GitHub: `https://github.com/YOUR_USERNAME/YOUR_REPO_NAME`
2. Refresh the page
3. ✅ You should see all your files uploaded!

---

## Important: Create a README for GitHub Visitors

Your `README.md` is already in the project. GitHub will automatically display it as the homepage of your repository.

---

## Future Updates: How to Push Changes

After making changes to your code:

```powershell
# 1. Check what changed
git status

# 2. Stage all changes
git add .

# 3. Commit with a message
git commit -m "Description of what you changed"

# 4. Push to GitHub
git push
```

---

## Common Commands Reference

```powershell
# Check repository status
git status

# View commit history
git log --oneline

# See what changed in a file
git diff filename

# Discard changes to a file
git checkout -- filename

# Create a new branch
git checkout -b feature-branch-name

# Switch branches
git checkout main

# Pull latest changes from GitHub
git pull
```

---

## Security Checklist ✅

Before pushing, verify these are **NOT** in your repository:

```powershell
# Check if sensitive files are tracked
git ls-files | findstr ".env"
git ls-files | findstr "logs"
git ls-files | findstr "node_modules"
```

**Expected**: No output (files are not tracked)

If any sensitive file appears:
```powershell
# Remove from git (keeps local file)
git rm --cached backend/.env
git commit -m "Remove sensitive file"
```

---

## What Gets Pushed vs Ignored

### ✅ **Will be pushed** (Safe):
- All `.py` source code
- `README.md`, documentation files
- `requirements.txt`, `package.json`
- `.gitignore` itself
- Test files
- Sample data (`seed_data.csv`)

### ❌ **Will NOT be pushed** (Protected by .gitignore):
- `.env` file (contains database password)
- `logs/` directory (contains log files)
- `venv/` (Python virtual environment)
- `node_modules/` (Node.js dependencies)
- `__pycache__/` (Python compiled files)
- `.vscode/` (your IDE settings)

---

## Troubleshooting

### Error: "git: command not found"
**Fix**: Install Git from https://git-scm.com/download/win

### Error: "Permission denied (publickey)"
**Fix**: Use HTTPS instead of SSH:
```powershell
git remote set-url origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
```

### Error: "Updates were rejected"
**Fix**: Pull first, then push:
```powershell
git pull origin main --rebase
git push
```

### Accidentally committed .env file
**Fix**:
```powershell
# Remove from git but keep local file
git rm --cached backend/.env
git commit -m "Remove .env from repository"
git push

# Then on GitHub: Settings → Secrets → Rotate any exposed passwords
```

### Want to undo last commit (not pushed yet)
```powershell
git reset --soft HEAD~1
```

---

## GitHub Repository Settings (After Pushing)

### 1. Add a Repository Description
- Go to your repo on GitHub
- Click ⚙️ Settings
- Add description: "Multiplayer game event system with ML-based anti-cheat detection"
- Add topics: `python`, `fastapi`, `react`, `machine-learning`, `game-development`

### 2. Create a Nice README Badge
Add to the top of your `README.md`:

```markdown
# Game Ops System

[![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-blue.svg)](https://reactjs.org/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
```

### 3. Add Screenshots (Optional)
Create a `screenshots/` folder with images of your dashboard, then reference in README:

```markdown
## Screenshots

![Dashboard](screenshots/dashboard.png)
![Leaderboard](screenshots/leaderboard.png)
```

---

## Sample .gitignore Verification

Run this to verify your `.gitignore` is working:

```powershell
# This should show .gitignore is working
git check-ignore backend/.env
git check-ignore backend/logs/game_ops.log
git check-ignore frontend/node_modules/
```

**Expected output**: The file paths (means they're ignored ✅)

---

## Complete Workflow Example

```powershell
# Initial setup (do once)
cd C:\Users\Admin\Desktop\Gaming_event
git init
git add .
git commit -m "Initial commit: Game Ops System"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main

# Future updates (repeat as needed)
# ... make code changes ...
git add .
git commit -m "Add three-tier anomaly detection system"
git push

# ... make more changes ...
git add .
git commit -m "Fix leaderboard season filtering"
git push
```

---

## Need Help?

**Check Git status anytime**:
```powershell
git status
```

**View what will be committed**:
```powershell
git diff --cached
```

**Unstage a file**:
```powershell
git reset HEAD filename
```

---

## Success Checklist

After following these steps, you should have:

- ✅ Git repository initialized locally
- ✅ All files committed (except ignored ones)
- ✅ GitHub repository created
- ✅ Code pushed to GitHub
- ✅ `.env` file NOT on GitHub (kept private)
- ✅ Logs directory NOT on GitHub
- ✅ Repository visible on your GitHub profile

**Your code is now backed up and shareable! 🎉**

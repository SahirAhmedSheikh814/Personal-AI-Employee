# Personal AI Employee - Bronze Tier

> **Tagline:** Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.

A Bronze Tier implementation of a "Personal AI Employee" (Digital FTE) - an autonomous agent system that manages personal and business affairs using **Qwen Code** as the reasoning engine and Obsidian as the knowledge dashboard.

## 📋 Bronze Tier Deliverables

- ✅ Obsidian vault with `Dashboard.md` and `Company_Handbook.md`
- ✅ One working Watcher script (File System monitoring with instant detection)
- ✅ Qwen Code integration for reading/writing to the vault
- ✅ Basic folder structure: `/Inbox`, `/Needs_Action`, `/Done`
- ✅ Agent Skill implementation for processing inbox items
- ✅ Automatic file movement from Inbox to Needs_Action

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Perception    │────▶│   Reasoning      │────▶│   Action        │
│   (Watchers)    │     │   (Qwen Code)    │     │   (MCP Servers) │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                              │
                              ▼
                       ┌──────────────────┐
                       │   Obsidian Vault │
                       │   (Memory/GUI)   │
                       └──────────────────┘
```

## 📁 Project Structure

```
bronze/
├── AI_Employee_Vault/          # Obsidian vault
│   ├── Inbox/                  # Upload files here for processing
│   ├── Needs_Action/           # Items requiring attention (auto-populated)
│   ├── Done/                   # Completed tasks
│   ├── Plans/                  # Generated action plans
│   ├── Pending_Approval/       # Awaiting human approval
│   ├── Approved/               # Approved actions
│   ├── Rejected/               # Rejected actions
│   ├── Logs/                   # Audit logs
│   ├── Accounting/             # Financial records
│   ├── Briefings/              # CEO briefings
│   ├── Invoices/               # Generated invoices
│   ├── Skills/                 # Agent skills
│   │   └── process-inbox.md    # Inbox processing skill
│   ├── Dashboard.md            # Real-time status
│   ├── Company_Handbook.md     # Rules of engagement
│   └── Business_Goals.md       # Objectives & metrics
├── scripts/
│   ├── base_watcher.py         # Base class for watchers
│   ├── filesystem_watcher.py   # File system watcher (watches Inbox)
│   └── orchestrator.py         # Main orchestrator
└── README.md                   # This file
```

## 🚀 Complete Usage Sequence

### Step 1: Open the Vault in Obsidian

```bash
# Open Obsidian
# File → Open Folder → Select: F:\Personal-AI-Employee\bronze\AI_Employee_Vault
```

### Step 2: Start the File System Watcher

The watcher monitors the `/Inbox` folder for new files with **instant detection** using watchdog.

```bash
# Navigate to the bronze directory
cd F:\Personal-AI-Employee\bronze

# Start the watcher (runs continuously)
python scripts/filesystem_watcher.py AI_Employee_Vault
```

**What the watcher does:**
- Scans for existing files in `/Inbox` on startup
- Detects new files **instantly** using watchdog (no delay)
- Creates an action file in `/Needs_Action/` with metadata
- **Moves** the original file from Inbox to Needs_Action
- Keeps Inbox clean

**To run in background (Windows):**
```bash
start /B python scripts/filesystem_watcher.py AI_Employee_Vault
```

### Step 3: Start the Orchestrator

The orchestrator monitors `/Needs_Action/` and triggers Qwen Code when files are detected.

```bash
# In a new terminal window
cd F:\Personal-AI-Employee\bronze

# Start the orchestrator (runs continuously, checks every 10 seconds)
python scripts/orchestrator.py AI_Employee_Vault
```

**What the orchestrator does:**
- Scans `/Needs_Action/` for new action files
- Triggers Qwen Code to process files
- Displays processing instructions with prompts
- Updates `Dashboard.md` automatically
- Manages approved files for execution

**To run in background (Windows):**
```bash
start /B python scripts/orchestrator.py AI_Employee_Vault
```

### Step 4: Upload Files to Inbox

Place any file you want processed directly into the Inbox folder:

```bash
# Copy files to the Inbox
copy document.pdf AI_Employee_Vault\Inbox\
copy notes.txt AI_Employee_Vault\Inbox\
```

**What happens automatically:**
1. ⚡ Watcher **instantly** detects the new file (using watchdog)
2. 📝 Creates an action file in `/Needs_Action/` with metadata (keywords, priority, etc.)
3. 📦 **Moves** the original file from Inbox to Needs_Action
4. 🧹 Inbox is now clean
5. 🔔 Orchestrator detects the new action file
6. 🤖 Orchestrator triggers Qwen Code with processing prompt

### Step 5: Fully Automated Qwen Code Processing

**Everything is now fully automated!** No manual intervention required.

When the orchestrator detects files in `/Needs_Action/`, it automatically:

```
============================================================
🤖 AUTO-PROCESSING WITH QWEN CODE (FULL PERMISSIONS)
============================================================

📁 Files: 1
   - FILE_abc123_document.md

🤖 Running Qwen Code with FULL PERMISSIONS...
✅ Qwen Code completed processing
✅ Moved to Done: FILE_abc123_document.md (Qwen processed)
✅ Dashboard updated successfully
```

**What happens automatically:**
1. 🤖 Orchestrator sends pre-written prompt to Qwen Code automatically
2. 📝 Qwen Code processes files with full permissions (no manual approval needed)
3. 📦 Files moved from `/Needs_Action/` to `/Done/`
4. 📊 Dashboard updated automatically
5. ✅ **No manual steps required from you!**

**You do NOT need to:**
- ❌ Copy/paste prompts manually
- ❌ Run Qwen Code separately
- ❌ Move files manually
- ❌ Update Dashboard manually

**Everything runs automatically in the background!**

### Step 6: Qwen Code Workflow

Once Qwen Code is running, it follows this process:

```
┌──────────────────────────────────────────────────────────────────┐
│  QWEN CODE PROCESSING WORKFLOW                                   │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. Read → Analyzes action file in /Needs_Action/               │
│                                                                  │
│  2. Plan → Creates plan in /Plans/ (if multi-step task)         │
│                                                                  │
│  3. Execute → Performs actions based on Company_Handbook.md     │
│                                                                  │
│  4. Approve? → For sensitive actions:                           │
│     ┌─────────────────────────────────────────────────────┐     │
│     │ Creates file in /Pending_Approval/                  │     │
│     │ YOU review and move to:                             │     │
│     │   - /Approved/ → Qwen Code executes action          │     │
│     │   - /Rejected/ → Action cancelled                   │     │
│     └─────────────────────────────────────────────────────┘     │
│                                                                  │
│  5. Complete → Moves processed files to /Done/                  │
│                                                                  │
│  6. Update → Dashboard.md updated automatically                 │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

### Step 7: Approve Sensitive Actions (if needed)

For sensitive actions, Qwen Code creates approval requests:

```bash
# Check what needs approval
dir AI_Employee_Vault\Pending_Approval

# To approve: Move file to /Approved/
move AI_Employee_Vault\Pending_Approval\file.md AI_Employee_Vault\Approved\

# To reject: Move file to /Rejected/
move AI_Employee_Vault\Pending_Approval\file.md AI_Employee_Vault\Rejected\
```

After you approve:
- Orchestrator detects the approved file
- Displays execution instructions for Qwen Code
- Qwen Code executes the approved action
- Moves completed files to `/Done/`

### Step 8: Check Results

```bash
# View completed tasks
dir AI_Employee_Vault\Done

# Check logs
type AI_Employee_Vault\Logs\*.log

# Open Dashboard.md in Obsidian to see current status
```

## 📊 Complete Workflow Diagram

```
┌─────────────┐
│ Upload to   │
│ /Inbox/     │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│  FILESYSTEM WATCHER (Instant Detection with Watchdog)           │
│  - Detects file instantly                                       │
│  - Creates action file in /Needs_Action/                        │
│  - Moves original file from Inbox to Needs_Action               │
│  - Inbox is now clean                                           │
└──────┬──────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│  ORCHESTRATOR                                                   │
│  - Detects new action file in /Needs_Action/                    │
│  - Triggers Qwen Code with processing prompt                    │
│  - Updates Dashboard.md                                         │
└──────┬──────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│  QWEN CODE                                                      │
│  1. Read → Analyzes action file                                 │
│  2. Plan → Creates plan in /Plans/ (if complex)                 │
│  3. Execute → Performs actions                                  │
└──────┬──────────────────────────────────────────────────────────┘
       │
       ├──────────────────┬──────────────────────┐
       │                  │                      │
       ▼                  ▼                      ▼
┌─────────────┐   ┌─────────────────┐   ┌─────────────┐
│ Simple Task │   │ Needs Approval  │   │ Multi-Step  │
│             │   │                 │   │             │
│ Move to     │   │ Create file in  │   │ Create plan │
│ /Done/      │   │ /Pending_       │   │ in /Plans/  │
│ Update      │   │ Approval/       │   │ Execute     │
│ Dashboard   │   │                 │   │ step by step│
└──────┬──────┘   └────────┬────────┘   └──────┬──────┘
       │                   │                    │
       │                   ▼                    │
       │            ┌─────────────┐             │
       │            │ YOU approve │             │
       │            │ Move to     │             │
       │            │ /Approved/  │             │
       │            └──────┬──────┘             │
       │                   │                    │
       │                   ▼                    │
       │            ┌─────────────┐             │
       │            │ Qwen Code   │             │
       │            │ executes    │             │
       │            │ approved    │             │
       │            │ action      │             │
       │            └──────┬──────┘             │
       │                   │                    │
       └───────────────────┼────────────────────┘
                           │
                           ▼
                    ┌─────────────┐
                    │ Move to     │
                    │ /Done/      │
                    │ Update      │
                    │ Dashboard   │
                    └─────────────┘
```

## 🔧 Commands Reference

| Command | Purpose |
|---------|---------|
| `python scripts/filesystem_watcher.py AI_Employee_Vault` | Start file watcher (instant detection) |
| `python scripts/orchestrator.py AI_Employee_Vault` | Start orchestrator (auto-triggers Qwen Code) |
| `Ctrl+C` | Stop running script |
| `start /B python ...` | Run in background (Windows) |
| `taskkill /F /PID <pid>` | Stop background process |

**Note:** Qwen Code is now triggered automatically by the orchestrator. No need to run it manually!

## 🔐 Security

### Best Practices

- **Never store credentials** in the vault
- Use **environment variables** for API keys
- Enable **Human-in-the-Loop** for sensitive actions
- **Review logs** regularly in `Logs/`

### Approval Thresholds

| Action | Auto-Approve | Requires Approval |
|--------|--------------|-------------------|
| File review | ✅ Yes | - |
| Email replies | Known contacts | New contacts |
| Payments | < $50 recurring | > $100, new payees |

## 🐛 Troubleshooting

### Watcher not detecting files

```bash
# Check if watcher is running
# Look for output in the terminal

# Verify Inbox folder
dir AI_Employee_Vault\Inbox

# Check logs
type AI_Employee_Vault\Logs\*.log
```

### File stays in Inbox

The watcher should move files automatically. If not:
1. Check if watcher is running
2. Verify file is not open in another program
3. Restart watcher

### Orchestrator not triggering Qwen Code

```bash
# Check if orchestrator is running
# Look for "QWEN CODE PROCESSING REQUIRED" message

# Verify Needs_Action folder
dir AI_Employee_Vault\Needs_Action

# Check logs
type AI_Employee_Vault\Logs\*.log
```

### Dashboard not updating

```bash
# The orchestrator updates Dashboard automatically
# Check if orchestrator is running

# Manual update: run orchestrator once
python scripts/orchestrator.py AI_Employee_Vault
```

## 📚 Resources

- **Main Hackathon Doc:** `Personal AI Employee Hackathon 0_ Building Autonomous FTEs in 2026.md`
- **Qwen Code Docs:** https://github.com/anthropics/qwen-code
- **Obsidian Help:** https://help.obsidian.md
- **Watchdog Docs:** https://pypi.org/project/watchdog/

## 📄 License

This project is part of the Personal AI Employee Hackathon. Share and customize freely.

---

*AI Employee v0.1 (Bronze Tier) - Built for the Personal AI Employee Hackathon 2026*
*Powered by Qwen Code*

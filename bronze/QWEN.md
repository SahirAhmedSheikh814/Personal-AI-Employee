# Personal AI Employee - Bronze Tier

## Project Overview

This is a **Bronze Tier** implementation of a "Personal AI Employee" (Digital FTE) - an autonomous agent system that manages personal and business affairs using **Qwen Code** as the reasoning engine and Obsidian as the knowledge dashboard.

**Tagline:** *Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.*

### Core Architecture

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

### Key Components

| Component | Purpose | Technology |
|-----------|---------|------------|
| **Brain** | Reasoning engine | Qwen Code |
| **Memory/GUI** | Dashboard & knowledge base | Obsidian (Markdown) |
| **Senses** | Monitor Inbox folder | Python Watcher scripts |
| **Hands** | External actions | MCP Servers |
| **Persistence** | Keep agent working until complete | Persistence loop |

## Directory Structure

```
bronze/
├── AI_Employee_Vault/          # Obsidian vault (open this in Obsidian)
│   ├── Inbox/                  # Upload files here for processing
│   ├── Needs_Action/           # Items requiring attention (auto-populated)
│   ├── Done/                   # Completed tasks
│   ├── Plans/                  # Generated action plans
│   ├── Pending_Approval/       # Awaiting human approval
│   ├── Approved/               # Approved actions ready to execute
│   ├── Rejected/               # Rejected actions
│   ├── Logs/                   # Audit logs
│   ├── Accounting/             # Financial records
│   ├── Briefings/              # CEO briefings
│   ├── Invoices/               # Generated invoices
│   ├── Skills/                 # Agent skills
│   │   └── process-inbox.md    # Inbox processing skill
│   ├── Dashboard.md            # Real-time status summary
│   ├── Company_Handbook.md     # Rules of engagement
│   └── Business_Goals.md       # Objectives & metrics
├── scripts/
│   ├── base_watcher.py         # Base class for all watchers
│   ├── filesystem_watcher.py   # File system watcher (watches Inbox)
│   └── orchestrator.py         # Main orchestrator
├── .qwen/
│   └── skills/
│       └── browsing-with-playwright/   # Browser automation skill
├── skills-lock.json                    # Installed skills registry
├── README.md                           # Main documentation
└── QWEN.md                             # This file
```

## Complete Usage Sequence

### Step 1: Open the Vault in Obsidian

```bash
# Open Obsidian
# File → Open Folder → Select: F:\Personal-AI-Employee\bronze\AI_Employee_Vault
```

### Step 2: Start the File System Watcher

The watcher monitors the `/Inbox` folder inside the vault for new files.

```bash
# Navigate to the bronze directory
cd F:\Personal-AI-Employee\bronze

# Start the watcher (runs continuously, checks every 30 seconds)
python scripts/filesystem_watcher.py AI_Employee_Vault 
```

**To run in background (Windows):**
```bash
start /B python scripts/filesystem_watcher.py AI_Employee_Vault 
```

### Step 3: Start the Orchestrator

The orchestrator automatically monitors `/Needs_Action/` and triggers Qwen Code.

```bash
# In a new terminal window
cd F:\Personal-AI-Employee\bronze

# Start the orchestrator (runs continuously, checks every 10 seconds)
python scripts/orchestrator.py AI_Employee_Vault
```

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
copy invoice.docx AI_Employee_Vault\Inbox\
```

**What happens automatically:**
1. Watcher detects the new file in `/Inbox`
2. Creates an action file in `/Needs_Action/` with metadata (keywords, priority, etc.)
3. **Moves** the original file from Inbox to Needs_Action
4. Orchestrator detects the new action file
5. **Qwen Code is triggered automatically** with pre-written prompt
6. Files processed and moved to `/Done/`
7. Dashboard updated automatically

### Step 5: Fully Automated Processing

**No manual steps required!** The orchestrator automatically:

- Sends pre-written prompt to Qwen Code
- Qwen Code processes files with full permissions
- Moves completed files to `/Done/`
- Updates `Dashboard.md` automatically

**You do NOT need to:**
- ❌ Run Qwen Code manually
- ❌ Copy/paste prompts
- ❌ Move files manually
- ❌ Update Dashboard manually

### Step 6: Review and Approve (if needed)

For sensitive actions, Qwen Code will create approval requests in `/Pending_Approval/`:

```bash
# Check what needs approval
dir AI_Employee_Vault\Pending_Approval

# To approve: Move file to /Approved/
move AI_Employee_Vault\Pending_Approval\file.md AI_Employee_Vault\Approved\

# To reject: Move file to /Rejected/
move AI_Employee_Vault\Pending_Approval\file.md AI_Employee_Vault\Rejected\
```

### Step 7: Check Results

```bash
# View completed tasks
dir AI_Employee_Vault\Done

# Check logs
type AI_Employee_Vault\Logs\*.log

# Open Dashboard.md in Obsidian to see current status
```

## Workflow Summary

```
┌─────────────┐     ┌──────────────┐     ┌───────────────┐     ┌─────────────┐
│  Upload to  │────▶│   Watcher    │────▶│  Qwen Code    │────▶│   Complete  │
│   /Inbox/   │     │  Detects     │     │  Processes    │     │   /Done/    │
└─────────────┘     └──────────────┘     └───────────────┘     └─────────────┘
                           │                    │
                           │                    ▼
                           │            ┌───────────────┐
                           │            │ Needs Approval│
                           │            │ /Pending_     │
                           │            │ Approval/     │
                           │            └───────────────┘
                           ▼
                    ┌──────────────┐
                    │ Creates action│
                    │ file in       │
                    │ /Needs_Action/│
                    └──────────────┘
```

## Commands Reference

| Command | Purpose |
|---------|---------|
| `python scripts/filesystem_watcher.py AI_Employee_Vault` | Start file watcher |
| `python scripts/orchestrator.py AI_Employee_Vault` | Start orchestrator (auto-triggers Qwen Code) |
| `Ctrl+C` | Stop running script |
| `start /B python ...` | Run in background (Windows) |

**Note:** Qwen Code is now triggered automatically by the orchestrator. No need to run it manually!

## Development Conventions

### Human-in-the-Loop Pattern

For sensitive actions (payments, emails to new contacts):

1. Qwen Code creates approval request in `/Pending_Approval/`
2. Human reviews and moves file to `/Approved/` or `/Rejected/`
3. Qwen Code executes approved actions

### Approval Thresholds

| Action | Auto-Approve | Require Approval |
|--------|--------------|------------------|
| File review | ✅ Yes | - |
| Email replies | Known contacts | New contacts, bulk |
| Payments | < $50 recurring | New payees, > $100 |
| Social media | Scheduled posts | Replies, DMs |

### Security Rules

- **Never** store credentials in vault or plain text
- Use environment variables (`.env` file, add to `.gitignore`)
- Implement dry-run mode for testing
- Log all actions to `/Logs/YYYY-MM-DD.log`
- Rotate credentials monthly

### Error Handling

- **Transient errors:** Exponential backoff retry
- **Auth errors:** Alert human, pause operations
- **Logic errors:** Human review queue
- **System errors:** Watchdog auto-restart

## Key Workflows

### End-to-End File Processing Flow

1. **Upload:** File placed in `/Inbox/`
2. **Detection:** Watcher creates action file in `/Needs_Action/`
3. **Reasoning:** Qwen Code reads `/Needs_Action/`, creates `Plan.md`
4. **Approval:** Qwen Code creates approval request if needed
5. **Action:** Human approves, action executes
6. **Completion:** Files moved to `/Done/`, Dashboard updated

### Monday Morning CEO Briefing

Scheduled weekly audit generating:
- Revenue summary
- Completed tasks
- Bottlenecks identified
- Proactive suggestions (cost optimization, upcoming deadlines)

## Testing Practices

1. **Dry-run mode:** Test all actions with `DRY_RUN=true` first
2. **Sandbox accounts:** Use test accounts for external APIs
3. **Rate limiting:** Implement maximum actions per hour
4. **Audit review:** Check logs after each test run

## Available Skills

### browsing-with-playwright

Browser automation using Playwright MCP for web interactions.

**Server Management:**
```bash
# Start server
bash .qwen/skills/browsing-with-playwright/scripts/start-server.sh

# Stop server
bash .qwen/skills/browsing-with-playwright/scripts/stop-server.sh

# Verify server
python3 .qwen/skills/browsing-with-playwright/scripts/verify.py
```

See `.qwen/skills/browsing-with-playwright/SKILL.md` for full documentation.

### process-inbox

The core skill for processing inbox items. See `AI_Employee_Vault/Skills/process-inbox.md` for full documentation.

## Resources

- **Main Hackathon Doc:** `Personal AI Employee Hackathon 0_ Building Autonomous FTEs in 2026.md`
- **Qwen Code Docs:** https://github.com/anthropics/qwen-code
- **Obsidian Help:** https://help.obsidian.md
- **MCP Documentation:** https://modelcontextprotocol.io

## Tier Progression

| Tier | Requirements |
|------|--------------|
| **Bronze** | Obsidian dashboard, 1 watcher, Qwen Code reading/writing |
| **Silver** | 2+ watchers, MCP server, HITL workflow, scheduling |
| **Gold** | Full integration, Odoo ERP, multiple MCPs, persistence loop |
| **Platinum** | Cloud deployment, domain specialization, A2A upgrade |

---

*Generated for Personal AI Employee Hackathon - Bronze Tier*
*Powered by Qwen Code*

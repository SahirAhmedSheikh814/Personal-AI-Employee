# Personal AI Employee - Silver Tier

## Project Overview

This is a **Silver Tier** implementation of a "Personal AI Employee" (Digital FTE) - an autonomous agent system that manages personal and business affairs using **Qwen Code** as the reasoning engine and Obsidian as the knowledge dashboard.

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
| **Senses** | Monitor Gmail, LinkedIn, files | Python Watcher scripts |
| **Hands** | External actions | MCP Servers (Gmail, LinkedIn) |
| **Persistence** | Keep agent working until complete | Persistence loop |
| **HITL** | Human approval for sensitive actions | File-based workflow |

## Directory Structure

```
silver/
├── AI_Employee_Vault/          # Obsidian vault (open this in Obsidian)
│   ├── Inbox/                  # Upload files here for processing
│   ├── Needs_Action/           # Items requiring attention (auto-populated)
│   ├── Done/                   # Completed tasks
│   ├── Plans/                  # Generated action plans
│   ├── Pending_Approval/       # Awaiting human approval
│   ├── Approved/               # Approved actions ready to execute
│   ├── Rejected/               # Rejected actions
│   ├── Scheduled/              # Scheduled LinkedIn posts
│   ├── Social/                 # Published social media logs
│   ├── Contacts/               # Known contacts database
│   ├── Logs/                   # Audit logs
│   ├── Accounting/             # Financial records
│   ├── Briefings/              # CEO briefings
│   ├── Invoices/               # Generated invoices
│   ├── Skills/                 # Agent skills
│   │   ├── email-management.md # Email management skill
│   │   ├── linkedin-posting.md # LinkedIn posting skill
│   │   └── hitl-workflow.md    # HITL workflow skill
│   ├── Dashboard.md            # Real-time status summary
│   ├── Company_Handbook.md     # Rules of engagement
│   └── Business_Goals.md       # Objectives & metrics
├── mcp-servers/
│   ├── gmail-mcp/              # Gmail MCP server
│   │   ├── package.json
│   │   └── index.js
│   └── linkedin-mcp/           # LinkedIn MCP server
│       ├── package.json
│       └── index.js
├── scripts/
│   ├── base_watcher.py         # Base class for all watchers
│   ├── filesystem_watcher.py   # File system watcher (watches Inbox)
│   ├── gmail_watcher.py        # Gmail watcher (monitors Gmail API)
│   ├── linkedin_watcher.py     # LinkedIn watcher (monitors /Scheduled/)
│   ├── generate_linkedin_post.py # LinkedIn post generator
│   ├── mcp_client.py           # MCP server client
│   └── orchestrator.py         # Main orchestrator with HITL
├── .qwen/
│   └── skills/
│       └── browsing-with-playwright/   # Browser automation skill
├── credentials.json            # Gmail API credentials
├── skills-lock.json            # Installed skills registry
├── README.md                   # Main documentation
└── QWEN.md                     # This file
```

## Complete Usage Sequence

### Step 1: Open the Vault in Obsidian

```bash
# Open Obsidian
# File → Open Folder → Select: F:\Personal-AI-Employee\silver\AI_Employee_Vault
```

### Step 2: Install Dependencies

```bash
# Install Python dependencies for Gmail watcher
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client

# Install Node.js dependencies for MCP servers
cd mcp-servers/gmail-mcp && npm install
cd ../linkedin-mcp && npm install

# Install Playwright browser for LinkedIn
cd mcp-servers/linkedin-mcp
npx playwright install chromium
```

### Step 3: Authorize Gmail API (First Time Only)

```bash
# Run Gmail watcher - will prompt for OAuth authorization
cd F:\Personal-AI-Employee\silver
python scripts/gmail_watcher.py AI_Employee_Vault

# If token expired, delete first:
del AI_Employee_Vault\.gmail_token.json

# Follow the OAuth link in your browser
# Authorize the application
# Copy the authorization code back to the terminal
```

### Step 4: Start the Watchers

Start all watchers in separate terminal windows:

```bash
# Terminal 1: File System Watcher
cd F:\Personal-AI-Employee\silver
python scripts/filesystem_watcher.py AI_Employee_Vault
```

```bash
# Terminal 2: Gmail Watcher
cd F:\Personal-AI-Employee\silver
python scripts/gmail_watcher.py AI_Employee_Vault
```

```bash
# Terminal 3: LinkedIn Watcher
cd F:\Personal-AI-Employee\silver
python scripts/linkedin_watcher.py AI_Employee_Vault
```

**To run in background (Windows):**
```bash
start /B python scripts/filesystem_watcher.py AI_Employee_Vault
start /B python scripts/gmail_watcher.py AI_Employee_Vault
start /B python scripts/linkedin_watcher.py AI_Employee_Vault
```

### Step 5: Start the Orchestrator

The orchestrator automatically monitors `/Needs_Action/` and triggers Qwen Code.

```bash
# In a new terminal window
cd F:\Personal-AI-Employee\silver

# Start the orchestrator (runs continuously, checks every 10 seconds)
python scripts/orchestrator.py AI_Employee_Vault
```

**To run in background (Windows):**
```bash
start /B python scripts/orchestrator.py AI_Employee_Vault
```

### Step 6: Upload Files or Wait for Emails

**Option A: Upload files to Inbox**
```bash
# Copy files to the Inbox
copy document.pdf AI_Employee_Vault\Inbox\
copy notes.txt AI_Employee_Vault\Inbox\
```

**Option B: Wait for Gmail emails**
- Gmail Watcher automatically monitors your Gmail
- New unread emails create action files in /Needs_Action/

**Option C: Generate LinkedIn Posts**
```bash
# Generate a professional LinkedIn post
python scripts/generate_linkedin_post.py "Write a professional post about AI. Schedule for 5:00 PM"
```

**What happens automatically:**
1. Watcher detects the new item (file, email, or scheduled post)
2. Creates an action file in `/Needs_Action/` with metadata
3. Orchestrator detects the new action file
4. **Qwen Code is triggered automatically** with pre-written prompt
5. Files processed and moved to `/Done/`
6. Dashboard updated automatically

### Step 7: Fully Automated Processing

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

### Step 8: Review and Approve (if needed)

For sensitive actions, Qwen Code will create approval requests in `/Pending_Approval/`:

```bash
# Check what needs approval
dir AI_Employee_Vault\Pending_Approval

# To approve: Move file to /Approved/
move AI_Employee_Vault\Pending_Approval\file.md AI_Employee_Vault\Approved\

# To reject: Move file to /Rejected/
move AI_Employee_Vault\Pending_Approval\file.md AI_Employee_Vault\Rejected\
```

After approval:
- Orchestrator detects approved file
- **Email replies:** Qwen Code sends via Gmail MCP
- **LinkedIn posts:** Chromium browser opens, post publishes automatically
- Moves completed files to `/Done/`

### Step 9: Check Results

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
│ OR Gmail    │     │  & Creates   │     │  & Creates    │     │             │
│ OR LinkedIn │     │  Action File │     │  Approval     │     │             │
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
| `python scripts/gmail_watcher.py AI_Employee_Vault` | Start Gmail watcher |
| `python scripts/linkedin_watcher.py AI_Employee_Vault` | Start LinkedIn watcher |
| `python scripts/orchestrator.py AI_Employee_Vault` | Start orchestrator (auto-triggers Qwen Code) |
| `python scripts/generate_linkedin_post.py "prompt"` | Generate LinkedIn post |
| `Ctrl+C` | Stop running script |
| `start /B python ...` | Run in background (Windows) |

**Note:** Qwen Code is triggered automatically by the orchestrator. No need to run it manually!

## Development Conventions

### Human-in-the-Loop Pattern

For sensitive actions (payments, emails to new contacts, LinkedIn posts):

1. Qwen Code creates approval request in `/Pending_Approval/`
2. Human reviews and moves file to `/Approved/` or `/Rejected/`
3. Qwen Code executes approved actions using MCP servers

### Approval Thresholds

| Action | Auto-Approve | Require Approval |
|--------|--------------|------------------|
| File review | ✅ Yes | - |
| Email read | ✅ Yes | - |
| Email send | ❌ Never | All emails |
| LinkedIn posts | ❌ Never | All posts |
| Payments | < $50 recurring | New payees, > $100 |
| Social media | Pre-scheduled | Ad-hoc posts, replies |

### Security Rules

- **Never** store credentials in vault or plain text
- Use environment variables (`.env` file, add to `.gitignore`)
- Implement dry-run mode for testing
- Log all actions to `/Logs/YYYY-MM-DD.log`
- Rotate credentials monthly
- Gmail OAuth token stored in `.gmail_token.json` (vault root)
- LinkedIn session persisted in browser data folder

### Error Handling

- **Transient errors:** Exponential backoff retry
- **Auth errors:** Alert human, pause operations
- **Logic errors:** Human review queue
- **System errors:** Watchdog auto-restart
- **Expired approvals:** Auto-move to /Rejected/

## Key Workflows

### End-to-End File Processing Flow

1. **Upload:** File placed in `/Inbox/`
2. **Detection:** Watcher creates action file in `/Needs_Action/`
3. **Reasoning:** Qwen Code reads `/Needs_Action/`, creates `Plan.md`
4. **Approval:** Qwen Code creates approval request if needed (HITL)
5. **Action:** Human approves, action executes via MCP
6. **Completion:** Files moved to `/Done/`, Dashboard updated

### Email Processing Flow

1. **Gmail Watcher** monitors Gmail API for unread emails
2. **Creates action file** in `/Needs_Action/` with email content
3. **Qwen Code processes** email and determines action
4. **For replies:** Creates approval request in `/Pending_Approval/`
5. **Human approves** by moving to `/Approved/`
6. **Gmail MCP sends** email
7. **Marks email as read** in Gmail
8. **Moves to /Done/** and logs action

### LinkedIn Post Flow

1. **Generate post:** `python generate_linkedin_post.py "prompt"`
2. **Qwen generates** professional post with hashtags
3. **Saves to** `/Scheduled/` with specified time
4. **LinkedIn Watcher** monitors `/Scheduled/`
5. **At scheduled time:** Moves to `/Needs_Action/`
6. **Orchestrator** triggers Qwen Code for review
7. **Creates approval** in `/Pending_Approval/`
8. **Human approves** by moving to `/Approved/`
9. **Chromium opens**, post publishes automatically
10. **Logs post** in `/Social/`
11. **Moves to /Done/**

### Scheduled Post Flow

1. **Create scheduled post** in `/Scheduled/` with future time
2. **LinkedIn Watcher monitors** `/Scheduled/` folder
3. **When time arrives**, moves to `/Needs_Action/`
4. **Orchestrator processes** and creates approval
5. **Human approves** → Post publishes
6. **Logs and moves** to `/Done/`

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

### email-management

Email management via Gmail MCP. See `AI_Employee_Vault/Skills/email-management.md` for full documentation.

**Capabilities:**
- Read and process emails
- Send emails (with HITL approval)
- Draft replies
- Search Gmail
- Mark emails as read

### linkedin-posting

LinkedIn post management via LinkedIn MCP. See `AI_Employee_Vault/Skills/linkedin-posting.md` for full documentation.

**Capabilities:**
- Generate posts with Qwen Code
- Create post drafts
- Schedule posts
- Publish posts (with approval)
- Track published posts

### hitl-workflow

Human-in-the-Loop approval workflow. See `AI_Employee_Vault/Skills/hitl-workflow.md` for full documentation.

**Capabilities:**
- Create approval requests
- Manage approval lifecycle
- Handle expired approvals
- Audit trail logging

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

## MCP Servers

### Gmail MCP Server

**Location:** `mcp-servers/gmail-mcp/`

**Tools:**
- `send_email` - Send an email via Gmail
- `draft_email` - Create a draft email
- `search_emails` - Search Gmail
- `read_email` - Read specific email
- `mark_email_read` - Mark as read
- `send_reply` - Reply to thread

**Start:**
```bash
node mcp-servers/gmail-mcp/index.js
```

### LinkedIn MCP Server

**Location:** `mcp-servers/linkedin-mcp/`

**Tools:**
- `create_post` - Create post draft
- `publish_post` - Publish post
- `schedule_post` - Schedule for later
- `get_profile_stats` - Get stats
- `login` - Login to LinkedIn

**Start:**
```bash
node mcp-servers/linkedin-mcp/index.js
```

## Resources

- **Main Hackathon Doc:** `Personal AI Employee Hackathon 0_ Building Autonomous FTEs in 2026.md`
- **Qwen Code Docs:** https://qwenlm.github.io/qwen-code-docs/en/users/overview/
- **Obsidian Help:** https://help.obsidian.md
- **Watchdog Docs:** https://pypi.org/project/watchdog/
- **Gmail API Docs:** https://developers.google.com/gmail/api
- **MCP Documentation:** https://modelcontextprotocol.io

## Tier Progression

| Tier | Requirements | Status |
|------|--------------|--------|
| **Bronze** | Obsidian dashboard, 1 watcher, Qwen Code reading/writing | ✅ Complete |
| **Silver** | 2+ watchers, MCP servers, HITL workflow, scheduling | ✅ Current |
| **Gold** | Full integration, Odoo ERP, multiple MCPs, persistence loop | ⏳ Pending |
| **Platinum** | Cloud deployment, domain specialization, A2A upgrade | ⏳ Pending |

---

*Generated for Personal AI Employee Hackathon - Silver Tier*
*Powered by Qwen Code*

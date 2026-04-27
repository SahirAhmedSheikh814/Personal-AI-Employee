# Personal AI Employee - Gold Tier

> **Tagline:** Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.

A **Gold Tier** implementation of a "Personal AI Employee" (Digital FTE) - an autonomous agent system that manages personal and business affairs using **Gemini** as the reasoning engine and Obsidian as the knowledge dashboard.

## 🏆 Gold Tier Deliverables

- ✅ All Silver Tier requirements plus:
- ✅ **Facebook Integration:** A `facebook_watcher.py` to monitor scheduled posts and detect leads from comments/messages.
- ✅ **Odoo ERP Integration:** An `odoo-mcp` server to manage customers, invoices, and expenses.
- ✅ **`generate_facebook_post.py`** script for content creation.
- ✅ **End-to-end automated workflows** for Facebook posting and lead-to-invoice processing.
- ✅ **Full persistence loop** via the main orchestrator.
- ✅ All AI model calls migrated from Qwen to **Gemini**.

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Perception    │────▶│   Reasoning      │────▶│   Action        │
│   (Watchers)    │     │    (Gemini)      │     │   (MCP Servers) │
└─────────────────┘     └──────────────────┘     └─────────────────┘
        │                       │                        │
        │                       ▼                        │
        │              ┌──────────────────┐              │
        │              │   Obsidian Vault │              │
        │              │   (Memory/GUI)   │              │
        │              └──────────────────┘              │
        │                                                │
        └────────────────────────────────────────────────┘
                         HITL Workflow
```

## 📁 Project Structure

```
gold/
├── AI_Employee_Vault/          # Obsidian vault
│   ├── Inbox/                  # Upload files here for processing
│   ├── Needs_Action/           # Items requiring attention (auto-populated)
│   ├── Done/                   # Completed tasks
│   ├── Plans/                  # Generated action plans
│   ├── Pending_Approval/       # Awaiting human approval
│   ├── Approved/               # Approved actions ready to execute
│   ├── Rejected/               # Rejected actions
│   ├── Scheduled/              # Scheduled LinkedIn & Facebook posts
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
│   ├── Dashboard.md            # Real-time status
│   ├── Company_Handbook.md     # Rules of engagement
│   └── Business_Goals.md       # Objectives & metrics
├── mcp-servers/
│   ├── gmail-mcp/              # Gmail MCP server
│   ├── linkedin-mcp/           # LinkedIn MCP server
│   ├── facebook-mcp/           # (Gold) Facebook MCP server
│   └── odoo-mcp/               # (Gold) Odoo ERP MCP server
├── odoo/                       # (Gold) Odoo Docker-Compose
│   ├── docker-compose.yml
│   └── odoo.conf
├── scripts/
│   ├── base_watcher.py         # Base class for watchers
│   ├── filesystem_watcher.py   # File system watcher (watches Inbox)
│   ├── gmail_watcher.py        # Gmail watcher (monitors Gmail API)
│   ├── linkedin_watcher.py     # LinkedIn watcher (monitors /Scheduled/)
│   ├── facebook_watcher.py     # (Gold) Facebook watcher
│   ├── generate_linkedin_post.py # LinkedIn post generator
│   ├── generate_facebook_post.py # (Gold) Facebook post generator
│   ├── mcp_client.py           # MCP server client
│   └── orchestrator.py         # Main orchestrator with HITL
├── .Gemini/
│   └── skills/
│       └── browsing-with-playwright/   # Browser automation skill
├── credentials.json            # Gmail API credentials
├── skills-lock.json            # Installed skills registry
└── README.md                   # This file
```

## 🚀 Complete Usage Sequence

### Step 1: Open the Vault in Obsidian

```bash
# Open Obsidian
# File → Open Folder → Select: F:\Personal-AI-Employee\gold\AI_Employee_Vault
```

### Step 2: Install Dependencies

```bash
# Install Python dependencies for Gmail watcher
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client

# Install Node.js dependencies for MCP servers
npm install -w mcp-servers/gmail-mcp
npm install -w mcp-servers/linkedin-mcp
npm install -w mcp-servers/facebook-mcp
npm install -w mcp-servers/odoo-mcp

# Install Playwright browser for LinkedIn
cd mcp-servers/linkedin-mcp
npx playwright install chromium
cd ../..

# Start Odoo ERP
cd odoo
docker-compose up -d
cd ..
```

### Step 3: Authorize Gmail API

```bash
# First run of Gmail watcher will require OAuth authorization
cd F:\Personal-AI-Employee\gold

# If token is expired, delete old token first
del AI_Employee_Vault\.gmail_token.json

# Run Gmail watcher (will prompt for OAuth)
python scripts/gmail_watcher.py AI_Employee_Vault

# Follow the OAuth link in your browser
# Authorize the application
# Copy the authorization code back to the terminal
```

### Step 4: Start the Watchers

Start watchers in separate terminal windows:

```bash
# Terminal 1: File System Watcher
cd F:\Personal-AI-Employee\gold
python scripts/filesystem_watcher.py AI_Employee_Vault
```

```bash
# Terminal 2: Gmail Watcher
cd F:\Personal-AI-Employee\gold
python scripts/gmail_watcher.py AI_Employee_Vault
```

```bash
# Terminal 3: LinkedIn Watcher
cd F:\Personal-AI-Employee\gold
python scripts/linkedin_watcher.py AI_Employee_Vault
```

```bash
# Terminal 4: Facebook Watcher (Gold Tier)
cd F:\Personal-AI-Employee\gold
python scripts/facebook_watcher.py AI_Employee_Vault
```

**To run in background (Windows):**
```bash
start /B python scripts/filesystem_watcher.py AI_Employee_Vault
start /B python scripts/gmail_watcher.py AI_Employee_Vault
start /B python scripts/linkedin_watcher.py AI_Employee_Vault
start /B python scripts/facebook_watcher.py AI_Employee_Vault
```

### Step 5: Start the Orchestrator

```bash
# In a new terminal window
cd F:\Personal-AI-Employee\gold

# Start the orchestrator (runs continuously, checks every 10 seconds)
python scripts/orchestrator.py AI_Employee_Vault
```

**To run in background (Windows):**
```bash
start /B python scripts/orchestrator.py AI_Employee_Vault
```

### Step 6: Upload Files or Wait for Gmail

**Option A: Upload files to Inbox**
```bash
# Copy files to the Inbox
copy document.pdf AI_Employee_Vault\Inbox\
```

**Option B: Wait for Gmail emails**
- Gmail Watcher automatically monitors your Gmail
- New unread emails create action files in /Needs_Action/

**What happens automatically:**
1. ⚡ Watcher detects the new item (file or email)
2. 📝 Creates an action file in `/Needs_Action/` with metadata
3. 🔔 Orchestrator detects the new action file
4. 🤖 Gemini processes the file automatically

### Step 7: Generate LinkedIn Posts (Optional)

```bash
# Generate a professional LinkedIn post
cd F:\Personal-AI-Employee\gold
python scripts/generate_linkedin_post.py "Write a professional post about AI automation. Schedule for 5:00 PM"
```

### Step 8: Generate Facebook Posts (Gold Tier)
```bash
# Generate a professional Facebook post
cd F:\Personal-AI-Employee\gold
python scripts/generate_facebook_post.py "Write an engaging post about our new service. Schedule for 6:00 PM"
```

**What happens:**
1. Gemini Code generates a professional post
2. Saves to `/Scheduled/` with specified time
3. LinkedIn Watcher will detect at scheduled time
4. Moves to `/Needs_Action/` automatically

### Step 8: Fully Automated Gemini Code Processing

**Everything is now fully automated!** No manual intervention required.

When the orchestrator detects files in `/Needs_Action/`, it automatically:

```
============================================================
🤖 AUTO-PROCESSING WITH GEMINI (FULL PERMISSIONS)
============================================================

📁 Files: 1
   - FILE_abc123_document.md

🤖 Running Gemini with FULL PERMISSIONS...
✅ Gemini Code completed processing
✅ Moved to Done: FILE_abc123_document.md (Gemini processed)
✅ Dashboard updated successfully
```

**You do NOT need to:**
- ❌ Copy/paste prompts manually
- ❌ Run Gemini Code separately
- ❌ Move files manually
- ❌ Update Dashboard manually

### Step 9: Approve Sensitive Actions (HITL)

For sensitive actions, Gemini creates approval requests:

**For Email Replies (Unknown Contacts):**
```bash
# Check what needs approval
dir AI_Employee_Vault\Pending_Approval

# To approve: Move file to /Approved/
move AI_Employee_Vault\Pending_Approval\EMAIL_REPLY_*.md AI_Employee_Vault\Approved\

# To reject: Move file to /Rejected/
move AI_Employee_Vault\Pending_Approval\EMAIL_REPLY_*.md AI_Employee_Vault\Rejected\
```

**For LinkedIn Posts:**
```bash
# Check what needs approval
dir AI_Employee_Vault\Pending_Approval

# To approve: Move file to /Approved/
move AI_Employee_Vault\Pending_Approval\LINKEDIN_APPROVAL_*.md AI_Employee_Vault\Approved\

# To reject: Move file to /Rejected/
move AI_Employee_Vault\Pending_Approval\LINKEDIN_APPROVAL_*.md AI_Employee_Vault\Rejected\
```

**After you approve:**
- Orchestrator detects the approved file
- **Email:** Gemini Code sends reply via Gmail MCP
- **LinkedIn:** Chromium browser opens, post publishes automatically
- Moves completed files to `/Done/`

### Step 10: Check Results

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
│ OR          │
│ Gmail Email │
│ OR          │
│ LinkedIn    │
│ OR Facebook │
│ OR Odoo     │
│ Scheduled   │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│  WATCHERS (Perception Layer)                                    │
│  ┌─────────────────┐ ┌──────────────┐ ┌──────────────────┐     │
│  │ File Watcher    │ │ Gmail Watcher│ │ LinkedIn Watcher │     │
│  │ (Inbox folder)  │ │ (Gmail API)  │ │ (/Scheduled/)    │     │
│  └────────┬────────┘ └──────┬───────┘ └────────┬─────────┘     │
│  ┌────────────────────┐                                         │
│  │ Facebook Watcher   │ (Gold)                                  │
│  │ (/Scheduled/, etc) │                                         │
│  └────────────────────┘                                         │
└───────────┼─────────────────┼──────────────────┼────────────────┘
            │                 │                  │
            └─────────────────┴──────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │ Creates action  │
                    │ file in         │
                    │ /Needs_Action/  │
                    └────────┬────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  ORCHESTRATOR                                                   │
│  - Detects new action file in /Needs_Action/                    │
│  - Triggers Gemini with processing prompt                       │
│  - Updates Dashboard.md                                         │
│  - Checks /Approved/ for approved actions                       │
│  - Checks for expired approvals                                 │
└──────┬──────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────────────┐
│  GEMINI (Reasoning Layer)                                       │
│  1. Read → Analyzes action file                                 │
│  2. Plan → Creates plan in /Plans/ (if complex)                 │
│  3. Execute → Performs actions                                  │
│  4. Approve? → For sensitive actions, create approval request   │
└──────┬──────────────────────────────────────────────────────────┘
       │
       ├──────────────────┬──────────────────────┐
       │                  │                      │
       ▼                  ▼                      ▼
┌─────────────┐   ┌─────────────────┐   ┌─────────────┐
│ Simple Task │   │ Needs Approval  │   │ Scheduled   │
│             │   │ (HITL)          │   │             │
│ Move to     │   │ Create file in  │   │ Wait for    │
│ /Done/      │   │ /Pending_       │   │ scheduled   │
│ Update      │   │ Approval/       │   │ time        │
│ Dashboard   │   │                 │   │             │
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
       │            │ Gemini      │             │
       │            │ executes    │             │
       │            │ using MCP   │             │
       │            │ servers:    │             │
       │            │ - Gmail     │             │
       │            │ - LinkedIn  │             │
       │            │ - Facebook  │             │
       │            │ - Odoo      │             │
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
                    │ Log action  │
                    └─────────────┘
```

## 🔧 Commands Reference

| Command | Purpose |
|---------|---------|
| `python scripts/filesystem_watcher.py AI_Employee_Vault` | Start file watcher |
| `python scripts/gmail_watcher.py AI_Employee_Vault` | Start Gmail watcher |
| `python scripts/linkedin_watcher.py AI_Employee_Vault` | Start LinkedIn watcher |
| `python scripts/facebook_watcher.py AI_Employee_Vault` | **(Gold)** Start Facebook watcher |
| `python scripts/orchestrator.py AI_Employee_Vault` | Start orchestrator (auto-triggers Gemini) |
| `python scripts/generate_linkedin_post.py "prompt"` | Generate LinkedIn post with prompt |
| `python scripts/generate_facebook_post.py "prompt"`| **(Gold)** Generate Facebook post |
| `cd odoo && docker-compose up -d` | **(Gold)** Start Odoo ERP system |
| `Ctrl+C` | Stop running script |
| `start /B python ...` | Run in background (Windows) |

**Note:** Gemini is triggered automatically by the orchestrator. No need to run it manually!

## 🛠️ MCP Servers

### Gmail MCP Server

Located in `mcp-servers/gmail-mcp/`

**Tools:**
- `send_email` - Send an email via Gmail
- `draft_email` - Create a draft email (for HITL)
- `search_emails` - Search Gmail using queries
- `read_email` - Read a specific email by ID
- `mark_email_read` - Mark an email as read
- `send_reply` - Reply to an email thread

**Start the server:**
```bash
node mcp-servers/gmail-mcp/index.js
```

### LinkedIn MCP Server

Located in `mcp-servers/linkedin-mcp/`

**Tools:**
- `create_post` - Create a LinkedIn post draft
- `publish_post` - Publish a post to LinkedIn
- `schedule_post` - Schedule a post for future
- `get_profile_stats` - Get LinkedIn profile statistics
- `login` - Login to LinkedIn (first-time setup)

**Start the server:**
```bash
node mcp-servers/linkedin-mcp/index.js
```

### Facebook MCP Server (Gold Tier)

Located in `mcp-servers/facebook-mcp/`

**Tools:**
- `publish_post` - Publish post via Graph API
- `monitor_comments` - Monitor recent comments for leads
- `detect_leads` - Analyze comments for leads

**Start the server:**
```bash
node mcp-servers/facebook-mcp/index.js
```

### Odoo MCP Server (Gold Tier)

Located in `mcp-servers/odoo-mcp/`

**Tools:**
- `create_invoice` - Create draft invoice (requires approval)
- `post_invoice` - Create and post invoice in Odoo
- `create_customer` - Create new customer

**Start the server:**
```bash
node mcp-servers/odoo-mcp/index.js
```

## 🔐 Security

### Best Practices

- **Never store credentials** in the vault
- Use **environment variables** for API keys
- Enable **Human-in-the-Loop** for sensitive actions
- **Review logs** regularly in `Logs/`
- Rotate credentials monthly

### Approval Thresholds

| Action | Auto-Approve | Requires Approval |
|--------|--------------|-------------------|
| File review | ✅ Yes | - |
| Email read | ✅ Yes | - |
| Email send | ❌ Never | All emails |
| LinkedIn post | ❌ Never | All posts |
| Payments | < $50 recurring | > $100, new payees |

## 🐛 Troubleshooting

### Watcher not detecting files/emails

```bash
# Check if watcher is running
# Look for output in the terminal

# Verify Inbox folder
dir AI_Employee_Vault\Inbox

# Check Gmail authorization
python scripts/gmail_watcher.py AI_Employee_Vault
```

### Gmail OAuth failed

```bash
# Delete existing token
del AI_Employee_Vault\.gmail_token.json

# Re-run Gmail watcher
python scripts/gmail_watcher.py AI_Employee_Vault

# Follow OAuth link in browser
```

### LinkedIn session expired

```bash
# Clear browser data
rmdir /s /q mcp-servers\linkedin-mcp\browser-data

# Re-login via LinkedIn MCP
# Human must login via browser first time
```

### Orchestrator not triggering Gemini

```bash
# Check if orchestrator is running
# Look for "AUTO-PROCESSING WITH QWEN CODE" message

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

### LinkedIn post not publishing

```bash
# Check if LinkedIn Watcher is running
# Verify browser data folder exists
# Check logs for authentication errors
type AI_Employee_Vault\Logs\*.log | findstr LinkedIn
```

## 📚 Resources

- **Main Hackathon Doc:** `Personal AI Employee Hackathon 0_ Building Autonomous FTEs in 2026.md`
- **Qwen Code Docs:** https://qwenlm.github.io/qwen-code-docs/en/users/overview/
- **Gemini Docs:** https://geminicli.com/docs/
- **Obsidian Help:** https://help.obsidian.md
- **Watchdog Docs:** https://pypi.org/project/watchdog/
- **Gmail API Docs:** https://developers.google.com/gmail/api
- **Facebook Graph API:** https://developers.facebook.com/docs/graph-api
- **Odoo Documentation:** https://www.odoo.com/documentation
- **Docker Compose:** https://docs.docker.com/compose/
- **LinkedIn:** https://www.linkedin.com
- **MCP Documentation:** https://modelcontextprotocol.io

## 📄 License

This project is part of the Personal AI Employee Hackathon. Share and customize freely.

---

*AI Employee v3.0 (Gold Tier) - Built for the Personal AI Employee Hackathon 2026*
*Powered by Gemini*

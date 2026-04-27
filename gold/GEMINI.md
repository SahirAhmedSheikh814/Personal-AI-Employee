# Personal AI Employee - Gold Tier

## Project Overview

This is a **Gold Tier** implementation of a "Personal AI Employee" (Digital FTE) - an autonomous agent system that manages personal and business affairs using **Gemini** as the reasoning engine and Obsidian as the knowledge dashboard.

**Tagline:** *Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.*

### Core Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Perception    │────▶│   Reasoning      │────▶│   Action        │
│   (Watchers)    │     │    (Gemini)      │     │   (MCP Servers) │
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
| **Brain** | Reasoning engine | Gemini |
| **Memory/GUI** | Dashboard & knowledge base | Obsidian (Markdown) |
| **Senses** | Monitor Gmail, LinkedIn, Facebook, files | Python Watcher scripts |
| **Hands** | External actions | MCP Servers (Gmail, LinkedIn, Facebook, Odoo) |
| **Persistence** | Keep agent working until complete | Persistence loop |
| **HITL** | Human approval for sensitive actions | File-based workflow |
| **ERP** | Business operations | Odoo (Docker Compose) |

## Directory Structure

```
gold/
├── .env
├── .env.template
├── .gitignore
├── AI_Employee_Vault/          # Obsidian vault (open this in Obsidian)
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
│   │   ├── facebook-management.md # Facebook management skill (Gold)
│   │   ├── odoo-integration.md # Odoo ERP integration (Gold)
│   │   └── hitl-workflow.md    # HITL workflow skill
│   ├── Dashboard.md            # Real-time status summary
│   ├── Company_Handbook.md     # Rules of engagement
│   └── Business_Goals.md       # Objectives & metrics
├── mcp-servers/
│   ├── gmail-mcp/              # Gmail MCP server
│   ├── linkedin-mcp/           # LinkedIn MCP server
│   ├── facebook-mcp/           # Facebook MCP server (Gold Tier)
│   └── odoo-mcp/               # Odoo ERP MCP server (Gold Tier)
├── odoo/                       # Odoo Docker Compose (Gold Tier)
│   ├── docker-compose.yml
│   └── odoo.conf
├── scripts/
│   ├── base_watcher.py         # Base class for all watchers
│   ├── filesystem_watcher.py   # File system watcher (watches Inbox)
│   ├── gmail_watcher.py        # Gmail watcher (monitors Gmail API)
│   ├── linkedin_watcher.py     # LinkedIn watcher (monitors /Scheduled/)
│   ├── facebook_watcher.py     # Facebook watcher (Gold Tier)
│   ├── generate_linkedin_post.py # LinkedIn post generator
│   ├── generate_facebook_post.py # Facebook post generator (Gold)
│   ├── mcp_client.py           # MCP server client
│   └── orchestrator.py         # Main orchestrator with HITL
├── .Gemini/
│   └── skills/
│       └── browsing-with-playwright/   # Browser automation skill
├── credentials.json            # Gmail API credentials
├── skills-lock.json            # Installed skills registry
├── README.md                   # Main documentation
└── GEMINI.md                   # This file
```

## Complete Usage Sequence

### Step 1: Open the Vault in Obsidian

```bash
# Open Obsidian
# File → Open Folder → Select: F:\Personal-AI-Employee\gold\AI_Employee_Vault
```

### Step 2: Install Dependencies

```bash
# Install Python dependencies for Gmail watcher
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client python-dotenv requests

# Install Node.js dependencies for MCP servers
npm install -w mcp-servers/gmail-mcp
npm install -w mcp-servers/linkedin-mcp
npm install -w mcp-servers/facebook-mcp
npm install -w mcp-servers/odoo-mcp

# Install Playwright browser for LinkedIn
npx playwright install --with-deps chromium

# Start Odoo via Docker Compose
cd odoo
docker-compose up -d
```

### Step 3: Authorize Gmail API (First Time Only)

```bash
# Run Gmail watcher - will prompt for OAuth authorization
cd F:\Personal-AI-Employee\gold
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

The orchestrator automatically monitors `/Needs_Action/` and triggers Gemini.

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

### Step 6: Upload Files or Wait for Emails

**Option A: Upload files to Inbox**
```bash
# Copy files to the Inbox
copy document.pdf AI_Employee_Vault\Inbox
copy notes.txt AI_Employee_Vault\Inbox
```

**Option B: Wait for Gmail emails**
- Gmail Watcher automatically monitors your Gmail
- New unread emails create action files in /Needs_Action/

**Option C: Generate LinkedIn Posts**
```bash
# Generate a professional LinkedIn post
python scripts/generate_linkedin_post.py "Write a professional post about AI. Schedule for 5:00 PM"
```

**Option D: Generate Facebook Posts (Gold Tier)**
```bash
# Generate a professional Facebook post
python scripts/generate_facebook_post.py "Write an engaging post about our new service. Schedule for 6:00 PM"
```

**Option E: Start Odoo ERP (Gold Tier)**
```bash
# Access Odoo web interface
# URL: http://localhost:8069
# Username: admin
# Password: admin
```

**What happens automatically:**
1. Watcher detects the new item (file, email, or scheduled post)
2. Creates an action file in `/Needs_Action/` with metadata
3. Orchestrator detects the new action file
4. **Gemini is triggered automatically** with pre-written prompt
5. Files processed and moved to `/Done/`
6. Dashboard updated automatically

### Step 7: Fully Automated Processing

**No manual steps required!** The orchestrator automatically:

- Sends pre-written prompt to Gemini
- Gemini processes files with full permissions
- Moves completed files to `/Done/`
- Updates `Dashboard.md` automatically

**You do NOT need to:**
- ❌ Run Gemini manually
- ❌ Copy/paste prompts
- ❌ Move files manually
- ❌ Update Dashboard manually

### Step 8: Review and Approve (if needed)

For sensitive actions, Gemini will create approval requests in `/Pending_Approval/`:

```bash
# Check what needs approval
dir AI_Employee_Vault\Pending_Approval

# To approve: Move file to /Approved/
move AI_Employee_Vault\Pending_Approval\file.md AI_Employee_Vault\Approved

# To reject: Move file to /Rejected/
move AI_Employee_Vault\Pending_Approval\file.md AI_Employee_Vault\Rejected
```

After approval:
- Orchestrator detects approved file
- **Email replies:** Gemini sends via Gmail MCP
- **LinkedIn posts:** Chromium browser opens, post publishes automatically
- **Facebook posts:** Facebook MCP publishes via Graph API
- **Invoices:** Odoo MCP creates invoice in ERP system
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
│  Upload to  │────▶│   Watcher    │────▶│    Gemini     │────▶│   Complete  │
│   /Inbox/   │     │  Detects     │     │  Processes    │     │   /Done/    │
│ OR Gmail    │     │  & Creates   │     │  & Creates    │     │             │
│ OR LinkedIn │     │  Action File │     │  Approval     │     │             │
│ OR Facebook │     │              │     │               │     │             │
│ OR Odoo     │     │              │     │               │     │             │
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
| `python scripts/facebook_watcher.py AI_Employee_Vault` | Start Facebook watcher (Gold) |
| `python scripts/orchestrator.py AI_Employee_Vault` | Start orchestrator (auto-triggers Gemini) |
| `python scripts/generate_linkedin_post.py "prompt"` | Generate LinkedIn post |
| `python scripts/generate_facebook_post.py "prompt"` | Generate Facebook post (Gold) |
| `cd odoo && docker-compose up -d` | Start Odoo ERP (Gold) |
| `Ctrl+C` | Stop running script |
| `start /B python ...` | Run in background (Windows) |

**Note:** Gemini is triggered automatically by the orchestrator. No need to run it manually!

## Development Conventions

### Human-in-the-Loop Pattern

For sensitive actions (payments, emails to new contacts, LinkedIn posts):

1. Gemini creates approval request in `/Pending_Approval/`
2. Human reviews and moves file to `/Approved/` or `/Rejected/`
3. Gemini executes approved actions using MCP servers

### Approval Thresholds

| Action | Auto-Approve | Require Approval |
|--------|--------------|------------------|
| File review | ✅ Yes | - |
| Email read | ✅ Yes | - |
| Email send | ❌ Never | All emails |
| LinkedIn posts | ❌ Never | All posts |
| Facebook posts | ❌ Never | All posts |
| Facebook lead follow-up | ❌ Never | All leads |
| Invoice creation (Odoo) | ❌ Never | All invoices |
| Expense creation (Odoo) | ❌ Never | All expenses |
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
- Facebook access token stored in `.env` only
- Odoo credentials stored in `.env` only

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
3. **Reasoning:** Gemini reads `/Needs_Action/`, creates `Plan.md`
4. **Approval:** Gemini creates approval request if needed (HITL)
5. **Action:** Human approves, action executes via MCP
6. **Completion:** Files moved to `/Done/`, Dashboard updated

### Email Processing Flow

1. **Gmail Watcher** monitors Gmail API for unread emails
2. **Creates action file** in `/Needs_Action/` with email content
3. **Gemini processes** email and determines action
4. **For replies:** Creates approval request in `/Pending_Approval/`
5. **Human approves** by moving to `/Approved/`
6. **Gmail MCP sends** email
7. **Marks email as read** in Gmail
8. **Moves to /Done/** and logs action

### LinkedIn Post Flow

1. **Generate post:** `python generate_linkedin_post.py "prompt"`
2. **Gemini generates** professional post with hashtags
3. **Saves to** `/Scheduled/` with specified time
4. **LinkedIn Watcher** monitors `/Scheduled/`
5. **At scheduled time:** Moves to `/Needs_Action/`
6. **Orchestrator** triggers Gemini for review
7. **Creates approval** in `/Pending_Approval/`
8. **Human approves** by moving to `/Approved/`
9. **Chromium opens**, post publishes automatically
10. **Logs post** in `/Social/`
11. **Moves to /Done/**

### Facebook Post Flow (Gold Tier)

1. **Generate post:** `python generate_facebook_post.py "prompt"`
2. **Gemini generates** professional Facebook post with hashtags
3. **Saves to** `/Scheduled/` with specified time
4. **Facebook Watcher** monitors `/Scheduled/`
5. **At scheduled time:** Moves to `/Needs_Action/`
6. **Orchestrator** triggers Gemini for review
7. **Creates approval** in `/Pending_Approval/`
8. **Human approves** by moving to `/Approved/`
9. **Facebook MCP** publishes via Graph API
10. **Logs post** in `/Social/`
11. **Moves to /Done/**

### Facebook Lead Detection & Invoicing (Gold Tier)

1. **Facebook Watcher** monitors comments/messages
2. **Detects lead keywords** (e.g., "pricing", "interested", "buy")
3. **Creates lead action** in `/Needs_Action/`
4. **Orchestrator** processes lead
5. **Creates invoice request** in `/Invoices/`
6. **Human approves** invoice by moving to `/Approved/`
7. **Odoo MCP** creates customer (if new) and posts invoice
8. **Invoice logged** and moved to `/Done/`

### Odoo ERP Integration (Gold Tier)

1. **Start Odoo:** `cd odoo && docker-compose up -d`
2. **Access web interface:** http://localhost:8069 (admin/admin)
3. **Odoo MCP** provides tools:
   - `create_invoice` - Create draft invoice (requires approval)
   - `post_invoice` - Create and post invoice in Odoo
   - `create_customer` - Create new customer
   - `search_customers` - Search for customers
   - `get_accounting_summary` - Get accounting data
   - `create_expense` - Create draft expense (requires approval)
   - `generate_report` - Generate business reports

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
- Generate posts with Gemini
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
bash .Gemini/skills/browsing-with-playwright/scripts/start-server.sh

# Stop server
bash .Gemini/skills/browsing-with-playwright/scripts/stop-server.sh

# Verify server
python3 .Gemini/skills/browsing-with-playwright/scripts/verify.py
```

See `.Gemini/skills/browsing-with-playwright/SKILL.md` for full documentation.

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

### Facebook MCP Server (Gold Tier)

**Location:** `mcp-servers/facebook-mcp/`

**Tools:**
- `create_post` - Create Facebook post draft
- `publish_post` - Publish post via Graph API
- `schedule_post` - Schedule for later
- `get_page_stats` - Get page statistics
- `monitor_comments` - Monitor recent comments
- `monitor_messages` - Monitor recent messages
- `detect_leads` - Analyze comments for leads

**Start:**
```bash
node mcp-servers/facebook-mcp/index.js
```

**Configuration (.env):**
```env
FACEBOOK_ACCESS_TOKEN=your_page_access_token
FACEBOOK_APP_ID=your_app_id
FACEBOOK_APP_SECRET=your_app_secret
FACEBOOK_PAGE_ID=your_page_id
FACEBOOK_API_VERSION=v19.0
```

### Odoo MCP Server (Gold Tier)

**Location:** `mcp-servers/odoo-mcp/`

**Tools:**
- `create_invoice` - Create draft invoice (requires approval)
- `post_invoice` - Create and post invoice in Odoo
- `create_customer` - Create new customer
- `search_customers` - Search for customers
- `get_accounting_summary` - Get accounting data
- `create_expense` - Create draft expense (requires approval)
- `generate_report` - Generate business reports

**Start:**
```bash
node mcp-servers/odoo-mcp/index.js
```

**Configuration (.env):**
```env
ODOO_URL=http://localhost:8069
ODOO_DB=odoo
ODOO_USERNAME=admin
ODOO_PASSWORD=admin
```

**Docker Compose:**
```bash
cd odoo
docker-compose up -d
```

## Resources

- **Main Hackathon Doc:** `Personal AI Employee Hackathon 0_ Building Autonomous FTEs in 2026.md`
- **Qwen Code Docs:** https://qwenlm.github.io/qwen-code-docs/en/users/overview/
- **Gemini Docs:** https://geminicli.com/docs/
- **Obsidian Help:** https://help.obsidian.md
- **Watchdog Docs:** https://pypi.org/project/watchdog/
- **Gmail API Docs:** https://developers.google.com/gmail/api
- **Facebook Graph API:** https://developers.facebook.com/docs/graph-api
- **Odoo Documentation:** https://www.odoo.com/documentation
- **Docker Compose:** https://docs.docker.com/compose/
- **MCP Documentation:** https://modelcontextprotocol.io

## Tier Progression

| Tier | Requirements | Status |
|------|--------------|--------|
| **Bronze** | Obsidian dashboard, 1 watcher, Gemini reading/writing | ✅ Complete |
| **Silver** | 2+ watchers, MCP servers, HITL workflow, scheduling | ✅ Complete |
| **Gold** | Full integration, Odoo ERP, multiple MCPs, persistence loop | ✅ Complete |
| **Platinum** | Cloud deployment, domain specialization, A2A upgrade | ⏳ Pending |

---

*Generated for Personal AI Employee Hackathon - Gold Tier*
*Powered by Gemini*

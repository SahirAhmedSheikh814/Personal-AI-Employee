# Facebook Management Skill

Manage Facebook page posts, monitor comments and messages, detect leads, and publish content via Facebook Graph API.

**Tier:** Gold
**Version:** 1.0
**Last Updated:** 2026-04-14

---

## Overview

This skill enables the AI Employee to manage Facebook business page operations using the Facebook Graph API. All posts require human approval before publishing (mirrors LinkedIn policy).

---

## Capabilities

### 1. Post Generation
- Generate professional Facebook posts using Qwen Code
- Schedule posts for future publishing
- Include hashtags, links, and images
- Save to `/Scheduled/` folder

### 2. Post Publishing
- Publish posts via Facebook Graph API MCP server
- All posts require HITL approval
- Log published posts to `/Social/` folder
- Move completed posts to `/Done/`

### 3. Comment Monitoring
- Monitor recent comments on Facebook posts
- Detect leads using keyword analysis
- Create action files for lead follow-up
- Generate invoices for sales leads via Odoo

### 4. Message Monitoring
- Monitor Facebook Messenger conversations
- Identify potential business inquiries
- Create approval requests for responses

---

## Usage

### Generate a Facebook Post

```bash
python scripts/generate_facebook_post.py "Write a post about our new AI automation service. Schedule for 9/3/2026 5:15 AM"
```

**What happens:**
1. Qwen Code generates a professional Facebook post
2. Post saved to `/Scheduled/FACEBOOK_SCHEDULED_*.md`
3. Facebook Watcher detects the scheduled post
4. At scheduled time, moves to `/Needs_Action/`
5. Orchestrator creates approval request in `/Pending_Approval/`
6. Human approves by moving to `/Approved/`
7. Facebook MCP publishes post via Graph API
8. Post logged to `/Social/` and moved to `/Done/`

### Start Facebook Watcher

```bash
python scripts/facebook_watcher.py AI_Employee_Vault
```

**What it does:**
- Monitors `/Scheduled/` for scheduled posts
- Publishes posts at scheduled time (after approval)
- Monitors Facebook comments for leads
- Monitors Facebook messages
- Creates action files in `/Needs_Action/`
- Logs all actions to `/Logs/`

### Run Facebook MCP Server

```bash
cd mcp-servers/facebook-mcp
npm install
npm start
```

**Available Tools:**
- `create_post` - Create a Facebook post draft
- `publish_post` - Publish a post via Graph API
- `schedule_post` - Schedule a post for future
- `get_page_stats` - Get page statistics
- `monitor_comments` - Monitor recent comments
- `monitor_messages` - Monitor recent messages
- `detect_leads` - Analyze comments for leads

---

## Configuration

### Facebook Graph API Setup

1. **Create Facebook App:**
   - Go to https://developers.facebook.com/
   - Create a new app
   - Add "Facebook Login" product
   - Configure OAuth redirect

2. **Get Access Token:**
   - Generate Page Access Token with:
     - `pages_manage_posts` permission
     - `pages_read_engagement` permission
     - `pages_manage_engagement` permission
     - `pages_messaging` permission (for Messenger)

3. **Configure .env file:**

```env
FACEBOOK_ACCESS_TOKEN=your_page_access_token
FACEBOOK_APP_ID=your_app_id
FACEBOOK_APP_SECRET=your_app_secret
FACEBOOK_PAGE_ID=your_page_id
FACEBOOK_API_VERSION=v19.0
```

4. **Test the integration:**

```bash
python scripts/facebook_watcher.py AI_Employee_Vault
```

---

## Approval Workflow

### Facebook Posts
- **ALL posts require approval** (mirrors LinkedIn policy)
- No auto-publishing
- Approval request created in `/Pending_Approval/`
- Human moves to `/Approved/` to publish
- Human moves to `/Rejected/` to discard

### Comments and Messages
- Auto-monitor for leads (no approval needed)
- Lead follow-up actions require approval
- Invoice generation requires approval

---

## Lead Detection

### Keywords Monitored
- interested
- pricing, price, cost
- contact
- buy, purchase
- service
- help
- how, more info
- tell me more
- quote
- invoice

### Lead Workflow
1. Facebook Watcher detects keyword in comment/message
2. Creates action file in `/Needs_Action/`
3. Orchestrator processes lead
4. If invoice requested, creates invoice via Odoo MCP
5. Creates approval request for follow-up
6. Human approves action
7. Executes approved action

---

## File Structure

```
AI_Employee_Vault/
├── Scheduled/
│   └── FACEBOOK_SCHEDULED_*.md    # Scheduled posts
├── Needs_Action/
│   ├── FACEBOOK_POST_*.md         # Posts ready for review
│   └── FACEBOOK_LEAD_*.md         # Detected leads
├── Pending_Approval/
│   ├── FACEBOOK_APPROVAL_*.md     # Post approval requests
│   └── FACEBOOK_LEAD_APPROVAL_*.md # Lead follow-up approvals
├── Approved/
│   └── FACEBOOK_*.md              # Approved actions
├── Social/
│   └── FACEBOOK_PUBLISHED_*.md    # Published post logs
├── Invoices/
│   └── FACEBOOK_LEAD_INVOICE_*.md # Lead-generated invoices
└── Logs/
    ├── facebook_published.json    # Published posts log
    ├── facebook_interactions.json # Processed comments/messages
    └── facebook_actions.jsonl     # Action audit log
```

---

## Error Handling

### Graph API Errors
- **Rate Limiting:** Exponential backoff, max 3 retries
- **Authentication Failed:** Pause operations, alert human
- **Invalid Token:** Stop operations, request re-authorization
- **Post Publishing Failed:** Keep file in `/Approved/` for retry

### MCP Server Errors
- Log error details
- Create approval request for manual action
- Continue processing other tasks

---

## Best Practices

### Post Content
- Keep posts professional and engaging
- Use 3-5 relevant hashtags
- Include clear call-to-action
- Post during optimal times (Tue-Thu, 1-3 PM)
- Avoid controversial topics

### Lead Management
- Respond to leads within 24 hours
- Personalize follow-up messages
- Track lead conversion rates
- Generate invoices promptly

### Security
- Never store access tokens in vault
- Rotate access tokens monthly
- Monitor for unauthorized access
- Log all Facebook actions

---

## Troubleshooting

### Post Not Publishing
1. Check Facebook access token validity
2. Verify page permissions
3. Check MCP server logs
4. Retry by re-approving the post

### Comments Not Monitored
1. Verify `pages_read_engagement` permission
2. Check Facebook API rate limits
3. Review watcher logs for errors
4. Restart Facebook Watcher

### Leads Not Detected
1. Review lead keywords in code
2. Check comment monitoring logs
3. Verify Graph API access
4. Test with known keyword

---

*This skill is part of the Gold Tier implementation for Personal AI Employee.*
*Powered by Qwen Code and Facebook Graph API*

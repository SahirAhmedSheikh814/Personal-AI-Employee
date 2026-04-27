---
name: hitl-workflow
version: 1.0.0
description: Human-in-the-Loop approval workflow for sensitive actions
author: AI Employee
tier: Silver
---

# Human-in-the-Loop (HITL) Workflow

This skill defines the approval workflow for sensitive actions in the AI Employee system.

## Overview

The HITL workflow ensures that sensitive actions require human approval before execution, while allowing routine tasks to be processed automatically.

## Approval Categories

### Auto-Approve (No Human Review Needed)

| Action | Conditions |
|--------|------------|
| File review | Any file in /Inbox/ |
| Email read | Reading existing emails |
| Data lookup | Searching/viewing data |
| Dashboard update | Updating status only |
| Log creation | Creating audit logs |

### Requires Approval (HITL Required)

| Action | Threshold | Approval File Location |
|--------|-----------|------------------------|
| Email send | New contacts, bulk | /Pending_Approval/ |
| Payment | Any amount | /Pending_Approval/ |
| LinkedIn post | All posts | /Pending_Approval/ or /Scheduled/ |
| File delete | Outside vault | /Pending_Approval/ |
| Calendar invite | External parties | /Pending_Approval/ |
| API calls | Write operations | /Pending_Approval/ |

## Approval Workflow

### Step 1: Create Approval Request

When the AI Employee detects an action requiring approval:

```markdown
1. Create approval request file in /Pending_Approval/
2. Include all relevant details:
   - Action type
   - Parameters (to, amount, content, etc.)
   - Reason/justification
   - Deadline (if time-sensitive)
3. Log the approval request
4. Update Dashboard with pending count
```

### Step 2: Approval Request Format

```markdown
---
type: approval_request
action: {action_type}
created: {timestamp}
expires: {timestamp}
priority: {high|normal|low}
status: pending
---

# Approval Request: {Action Description}

## Action Details
- **Type:** {action_type}
- **Target:** {recipient/destination}
- **Amount:** {if applicable}
- **Reason:** {justification}

## Full Details
{Complete information about what will be done}

## To Approve
Move this file to: /Approved/

## To Reject
Move this file to: /Rejected/

## To Request Changes
Add comments to this file and move back to /Pending_Approval/

---
*Created by AI Employee | Expires: {expiry_time}*
```

### Step 3: Human Review

Human reviews the approval request and:

1. **Approve**: Move file to `/Approved/`
2. **Reject**: Move file to `/Rejected/`
3. **Request Changes**: Add comments, return to `/Pending_Approval/`

### Step 4: Execute Approved Action

```markdown
When file appears in /Approved/:

1. Verify file hasn't expired
2. Execute the approved action
3. Log the execution
4. Move completed file to /Done/
5. Update Dashboard
```

## Approval File Locations

```
AI_Employee_Vault/
├── Pending_Approval/     # Awaiting human review
├── Approved/             # Approved, ready to execute
├── Rejected/             # Rejected actions
└── Done/                 # Completed actions
```

## Approval Thresholds

### Email Communications

| Recipient | Auto-Approve | Requires Approval |
|-----------|--------------|-------------------|
| Known contacts | Simple replies | Bulk (>5 recipients) |
| New contacts | Never | All emails |
| Internal | Yes | Sensitive topics |

### Financial Actions

| Action | Auto-Approve | Requires Approval |
|--------|--------------|-------------------|
| Payment (recurring) | < $50 known payee | All others |
| Payment (new) | Never | All amounts |
| Invoice send | Known clients | New clients |
| Refund | Never | All amounts |

### Social Media

| Platform | Auto-Approve | Requires Approval |
|----------|--------------|-------------------|
| LinkedIn | Scheduled (pre-approved) | Ad-hoc posts |
| Response to comments | Known contacts | All others |
| Direct messages | Never | All |

## Expiry & Escalation

### Approval Expiry

```markdown
Approvals expire after:
- High priority: 24 hours
- Normal priority: 72 hours
- Low priority: 7 days

Expired approvals:
1. Move to /Rejected/ automatically
2. Create notification in Dashboard
3. Log expiry event
```

### Escalation for Urgent Items

```markdown
For urgent approvals:

1. Add "URGENT" prefix to filename
2. Set priority: high in frontmatter
3. Update Dashboard immediately
4. Optionally: Send notification (if configured)
```

## Logging & Audit

### Approval Log Format

```json
{
  "timestamp": "2026-03-05T10:30:00Z",
  "event": "approval_request",
  "action_type": "email_send",
  "target": "client@example.com",
  "approval_file": "PENDING_EMAIL_abc123.md",
  "status": "pending",
  "expires": "2026-03-06T10:30:00Z"
}
```

### Execution Log Format

```json
{
  "timestamp": "2026-03-05T14:00:00Z",
  "event": "approval_executed",
  "action_type": "email_send",
  "target": "client@example.com",
  "approval_file": "APPROVED_EMAIL_abc123.md",
  "approved_by": "human",
  "approved_at": "2026-03-05T13:55:00Z",
  "result": "success"
}
```

## Implementation Examples

### Example 1: Email Approval

```markdown
File: /Pending_Approval/EMAIL_REPLY_new_client_20260305.md

---
type: approval_request
action: email_send
to: newclient@example.com
subject: Re: Project Inquiry
created: 2026-03-05T10:00:00Z
priority: normal
status: pending
---

# Email Reply Approval

## Details
- **To:** newclient@example.com
- **Subject:** Re: Project Inquiry
- **Reason:** First-time response to new contact

## Email Content
Dear New Client,

Thank you for your inquiry about our services...

[Full email body]

## To Approve
Move to /Approved/

## To Reject
Move to /Rejected/
```

### Example 2: LinkedIn Post Approval

```markdown
File: /Pending_Approval/LINKEDIN_POST_business_update.md

---
type: approval_request
action: linkedin_post
content_length: 450
hashtags: AI, Business, Growth
created: 2026-03-05T09:00:00Z
priority: normal
status: pending
---

# LinkedIn Post Approval

## Content
🚀 Exciting business update!

We've just completed...

[Full post content]

## Hashtags
#AI #Business #Growth

## To Approve
Move to /Approved/

## To Reject
Move to /Rejected/
```

## Error Handling

### Approval File Missing

```markdown
If approval file is missing from /Approved/:

1. Check /Pending_Approval/ - may not have been moved
2. Check /Rejected/ - may have been rejected
3. Check /Done/ - may have been auto-processed
4. If truly missing, create new approval request
```

### Approval Expired

```markdown
If approval has expired:

1. Do NOT execute the action
2. Move file to /Rejected/
3. Log expiry event
4. Create new approval request if action still needed
```

### Execution Failed

```markdown
If approved action fails:

1. Log the failure with error details
2. Move file back to /Pending_Approval/
3. Add error notes to file
4. Update Dashboard with failure
5. Optionally alert human
```

## Best Practices

### For AI Employee:
1. Always create detailed approval requests
2. Include all context needed for decision
3. Set appropriate expiry times
4. Log all approval-related actions
5. Never bypass approval workflow

### For Human:
1. Review pending approvals daily
2. Provide clear feedback on rejections
3. Move files promptly to avoid expiry
4. Add notes for recurring decisions
5. Audit approval logs weekly

## Success Criteria

- ✅ All sensitive actions require approval
- ✅ No unauthorized actions executed
- ✅ Approval requests are detailed and clear
- ✅ Approvals processed within 24 hours
- ✅ Complete audit trail maintained
- ✅ Dashboard reflects accurate approval status

---

*HITL Workflow Skill v1.0.0 - Silver Tier*

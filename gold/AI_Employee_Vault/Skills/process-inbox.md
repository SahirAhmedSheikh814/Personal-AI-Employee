---
name: process-inbox
description: |
  Process items in the AI Employee vault's Needs_Action folder.
  Reads pending items, creates action plans, executes tasks, and moves completed items to Done.
  Use when tasks require processing inbox items, creating plans, or managing the AI Employee workflow.
---

# Process Inbox Skill

Process items in the AI Employee's Needs_Action folder following the defined workflow.

## Workflow Overview

```
1. Read item from /Needs_Action/
2. Analyze content and determine required actions
3. Create plan in /Plans/ (for complex tasks)
4. Execute actions or request approval
5. Move completed item to /Done/
6. Update Dashboard.md
```

## Usage with Qwen Code

### Basic Processing

```bash
# Process all items in Needs_Action folder
qwen "Process all items in ./AI_Employee_Vault/Needs_Action folder.
        For each item:
        1. Read and analyze the content
        2. Determine required actions based on Company_Handbook.md rules
        3. Create a plan in /Plans/ if task has multiple steps
        4. Execute simple actions directly
        5. Move items requiring approval to /Pending_Approval/
        6. Move completed items to /Done/
        7. Update Dashboard.md with status"
```

### With Persistence Loop

```bash
# Keep processing until all items are complete
# Use a loop pattern to continue until all tasks are done
qwen "Process all files in ./AI_Employee_Vault/Needs_Action, move to /Done when complete.
      Continue until all items are processed."
```

## Action File Schema

### File Drop Action File

```markdown
---
type: file_drop
source: document.pdf
size: 1024567
extension: .pdf
detected: 2026-02-27T10:30:00
priority: high
status: pending
keywords: urgent, invoice
---

# File Drop for Processing

## Source File
- **Name:** document.pdf
- **Size:** 1,024,567 bytes
- **Type:** .pdf
- **Detected:** 2026-02-27T10:30:00

## Detected Keywords
urgent, invoice

## Suggested Actions
- [ ] Review file content
- [ ] Determine required action
- [ ] Process and move to /Done
- [ ] Archive original file

## Notes
<!-- AI Employee: Add analysis and actions taken here -->
```

### Email Action File (Future Implementation)

```markdown
---
type: email
from: client@example.com
subject: Invoice Request
received: 2026-02-27T10:30:00
priority: high
status: pending
---

## Email Content
Client requesting invoice for January services.

## Suggested Actions
- [ ] Generate invoice
- [ ] Send via email (REQUIRES APPROVAL)
- [ ] Log transaction
```

## Plan Template

When a task requires multiple steps, create a plan:

```markdown
---
created: 2026-02-27T10:30:00
status: in_progress
source: FILE_document_20260227.md
---

# Action Plan

## Objective
Process the dropped file and determine required actions.

## Steps
- [x] Read source file content
- [x] Identify keywords and priority
- [ ] Analyze content for action items
- [ ] Execute required actions
- [ ] Log actions taken
- [ ] Move to /Done/

## Notes
<!-- Add observations and decisions here -->

## Approval Required
<!-- List any actions requiring human approval -->
- None / List items
```

## Decision Rules

### Priority Handling

| Priority | Response Time | Actions |
|----------|---------------|---------|
| **High** | Immediate | Process first, escalate if blocked |
| **Normal** | < 24 hours | Process in order |
| **Low** | < 1 week | Batch process |

### Approval Thresholds

Always move to `/Pending_Approval/` when:

- Payment to new recipient
- Payment > $100
- Email to unknown contact
- File deletion requested
- Any action that cannot be undone

### Keyword Responses

| Keyword | Action |
|---------|--------|
| `urgent`, `asap` | Set priority high, process immediately |
| `invoice` | Generate/send invoice workflow |
| `payment` | Payment processing workflow (requires approval) |
| `help` | Escalate to human if complex |
| `important` | Set priority high |

## Execution Examples

### Example 1: Simple File Review

```bash
# Qwen Code processes a file drop
1. Read FILE_document.md from /Needs_Action/
2. Open and review the source file
3. Determine no action needed, just archival
4. Add note to action file: "Reviewed, no action required"
5. Move to /Done/
6. Update Dashboard.md
```

### Example 2: Invoice Request

```bash
# Qwen Code processes invoice request
1. Read FILE_invoice_request.md from /Needs_Action/
2. Identify "invoice" keyword
3. Create plan in /Plans/
4. Generate invoice (if data available)
5. Create approval request in /Pending_Approval/
6. Update Dashboard.md
7. Wait for human approval
```

### Example 3: Multi-Step Task

```bash
# Qwen Code with persistence loop
1. Read complex task from /Needs_Action/
2. Create detailed plan in /Plans/
3. Execute step 1
4. Execute step 2
5. Request approval for step 3
6. (Wait for human)
7. Execute step 4 after approval
8. Move to /Done/
```

## Dashboard Update

After processing, update Dashboard.md:

```markdown
## Recent Activity
- ✅ Processed FILE_document_20260227.md - Reviewed, archived
- ⏳ Pending: EMAIL_invoice_client_a.md - Awaiting approval
```

## Logging

Log all actions to `/Logs/YYYY-MM-DD.log`:

```json
{
  "timestamp": "2026-02-27T10:30:00Z",
  "action_type": "file_review",
  "source": "FILE_document_20260227.md",
  "actor": "qwen_code",
  "result": "completed",
  "notes": "Reviewed file, no action required"
}
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Item stuck in Needs_Action | Check if approval is required |
| Plan not created | Task may be simple enough for direct action |
| Dashboard not updating | Run orchestrator or update manually |
| Loop not completing | Ensure all items are moved to /Done |

## Best Practices

1. **Always check Company_Handbook.md** before taking action
2. **Create plans for multi-step tasks** to track progress
3. **Request approval liberally** when in doubt
4. **Log all actions** for audit trail
5. **Update Dashboard** after each processing cycle
6. **Move completed items promptly** to keep queue clear

---

*AI Employee v0.1 (Bronze Tier) - Process Inbox Skill*
*Powered by Qwen Code*

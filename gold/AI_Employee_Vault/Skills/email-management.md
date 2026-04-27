---
name: email-management
version: 1.0.0
description: Manage email communications via Gmail MCP
author: AI Employee
tier: Silver
---

# Email Management Skill

This skill enables the AI Employee to manage email communications using the Gmail MCP server.

## Capabilities

- **Read Emails**: Fetch and read emails from Gmail
- **Send Emails**: Send emails (with HITL approval)
- **Draft Replies**: Create draft replies for approval
- **Search Emails**: Search Gmail using advanced queries
- **Mark as Read**: Mark processed emails as read
- **Thread Management**: Reply to email threads

## Usage

### Read and Process New Emails

```markdown
Use the email-management skill to:
1. Check /Needs_Action/ for EMAIL_*.md files
2. Read the email content and sender information
3. Check if sender is a known contact (see /Contacts/)
4. Determine priority based on keywords (urgent, invoice, payment, etc.)
5. Draft response or create approval request
6. Mark email as read in Gmail when processed
```

### Send Email (HITL Workflow)

```markdown
For sending emails:

1. **Known Contacts (Auto-approve)**:
   - Simple replies to known contacts
   - Invoice requests
   - Meeting confirmations
   
2. **Requires Approval**:
   - New contacts (first-time reply)
   - Bulk emails (multiple recipients)
   - Financial commitments
   - Legal/contract matters

To send an email:
1. Create approval request in /Pending_Approval/
2. Include: to, subject, body, reason
3. Wait for human to move to /Approved/
4. Use Gmail MCP to send
5. Log action and move to /Done/
```

### Email Response Templates

#### Standard Reply
```markdown
Subject: Re: {original_subject}

Dear {sender_name},

Thank you for your email regarding {topic}.

{response_body}

Best regards,
{your_name}
AI-Assisted Communication
```

#### Invoice Request
```markdown
Subject: Invoice Request - {client_name}

Dear {sender_name},

Thank you for your business.

Please find attached the invoice for {service/product}.

Payment Details:
- Amount: ${amount}
- Due Date: {date}
- Payment Method: {method}

If you have any questions, please don't hesitate to reach out.

Best regards,
{your_name}
```

## MCP Server Integration

### Gmail MCP Tools

| Tool | Purpose | HITL Required |
|------|---------|---------------|
| `send_email` | Send an email | Yes (new contacts) |
| `draft_email` | Create draft | No |
| `search_emails` | Search Gmail | No |
| `read_email` | Read specific email | No |
| `mark_email_read` | Mark as read | No |
| `send_reply` | Reply to thread | Yes (new contacts) |

### Example MCP Call

```javascript
// Send email via Gmail MCP
await gmail_mcp.send_email({
  to: 'client@example.com',
  subject: 'Re: Project Update',
  body: 'Thank you for your email...',
  is_html: false
});
```

## Known Contacts Management

Maintain a list of known contacts in `/Contacts/`:

```markdown
---
type: contact
name: John Doe
email: john@example.com
company: Example Corp
relationship: Client
added: 2026-03-05
---

# John Doe

## Contact Information
- **Email:** john@example.com
- **Company:** Example Corp
- **Role:** CEO

## Communication Preferences
- Response time: Within 24 hours
- Preferred contact: Email

## Notes
- Long-time client
- Prefers detailed updates
```

## Security & Privacy

### Never Auto-Send To:
- Unknown senders (first contact)
- Emails with suspicious domains
- Requests for sensitive information

### Always Require Approval:
- Emails containing financial commitments
- Legal or contract discussions
- Apologies or sensitive topics
- Bulk communications (CC/BCC > 3)

## Error Handling

### Common Issues

| Issue | Resolution |
|-------|------------|
| Gmail API quota exceeded | Wait 100 seconds, retry |
| Authentication failed | Re-authorize Gmail |
| Email not found | Check Gmail ID, refresh |
| Send failed | Create draft, alert human |

## Logging

All email actions must be logged:

```json
{
  "timestamp": "2026-03-05T10:30:00Z",
  "action": "email_send",
  "to": "client@example.com",
  "subject": "Re: Project Update",
  "approval_status": "approved",
  "result": "success"
}
```

## Success Criteria

- ✅ All urgent emails responded to within 4 hours
- ✅ All normal emails responded to within 24 hours
- ✅ No unauthorized emails sent
- ✅ All sent emails logged properly
- ✅ Processed emails marked as read in Gmail

---

*Email Management Skill v1.0.0 - Silver Tier*

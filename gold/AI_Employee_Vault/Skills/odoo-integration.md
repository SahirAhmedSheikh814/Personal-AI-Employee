# Odoo ERP Integration Skill

Manage business operations via Odoo ERP including invoicing, customer management, accounting, and expense tracking.

**Tier:** Gold
**Version:** 1.0
**Last Updated:** 2026-04-14

---

## Overview

This skill enables the AI Employee to interact with Odoo ERP (self-hosted via Docker Compose) for business operations. All financial actions require human approval before posting.

---

## Capabilities

### 1. Invoice Management
- Create draft invoices (HITL approval required)
- Post invoices to Odoo
- List and search invoices
- Track payment status
- Generate invoices from Facebook leads

### 2. Customer Management
- Create new customers/contacts
- Search existing customers
- Update customer information
- Track customer interactions

### 3. Accounting
- Get accounting summaries
- Track revenue and receivables
- Monitor outstanding payments
- Generate financial reports

### 4. Expense Tracking
- Create expense drafts (HITL approval required)
- Categorize expenses
- Track business expenses

### 5. Reporting
- Generate sales reports
- Generate customer reports
- Generate invoice reports
- Generate receivables reports

---

## Usage

### Start Odoo via Docker Compose

```bash
cd odoo
docker-compose up -d
```

**What happens:**
1. PostgreSQL database container starts
2. Odoo ERP container starts
3. Odoo available at http://localhost:8069
4. Database initialized with admin/admin credentials

### Access Odoo Web Interface

```
URL: http://localhost:8069
Username: admin
Password: admin
```

### Run Odoo MCP Server

```bash
cd mcp-servers/odoo-mcp
npm install
npm start
```

**Available Tools:**
- `create_invoice` - Create a draft invoice (requires approval)
- `post_invoice` - Create and post invoice in Odoo
- `create_customer` - Create a new customer
- `search_customers` - Search for customers
- `get_accounting_summary` - Get accounting data
- `create_expense` - Create a draft expense (requires approval)
- `generate_report` - Generate business reports

---

## Configuration

### Docker Compose Setup

The Odoo integration uses Docker Compose with two services:

1. **PostgreSQL Database** (`db`)
   - Image: `postgres:15`
   - Port: 5432
   - Data persisted in Docker volume

2. **Odoo ERP** (`odoo`)
   - Image: `odoo:17.0` (Community Edition)
   - Port: 8069
   - Configuration in `odoo/odoo.conf`

### Environment Variables

Configure in `.env` file:

```env
ODOO_URL=http://localhost:8069
ODOO_DB=odoo
ODOO_USERNAME=admin
ODOO_PASSWORD=admin
ODOO_COMPOSE_PROJECT_NAME=ai_employee_odoo
```

---

## Invoice Workflow

### From Facebook Lead

1. Facebook Watcher detects lead in comments
2. Creates action file in `/Needs_Action/`
3. Orchestrator processes lead
4. Creates invoice request in `/Invoices/`
5. Human reviews and moves to `/Approved/`
6. Odoo MCP creates invoice in system
7. Invoice logged and moved to `/Done/`

### Manual Invoice Creation

1. Create invoice draft via MCP:

```javascript
// Via Odoo MCP Server
{
  "tool": "create_invoice",
  "customer_name": "John Doe",
  "customer_email": "john@example.com",
  "line_items": [
    {"name": "AI Automation Service", "quantity": 1, "price_unit": 500.00}
  ],
  "due_date": "2026-05-14"
}
```

2. Invoice saved to `/Invoices/INVOICE_*.md`
3. Human moves to `/Approved/`
4. Odoo MCP posts invoice to system
5. Logged and moved to `/Done/`

---

## Approval Workflow

### Invoices
- **ALL invoices require approval** before posting
- Draft created in `/Invoices/`
- Human moves to `/Approved/` to post
- Human moves to `/Rejected/` to discard
- Posted invoices logged in `/Accounting/`

### Expenses
- **ALL expenses require approval** before posting
- Draft created in `/Accounting/`
- Human moves to `/Approved/` to post
- Human moves to `/Rejected/` to discard

---

## File Structure

```
AI_Employee_Vault/
├── Invoices/
│   ├── INVOICE_*.md               # Draft invoices
│   └── FACEBOOK_LEAD_INVOICE_*.md # Lead-generated invoices
├── Accounting/
│   ├── EXPENSE_*.md               # Draft expenses
│   └── ACCOUNTING_SUMMARY_*.md    # Accounting reports
├── Pending_Approval/
│   ├── INVOICE_APPROVAL_*.md      # Invoice approvals
│   └── EXPENSE_APPROVAL_*.md      # Expense approvals
├── Approved/
│   └── (approved invoices/expenses)
├── Done/
│   └── (completed financial actions)
└── Logs/
    └── odoo_actions.jsonl         # Odoo action logs
```

---

## Docker Compose Management

### Start Odoo

```bash
cd odoo
docker-compose up -d
```

### Stop Odoo

```bash
cd odoo
docker-compose down
```

### View Logs

```bash
cd odoo
docker-compose logs -f odoo
```

### Reset Database

```bash
cd odoo
docker-compose down -v
docker-compose up -d
```

**Warning:** This deletes all Odoo data!

---

## Integration with Facebook

### Lead-to-Invoice Flow

1. **Lead Detection:**
   - Facebook Watcher monitors comments
   - Detects keywords: "invoice", "pricing", "buy", "quote"
   - Creates lead action file

2. **Invoice Request:**
   - Orchestrator creates invoice request
   - Saved to `/Invoices/FACEBOOK_LEAD_INVOICE_*.md`
   - Includes lead details and context

3. **Human Approval:**
   - Human reviews invoice request
   - Moves to `/Approved/` to create in Odoo
   - Moves to `/Rejected/` to discard

4. **Odoo Integration:**
   - Odoo MCP creates customer (if new)
   - Odoo MCP creates and posts invoice
   - Invoice ID returned to orchestrator
   - Logged and moved to `/Done/`

---

## Error Handling

### Odoo Connection Errors
- **Connection Refused:** Check if Odoo is running (`docker-compose ps`)
- **Authentication Failed:** Verify credentials in `.env`
- **Database Error:** Check PostgreSQL container status

### Invoice Creation Errors
- **Customer Not Found:** Odoo MCP auto-creates new customer
- **Invalid Data:** Validate line items and amounts
- **Posting Failed:** Keep file in `/Approved/` for retry

### Docker Errors
- **Container Won't Start:** Check Docker daemon
- **Port Conflict:** Change port in `docker-compose.yml`
- **Volume Issues:** Check Docker volume permissions

---

## Best Practices

### Invoice Management
- Include detailed line item descriptions
- Set realistic due dates (Net 30 standard)
- Track invoice numbers for reference
- Follow up on overdue invoices

### Customer Management
- Use consistent naming conventions
- Include email for communication
- Track customer source (e.g., Facebook lead)
- Update customer information regularly

### Expense Tracking
- Categorize all expenses
- Keep receipts in `/Inbox/`
- Review expenses weekly
- Flag unusual expenses (>20% above average)

### Security
- Never store Odoo credentials in vault
- Use strong admin password
- Regular database backups
- Restrict Odoo access to localhost

---

## Troubleshooting

### Odoo Not Accessible
1. Check Docker containers: `docker-compose ps`
2. View logs: `docker-compose logs odoo`
3. Restart services: `docker-compose restart`
4. Verify port not in use: `netstat -an | find "8069"`

### Invoice Not Creating
1. Check Odoo MCP server logs
2. Verify customer exists or auto-create enabled
3. Review line item format
4. Retry by re-approving

### Database Connection Failed
1. Check PostgreSQL container: `docker-compose ps db`
2. View database logs: `docker-compose logs db`
3. Verify database name and credentials
4. Restart database container

---

## Odoo Configuration

### Admin Password

The admin password is configured in `odoo/odoo.conf`:

```ini
[options]
admin_passwd = admin
```

**Change this for production use!**

### Workers and Performance

For production, adjust workers in `odoo.conf`:

```ini
workers = 4  # CPU count * 2 + 1
limit_time_real = 300
limit_time_cron = 300
```

---

*This skill is part of the Gold Tier implementation for Personal AI Employee.*
*Powered by Qwen Code, Odoo ERP, and Docker Compose*

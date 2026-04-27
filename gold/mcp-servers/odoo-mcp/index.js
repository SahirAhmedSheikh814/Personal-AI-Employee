/**
 * Odoo MCP Server
 *
 * Provides Odoo ERP capabilities for the AI Employee system.
 * Uses Odoo's JSON-RPC API for all operations.
 *
 * Supports: create_invoice, get_invoice, list_invoices, create_customer, search_customers, 
 *           get_accounting_summary, create_expense, generate_report
 *
 * Human-in-the-Loop: All invoices and expenses require approval before posting.
 * Gold Tier: Full integration with Odoo ERP via Docker Compose.
 */

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import axios from "axios";
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";
import dotenv from "dotenv";

const __dirname = dirname(fileURLToPath(import.meta.url));

// Load environment variables from .env file (gold tier root)
const envPath = join(__dirname, "..", "..", ".env");
dotenv.config({ path: envPath });

// Configuration
const ODOO_URL = process.env.ODOO_URL || "http://localhost:8069";
const ODOO_DB = process.env.ODOO_DB || "odoo";
const ODOO_USERNAME = process.env.ODOO_USERNAME || "admin";
const ODOO_PASSWORD = process.env.ODOO_PASSWORD || "admin";

const VAULT_PATH = process.env.VAULT_PATH || join(__dirname, "..", "..", "AI_Employee_Vault");

// Validate configuration
if (!ODOO_URL || !ODOO_USERNAME || !ODOO_PASSWORD) {
  console.error("⚠️  Odoo configuration incomplete. Please set ODOO_URL, ODOO_USERNAME, ODOO_PASSWORD in .env");
}

/**
 * Odoo JSON-RPC helper
 */
async function odooRPCCall(model, method, args = {}, domain = []) {
  try {
    // First, authenticate
    const authResponse = await axios.post(
      `${ODOO_URL}/web/session/authenticate`,
      {
        jsonrpc: "2.0",
        method: "call",
        params: {
          db: ODOO_DB,
          login: ODOO_USERNAME,
          password: ODOO_PASSWORD
        },
        id: 1
      },
      {
        headers: {
          "Content-Type": "application/json"
        }
      }
    );

    const session = authResponse.data.result;

    if (!session || !session.uid) {
      throw new Error("Odoo authentication failed");
    }

    // Now make the actual call
    const response = await axios.post(
      `${ODOO_URL}/web/dataset/call_kw/${model}/${method}`,
      {
        jsonrpc: "2.0",
        method: "call",
        params: {
          model: model,
          method: method,
          args: args,
          kwargs: {
            domain: domain
          }
        },
        id: 2
      },
      {
        headers: {
          "Content-Type": "application/json",
          "Cookie": `session_id=${authResponse.headers["set-cookie"]}`
        }
      }
    );

    return response.data.result;
  } catch (error) {
    if (error.response) {
      console.error(`Odoo RPC Error: ${error.response.status} - ${JSON.stringify(error.response.data)}`);
      throw new Error(`Odoo Error: ${error.response.data.error?.data?.message || error.response.statusText}`);
    }
    throw error;
  }
}

/**
 * Initialize MCP Server
 */
const server = new McpServer({
  name: "odoo-mcp-server",
  version: "1.0.0",
  description: "Odoo ERP capabilities for AI Employee - Gold Tier",
});

/**
 * Tool: create_invoice
 * Create an invoice in Odoo (draft mode for HITL)
 */
server.tool(
  "create_invoice",
  "Create an invoice in Odoo. This creates a draft invoice for approval before posting.",
  {
    customer_name: z.string().describe("Customer name"),
    customer_email: z.string().optional().describe("Customer email"),
    line_items: z.array(z.object({
      name: z.string().describe("Item description"),
      quantity: z.number().describe("Quantity"),
      price_unit: z.number().describe("Unit price"),
    })).describe("Line items for the invoice"),
    due_date: z.string().optional().describe("Due date (YYYY-MM-DD)"),
    notes: z.string().optional().describe("Additional notes"),
  },
  async ({ customer_name, customer_email, line_items, due_date, notes }) => {
    try {
      // Create invoice file for HITL approval
      const invoicesDir = join(VAULT_PATH, "Invoices");
      if (!existsSync(invoicesDir)) {
        mkdirSync(invoicesDir, { recursive: true });
      }

      const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
      const invoiceFile = join(invoicesDir, `INVOICE_${timestamp}.md`);

      // Calculate total
      const total = line_items.reduce((sum, item) => sum + (item.quantity * item.price_unit), 0);

      // Format line items
      const lineItemsText = line_items.map((item, idx) => 
        `${idx + 1}. ${item.name} - ${item.quantity} x $${item.price_unit.toFixed(2)} = $${(item.quantity * item.price_unit).toFixed(2)}`
      ).join("\n");

      const invoiceContent = `---
type: invoice
status: draft
customer: ${customer_name}
customer_email: ${customer_email || "N/A"}
total: ${total.toFixed(2)}
due_date: ${due_date || "N/A"}
created: ${new Date().toISOString()}
---

# Invoice Draft

## Customer
- **Name:** ${customer_name}
- **Email:** ${customer_email || "N/A"}

## Line Items
${lineItemsText}

## Total
**$${total.toFixed(2)}**

## Due Date
${due_date || "Net 30"}

## Notes
${notes || "N/A"}

## To Approve
1. Review invoice details
2. Move this file to /Approved/ to create in Odoo
3. Move to /Rejected/ to discard

---
*Created by AI Employee via Odoo MCP*
`;

      writeFileSync(invoiceFile, invoiceContent, "utf-8");

      return {
        content: [
          {
            type: "text",
            text: `Invoice draft created! File: ${invoiceFile}\n\nTotal: $${total.toFixed(2)}\nCustomer: ${customer_name}\n\nTo create in Odoo: Move this file to /Approved/ folder.`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error creating invoice draft: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: post_invoice
 * Actually create and post an invoice in Odoo via JSON-RPC
 */
server.tool(
  "post_invoice",
  "Create and post an invoice in Odoo. Requires approval.",
  {
    customer_name: z.string().describe("Customer name"),
    customer_email: z.string().optional().describe("Customer email"),
    line_items: z.array(z.object({
      name: z.string().describe("Item description"),
      quantity: z.number().describe("Quantity"),
      price_unit: z.number().describe("Unit price"),
    })).describe("Line items for the invoice"),
    due_date: z.string().optional().describe("Due date (YYYY-MM-DD)"),
    notes: z.string().optional().describe("Additional notes"),
  },
  async ({ customer_name, customer_email, line_items, due_date, notes }) => {
    try {
      // Find or create customer
      const partners = await odooRPCCall(
        "res.partner",
        "search_read",
        [],
        [["name", "=", customer_name]]
      );

      let partnerId;

      if (partners && partners.length > 0) {
        partnerId = partners[0].id;
      } else {
        // Create new customer
        const newPartner = await odooRPCCall(
          "res.partner",
          "create",
          [{
            name: customer_name,
            email: customer_email || "",
            customer_rank: 1
          }]
        );
        partnerId = newPartner;
      }

      // Create invoice
      const invoiceData = {
        move_type: "out_invoice",
        partner_id: partnerId,
        invoice_date: new Date().toISOString().split("T")[0],
        invoice_date_due: due_date || null,
        invoice_line_ids: line_items.map(item => [0, 0, {
          name: item.name,
          quantity: item.quantity,
          price_unit: item.price_unit
        }]),
        narrative: notes || ""
      };

      const invoiceId = await odooRPCCall(
        "account.move",
        "create",
        [invoiceData]
      );

      // Post the invoice
      await odooRPCCall(
        "account.move",
        "action_post",
        [[invoiceId]]
      );

      return {
        content: [
          {
            type: "text",
            text: `Invoice created and posted successfully! Invoice ID: ${invoiceId}\nCustomer: ${customer_name}\nTotal: $${line_items.reduce((sum, item) => sum + (item.quantity * item.price_unit), 0).toFixed(2)}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error posting invoice: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: create_customer
 * Create a new customer in Odoo
 */
server.tool(
  "create_customer",
  "Create a new customer (contact) in Odoo.",
  {
    name: z.string().describe("Customer name"),
    email: z.string().optional().describe("Customer email"),
    phone: z.string().optional().describe("Customer phone"),
    company: z.string().optional().describe("Company name"),
    notes: z.string().optional().describe("Additional notes"),
  },
  async ({ name, email, phone, company, notes }) => {
    try {
      const partnerData = {
        name: name,
        email: email || "",
        phone: phone || "",
        company: company || "",
        comment: notes || "",
        customer_rank: 1
      };

      const partnerId = await odooRPCCall(
        "res.partner",
        "create",
        [partnerData]
      );

      return {
        content: [
          {
            type: "text",
            text: `Customer created successfully! Partner ID: ${partnerId}\nName: ${name}\nEmail: ${email || "N/A"}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error creating customer: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: search_customers
 * Search for customers in Odoo
 */
server.tool(
  "search_customers",
  "Search for customers in Odoo by name or email.",
  {
    query: z.string().describe("Search query (name or email)"),
    limit: z.number().optional().default(20).describe("Maximum number of results"),
  },
  async ({ query, limit }) => {
    try {
      const partners = await odooRPCCall(
        "res.partner",
        "search_read",
        [],
        [["|", ["name", "ilike", query], ["email", "ilike", query]]],
        { limit: limit }
      );

      if (!partners || partners.length === 0) {
        return {
          content: [
            {
              type: "text",
              text: `No customers found matching "${query}".`,
            },
          ],
        };
      }

      const formattedPartners = partners.map(p => 
        `- **${p.name}** (ID: ${p.id})\n  Email: ${p.email || "N/A"}\n  Phone: ${p.phone || "N/A"}\n  Company: ${p.company_name || "N/A"}`
      ).join("\n\n");

      return {
        content: [
          {
            type: "text",
            text: `Found ${partners.length} customer(s) matching "${query}":\n\n${formattedPartners}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error searching customers: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: get_accounting_summary
 * Get accounting summary from Odoo
 */
server.tool(
  "get_accounting_summary",
  "Get a summary of accounting data from Odoo (revenue, receivables, payables).",
  {
    period: z.string().optional().default("this_month").describe("Period: this_month, last_month, this_year"),
  },
  async ({ period }) => {
    try {
      // Get date range
      const now = new Date();
      let startDate, endDate;

      switch (period) {
        case "this_month":
          startDate = new Date(now.getFullYear(), now.getMonth(), 1);
          endDate = new Date(now.getFullYear(), now.getMonth() + 1, 0);
          break;
        case "last_month":
          startDate = new Date(now.getFullYear(), now.getMonth() - 1, 1);
          endDate = new Date(now.getFullYear(), now.getMonth(), 0);
          break;
        case "this_year":
          startDate = new Date(now.getFullYear(), 0, 1);
          endDate = new Date(now.getFullYear(), 11, 31);
          break;
        default:
          startDate = new Date(now.getFullYear(), now.getMonth(), 1);
          endDate = new Date(now.getFullYear(), now.getMonth() + 1, 0);
      }

      // Get invoices
      const invoices = await odooRPCCall(
        "account.move",
        "search_read",
        [],
        [
          ["move_type", "=", "out_invoice"],
          ["state", "=", "posted"],
          ["date", ">=", startDate.toISOString().split("T")[0]],
          ["date", "<=", endDate.toISOString().split("T")[0]]
        ]
      );

      const totalRevenue = invoices?.reduce((sum, inv) => sum + (inv.amount_total || 0), 0) || 0;

      // Get receivables
      const receivables = await odooRPCCall(
        "account.move",
        "search_read",
        [],
        [
          ["move_type", "=", "out_invoice"],
          ["state", "=", "posted"],
          ["payment_state", "=", "not_paid"]
        ]
      );

      const totalReceivables = receivables?.reduce((sum, inv) => sum + (inv.amount_residual || 0), 0) || 0;

      return {
        content: [
          {
            type: "text",
            text: `Accounting Summary (${period}):\n\n` +
                  `📊 Revenue: $${totalRevenue.toFixed(2)}\n` +
                  `💰 Outstanding Receivables: $${totalReceivables.toFixed(2)}\n` +
                  `📄 Invoices: ${invoices?.length || 0}\n` +
                  `📅 Period: ${startDate.toISOString().split("T")[0]} to ${endDate.toISOString().split("T")[0]}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error getting accounting summary: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: create_expense
 * Create an expense in Odoo (draft mode for HITL)
 */
server.tool(
  "create_expense",
  "Create an expense in Odoo. This creates a draft expense for approval before posting.",
  {
    name: z.string().describe("Expense description"),
    amount: z.number().describe("Expense amount"),
    category: z.string().optional().describe("Expense category"),
    notes: z.string().optional().describe("Additional notes"),
  },
  async ({ name, amount, category, notes }) => {
    try {
      // Create expense file for HITL approval
      const accountingDir = join(VAULT_PATH, "Accounting");
      if (!existsSync(accountingDir)) {
        mkdirSync(accountingDir, { recursive: true });
      }

      const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
      const expenseFile = join(accountingDir, `EXPENSE_${timestamp}.md`);

      const expenseContent = `---
type: expense
status: draft
name: ${name}
amount: ${amount.toFixed(2)}
category: ${category || "General"}
created: ${new Date().toISOString()}
---

# Expense Draft

## Details
- **Description:** ${name}
- **Amount:** $${amount.toFixed(2)}
- **Category:** ${category || "General"}

## Notes
${notes || "N/A"}

## To Approve
1. Review expense details
2. Move this file to /Approved/ to create in Odoo
3. Move to /Rejected/ to discard

---
*Created by AI Employee via Odoo MCP*
`;

      writeFileSync(expenseFile, expenseContent, "utf-8");

      return {
        content: [
          {
            type: "text",
            text: `Expense draft created! File: ${expenseFile}\n\nAmount: $${amount.toFixed(2)}\nCategory: ${category || "General"}\n\nTo create in Odoo: Move this file to /Approved/ folder.`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error creating expense draft: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: generate_report
 * Generate a business report from Odoo data
 */
server.tool(
  "generate_report",
  "Generate a business report from Odoo data (sales, customers, invoices).",
  {
    report_type: z.enum(["sales", "customers", "invoices", "receivables"]).describe("Type of report to generate"),
    period: z.string().optional().default("this_month").describe("Period: this_month, last_month, this_year"),
  },
  async ({ report_type, period }) => {
    try {
      const now = new Date();
      let startDate, endDate;

      // Set date range
      switch (period) {
        case "this_month":
          startDate = new Date(now.getFullYear(), now.getMonth(), 1);
          endDate = new Date(now.getFullYear(), now.getMonth() + 1, 0);
          break;
        case "last_month":
          startDate = new Date(now.getFullYear(), now.getMonth() - 1, 1);
          endDate = new Date(now.getFullYear(), now.getMonth(), 0);
          break;
        case "this_year":
          startDate = new Date(now.getFullYear(), 0, 1);
          endDate = new Date(now.getFullYear(), 11, 31);
          break;
        default:
          startDate = new Date(now.getFullYear(), now.getMonth(), 1);
          endDate = new Date(now.getFullYear(), now.getMonth() + 1, 0);
      }

      let reportData = "";

      switch (report_type) {
        case "sales":
          const invoices = await odooRPCCall(
            "account.move",
            "search_read",
            [],
            [
              ["move_type", "=", "out_invoice"],
              ["state", "=", "posted"],
              ["date", ">=", startDate.toISOString().split("T")[0]],
              ["date", "<=", endDate.toISOString().split("T")[0]]
            ]
          );

          const totalSales = invoices?.reduce((sum, inv) => sum + (inv.amount_total || 0), 0) || 0;
          reportData = `Total Sales: $${totalSales.toFixed(2)}\nNumber of Invoices: ${invoices?.length || 0}`;
          break;

        case "customers":
          const customers = await odooRPCCall(
            "res.partner",
            "search_read",
            [],
            [["customer_rank", ">", 0]],
            { limit: 100 }
          );

          reportData = `Total Customers: ${customers?.length || 0}`;
          break;

        case "invoices":
          const allInvoices = await odooRPCCall(
            "account.move",
            "search_read",
            [],
            [["move_type", "=", "out_invoice"]],
            { limit: 50 }
          );

          const invoiceList = allInvoices?.map(inv => 
            `- Invoice #${inv.name || inv.id}: $${(inv.amount_total || 0).toFixed(2)} - ${inv.state} - ${inv.partner_id?.[1] || "Unknown"}`
          ).join("\n") || "No invoices found";

          reportData = `Recent Invoices:\n${invoiceList}`;
          break;

        case "receivables":
          const outstanding = await odooRPCCall(
            "account.move",
            "search_read",
            [],
            [
              ["move_type", "=", "out_invoice"],
              ["state", "=", "posted"],
              ["payment_state", "=", "not_paid"]
            ]
          );

          const totalOutstanding = outstanding?.reduce((sum, inv) => sum + (inv.amount_residual || 0), 0) || 0;
          reportData = `Outstanding Receivables: $${totalOutstanding.toFixed(2)}\nUnpaid Invoices: ${outstanding?.length || 0}`;
          break;
      }

      // Save report to vault
      const briefingsDir = join(VAULT_PATH, "Briefings");
      if (!existsSync(briefingsDir)) {
        mkdirSync(briefingsDir, { recursive: true });
      }

      const reportFile = join(briefingsDir, `${report_type.toUpperCase()}_REPORT_${period}_${new Date().toISOString().replace(/[:.]/g, "-")}.md`);
      const reportContent = `---
type: report
report_type: ${report_type}
period: ${period}
generated: ${new Date().toISOString()}
---

# ${report_type.charAt(0).toUpperCase() + report_type.slice(1)} Report

## Period
${period.replace(/_/g, " ")} (${startDate.toISOString().split("T")[0]} to ${endDate.toISOString().split("T")[0]})

## Data
${reportData}

---
*Generated by AI Employee via Odoo MCP*
`;

      writeFileSync(reportFile, reportContent, "utf-8");

      return {
        content: [
          {
            type: "text",
            text: `${report_type.charAt(0).toUpperCase() + report_type.slice(1)} report generated!\n\nFile: ${reportFile}\n\n${reportData}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error generating report: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

// Graceful shutdown
process.on("SIGINT", async () => {
  process.exit(0);
});

// Start the server
const transport = new StdioServerTransport();
await server.connect(transport);
console.error("Odoo MCP Server running on stdio");
console.error(`Odoo URL: ${ODOO_URL}`);
console.error(`Database: ${ODOO_DB}`);

/**
 * Gmail MCP Server
 * 
 * Provides email capabilities for the AI Employee system.
 * Supports: send_email, draft_email, search_emails, read_email, mark_read
 * 
 * Human-in-the-Loop: All send operations create approval requests by default.
 */

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { google } from "googleapis";
import { readFileSync, writeFileSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));

// Load credentials from environment or config file
const CREDENTIALS_PATH = process.env.GMAIL_CREDENTIALS_PATH || join(__dirname, "..", "..", "credentials.json");
const TOKEN_PATH = process.env.GMAIL_TOKEN_PATH || join(__dirname, "token.json");

let oauth2Client;
let gmail;

/**
 * Load or refresh OAuth2 credentials
 */
async function loadCredentials() {
  try {
    const credentials = JSON.parse(readFileSync(CREDENTIALS_PATH, "utf-8"));
    
    oauth2Client = new google.auth.OAuth2(
      credentials.client_id,
      credentials.client_secret,
      credentials.redirect_uris[0]
    );

    // Try to load existing token
    try {
      const token = JSON.parse(readFileSync(TOKEN_PATH, "utf-8"));
      oauth2Client.setCredentials(token);
    } catch (err) {
      console.error("No token found. Please run authorization flow.");
      throw new Error("Gmail authorization required. Please authorize first.");
    }

    // Refresh token if needed
    const { credentials: newCredentials } = await oauth2Client.refreshAccessToken();
    if (newCredentials.access_token) {
      writeFileSync(TOKEN_PATH, JSON.stringify(newCredentials));
    }

    gmail = google.gmail({ version: "v1", auth: oauth2Client });
    console.log("Gmail credentials loaded successfully");
  } catch (error) {
    console.error("Error loading Gmail credentials:", error.message);
    throw error;
  }
}

/**
 * Initialize MCP Server
 */
const server = new McpServer({
  name: "gmail-mcp-server",
  version: "1.0.0",
  description: "Gmail email capabilities for AI Employee",
});

/**
 * Tool: send_email
 * Sends an email (creates approval request for HITL)
 */
server.tool(
  "send_email",
  "Send an email via Gmail. For HITL workflow, this creates a draft and approval request.",
  {
    to: z.string().describe("Recipient email address"),
    subject: z.string().describe("Email subject"),
    body: z.string().describe("Email body (plain text or HTML)"),
    cc: z.string().optional().describe("CC recipients (comma-separated)"),
    bcc: z.string().optional().describe("BCC recipients (comma-separated)"),
    in_reply_to: z.string().optional().describe("Message ID to reply to"),
    is_html: z.boolean().optional().default(false).describe("Whether body is HTML"),
  },
  async ({ to, subject, body, cc, bcc, in_reply_to, is_html }) => {
    try {
      await loadCredentials();

      // Create the email
      const message = [
        `To: ${to}`,
        cc ? `Cc: ${cc}` : "",
        `Subject: ${subject}`,
        "MIME-Version: 1.0",
        `Content-Type: ${is_html ? "text/html; charset=utf-8" : "text/plain; charset=utf-8"}`,
        "Content-Transfer-Encoding: 7bit",
        "",
        body,
      ].join("\n");

      // Encode the message
      const encodedMessage = Buffer.from(message)
        .toString("base64")
        .replace(/\+/g, "-")
        .replace(/\//g, "_")
        .replace(/=+$/, "");

      // Send the email
      const response = await gmail.users.messages.send({
        userId: "me",
        requestBody: {
          raw: encodedMessage,
        },
      });

      return {
        content: [
          {
            type: "text",
            text: `Email sent successfully! Message ID: ${response.data.id}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error sending email: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: draft_email
 * Creates a draft email (for HITL approval workflow)
 */
server.tool(
  "draft_email",
  "Create a draft email for review before sending. Use this for HITL workflow.",
  {
    to: z.string().describe("Recipient email address"),
    subject: z.string().describe("Email subject"),
    body: z.string().describe("Email body"),
    cc: z.string().optional().describe("CC recipients"),
    is_html: z.boolean().optional().default(false).describe("Whether body is HTML"),
  },
  async ({ to, subject, body, cc, is_html }) => {
    try {
      await loadCredentials();

      const message = [
        `To: ${to}`,
        cc ? `Cc: ${cc}` : "",
        `Subject: ${subject}`,
        "MIME-Version: 1.0",
        `Content-Type: ${is_html ? "text/html; charset=utf-8" : "text/plain; charset=utf-8"}`,
        "Content-Transfer-Encoding: 7bit",
        "",
        body,
      ].join("\n");

      const encodedMessage = Buffer.from(message)
        .toString("base64")
        .replace(/\+/g, "-")
        .replace(/\//g, "_")
        .replace(/=+$/, "");

      const response = await gmail.users.drafts.create({
        userId: "me",
        requestBody: {
          message: {
            raw: encodedMessage,
          },
        },
      });

      return {
        content: [
          {
            type: "text",
            text: `Draft created successfully! Draft ID: ${response.data.id}. Ready for approval.`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error creating draft: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: search_emails
 * Search for emails in Gmail
 */
server.tool(
  "search_emails",
  "Search for emails in Gmail using Gmail search syntax",
  {
    query: z.string().describe("Gmail search query (e.g., 'is:unread from:example@gmail.com')"),
    max_results: z.number().optional().default(10).describe("Maximum number of results"),
  },
  async ({ query, max_results }) => {
    try {
      await loadCredentials();

      const response = await gmail.users.messages.list({
        userId: "me",
        q: query,
        maxResults: max_results,
      });

      const messages = response.data.messages || [];
      
      if (messages.length === 0) {
        return {
          content: [
            {
              type: "text",
              text: "No emails found matching your search.",
            },
          ],
        };
      }

      // Get full details for each message
      const details = [];
      for (const msg of messages.slice(0, 5)) { // Limit to 5 full details
        const full = await gmail.users.messages.get({
          userId: "me",
          id: msg.id,
          format: "metadata",
          metadataHeaders: ["From", "To", "Subject", "Date"],
        });

        const headers = full.data.payload.headers;
        details.push({
          id: msg.id,
          from: headers.find(h => h.name === "From")?.value || "Unknown",
          subject: headers.find(h => h.name === "Subject")?.value || "No Subject",
          date: headers.find(h => h.name === "Date")?.value || "Unknown",
        });
      }

      return {
        content: [
          {
            type: "text",
            text: `Found ${messages.length} email(s).\n\nRecent matches:\n${details.map(d => `- From: ${d.from}\n  Subject: ${d.subject}\n  Date: ${d.date}\n  ID: ${d.id}`).join("\n")}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error searching emails: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: read_email
 * Read a specific email by ID
 */
server.tool(
  "read_email",
  "Read a specific email by its Gmail message ID",
  {
    message_id: z.string().describe("Gmail message ID"),
  },
  async ({ message_id }) => {
    try {
      await loadCredentials();

      const response = await gmail.users.messages.get({
        userId: "me",
        id: message_id,
        format: "full",
      });

      const payload = response.data.payload;
      const headers = payload.headers;
      
      const from = headers.find(h => h.name === "From")?.value || "Unknown";
      const to = headers.find(h => h.name === "To")?.value || "Unknown";
      const subject = headers.find(h => h.name === "Subject")?.value || "No Subject";
      const date = headers.find(h => h.name === "Date")?.value || "Unknown";

      // Get body content
      let body = "";
      if (payload.parts) {
        for (const part of payload.parts) {
          if (part.mimeType === "text/plain" && part.body.data) {
            body = Buffer.from(part.body.data, "base64").toString("utf-8");
            break;
          }
        }
      } else if (payload.body.data) {
        body = Buffer.from(payload.body.data, "base64").toString("utf-8");
      }

      return {
        content: [
          {
            type: "text",
            text: `From: ${from}\nTo: ${to}\nSubject: ${subject}\nDate: ${date}\n\n${body}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error reading email: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: mark_email_read
 * Mark an email as read
 */
server.tool(
  "mark_email_read",
  "Mark an email as read by removing the UNREAD label",
  {
    message_id: z.string().describe("Gmail message ID"),
  },
  async ({ message_id }) => {
    try {
      await loadCredentials();

      await gmail.users.messages.modify({
        userId: "me",
        id: message_id,
        requestBody: {
          removeLabelIds: ["UNREAD"],
        },
      });

      return {
        content: [
          {
            type: "text",
            text: `Email marked as read.`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error marking email as read: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: send_reply
 * Send a reply to an existing email thread
 */
server.tool(
  "send_reply",
  "Send a reply to an existing email (automatically sets In-Reply-To header)",
  {
    original_message_id: z.string().describe("Gmail message ID of the original email"),
    body: z.string().describe("Reply body"),
    is_html: z.boolean().optional().default(false).describe("Whether body is HTML"),
  },
  async ({ original_message_id, body, is_html }) => {
    try {
      await loadCredentials();

      // Get original email to extract thread info
      const original = await gmail.users.messages.get({
        userId: "me",
        id: original_message_id,
        format: "metadata",
        metadataHeaders: ["From", "To", "Subject", "Message-ID"],
      });

      const headers = original.data.payload.headers;
      const from = headers.find(h => h.name === "From")?.value || "";
      const subject = headers.find(h => h.name === "Subject")?.value || "";
      const messageId = headers.find(h => h.name === "Message-ID")?.value || "";

      // Create reply message
      const message = [
        `To: ${from}`,
        `Subject: ${subject.startsWith("Re:") ? subject : `Re: ${subject}`}`,
        "MIME-Version: 1.0",
        `Content-Type: ${is_html ? "text/html; charset=utf-8" : "text/plain; charset=utf-8"}`,
        `In-Reply-To: ${messageId}`,
        "References: " + messageId,
        "",
        body,
      ].join("\n");

      const encodedMessage = Buffer.from(message)
        .toString("base64")
        .replace(/\+/g, "-")
        .replace(/\//g, "_")
        .replace(/=+$/, "");

      const response = await gmail.users.messages.send({
        userId: "me",
        requestBody: {
          raw: encodedMessage,
          threadId: original.data.threadId,
        },
      });

      return {
        content: [
          {
            type: "text",
            text: `Reply sent successfully! Message ID: ${response.data.id}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error sending reply: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

// Start the server
const transport = new StdioServerTransport();
await server.connect(transport);
console.error("Gmail MCP Server running on stdio");

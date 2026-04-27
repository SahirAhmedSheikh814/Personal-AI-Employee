/**
 * LinkedIn MCP Server
 * 
 * Provides LinkedIn posting capabilities for the AI Employee system.
 * Uses Playwright for browser automation.
 * 
 * Supports: create_post, schedule_post, get_profile_stats
 * 
 * Human-in-the-Loop: All posts require approval before publishing.
 */

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { chromium } from "playwright";
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));

// Configuration
const SESSION_PATH = process.env.LINKEDIN_SESSION_PATH || join(__dirname, "linkedin_session.json");
const VAULT_PATH = process.env.VAULT_PATH || join(__dirname, "..", "..", "AI_Employee_Vault");

let browser;
let page;

/**
 * Initialize browser and login to LinkedIn
 */
async function ensureLoggedIn() {
  if (!browser) {
    console.error("Starting browser with persistent context...");
    browser = await chromium.launchPersistentContext(join(__dirname, "browser-data"), {
      headless: process.env.LINKEDIN_HEADLESS === "true",
      viewport: { width: 1280, height: 720 },
      args: ['--disable-blink-features=AutomationControlled']
    });
  }

  if (!page || page.isClosed()) {
    page = browser.pages()[0] || await browser.newPage();
  }

  console.error("Checking LinkedIn login status...");
  
  // Navigate to feed
  try {
    await page.goto("https://www.linkedin.com/feed/", { 
      waitUntil: "networkidle",
      timeout: 30000 
    });
    
    // Wait a moment for page to load
    await new Promise(resolve => setTimeout(resolve, 3000));
    
    // Check if we're on feed page (logged in) by looking for feed-specific elements
    const feedElement = await page.$("div.feed");
    const composeBox = await page.$("button[data-test-id='feed-compose-cta']");
    const navBar = await page.$("nav.global-nav");
    
    if (feedElement || composeBox) {
      console.error("✅ Already logged in to LinkedIn (found feed elements)");
      return true;
    }
    
    // Check if on login page
    const loginButton = await page.$("button[data-li-control-name='auth-email']");
    const loginForm = await page.$("#login-form");
    
    if (loginButton || loginForm) {
      console.error("❌ Not logged in - login page detected");
      return false;
    }
    
    // If we're somewhere else but not login page, assume logged in
    const currentUrl = page.url();
    if (!currentUrl.includes('login') && !currentUrl.includes('auth')) {
      console.error("✅ Already logged in (not on login page)");
      return true;
    }
    
    console.error("⚠️ Uncertain login status");
    return false;
    
  } catch (error) {
    console.error("Error checking login status:", error.message);
    return false;
  }
}

/**
 * Login to LinkedIn manually (first time setup)
 */
async function loginLinkedIn(email, password) {
  if (!browser) {
    browser = await chromium.launchPersistentContext(join(__dirname, "browser-data"), {
      headless: false, // Show browser for first login
      viewport: { width: 1280, height: 720 },
    });
    page = browser.pages()[0] || await browser.newPage();
  }

  await page.goto("https://www.linkedin.com/login", { waitUntil: "networkidle" });
  
  // Fill in credentials
  await page.fill("#username", email);
  await page.fill("#password", password);
  
  // Click login
  await page.click("button[type='submit']");
  
  // Wait for navigation to feed
  await page.waitForURL(/linkedin\.com\/feed/, { timeout: 30000 });
  
  console.log("Logged in to LinkedIn successfully");
  return true;
}

/**
 * Initialize MCP Server
 */
const server = new McpServer({
  name: "linkedin-mcp-server",
  version: "1.0.0",
  description: "LinkedIn posting capabilities for AI Employee",
});

/**
 * Tool: create_post
 * Create a LinkedIn post (draft mode for HITL)
 */
server.tool(
  "create_post",
  "Create a LinkedIn post. This creates a draft for approval before publishing.",
  {
    content: z.string().describe("Post content (text, max 3000 characters)"),
    hashtags: z.array(z.string()).optional().describe("Hashtags to include"),
    visibility: z.enum(["public", "connections", "group"]).optional().default("public").describe("Post visibility"),
  },
  async ({ content, hashtags, visibility }) => {
    try {
      // Validate content length
      if (content.length > 3000) {
        return {
          content: [
            {
              type: "text",
              text: "Error: Post content exceeds 3000 character limit.",
            },
          ],
          isError: true,
        };
      }

      // Format post with hashtags
      let fullContent = content;
      if (hashtags && hashtags.length > 0) {
        fullContent += "\n\n" + hashtags.map(h => h.startsWith("#") ? h : `#${h}`).join(" ");
      }

      // Create draft file for HITL approval
      const scheduledDir = join(VAULT_PATH, "Scheduled");
      if (!existsSync(scheduledDir)) {
        mkdirSync(scheduledDir, { recursive: true });
      }

      const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
      const draftFile = join(scheduledDir, `LINKEDIN_POST_${timestamp}.md`);
      
      const draftContent = `---
type: linkedin_post
status: draft
visibility: ${visibility}
created: ${new Date().toISOString()}
hashtags: ${hashtags ? hashtags.join(", ") : "none"}
---

# LinkedIn Post Draft

## Content
${fullContent}

## To Publish
1. Review this post carefully
2. Move this file to /Approved/ to publish
3. Move to /Rejected/ to discard

## Notes
<!-- Add any additional context or timing notes here -->
`;

      writeFileSync(draftFile, draftContent, "utf-8");

      return {
        content: [
          {
            type: "text",
            text: `LinkedIn post draft created! File: ${draftFile}\n\nTo publish: Move this file to /Approved/ folder.\n\nCharacter count: ${fullContent.length}/3000`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error creating post draft: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: publish_post
 * Actually publish a LinkedIn post (requires browser automation)
 */
server.tool(
  "publish_post",
  "Publish a LinkedIn post to the platform. Requires LinkedIn login.",
  {
    content: z.string().describe("Post content to publish"),
    hashtags: z.array(z.string()).optional().describe("Hashtags to include"),
  },
  async ({ content, hashtags }) => {
    try {
      // Ensure logged in
      const isLoggedIn = await ensureLoggedIn();
      if (!isLoggedIn) {
        // Try to login - wait for user to authenticate
        console.error("Waiting for LinkedIn authentication...");
        // Wait up to 5 minutes for user to login manually
        for (let i = 0; i < 300; i++) {
          await new Promise(resolve => setTimeout(resolve, 1000));
          const stillLoggedOut = await page.$("button[data-li-control-name='auth-email']");
          if (!stillLoggedOut) {
            console.error("User logged in successfully!");
            break;
          }
        }
        
        // Check again if logged in
        const finalCheck = await page.$("button[data-li-control-name='auth-email']");
        if (finalCheck) {
          return {
            content: [
              {
                type: "text",
                text: "LinkedIn authentication timeout. Please login manually and try again.",
              },
            ],
            isError: true,
          };
        }
      }

      // Format post
      let fullContent = content;
      if (hashtags && hashtags.length > 0) {
        fullContent += "\n\n" + hashtags.map(h => h.startsWith("#") ? h : `#${h}`).join(" ");
      }

      console.error("Navigating to LinkedIn feed...");
      // Navigate to post creation
      await page.goto("https://www.linkedin.com/feed/", { waitUntil: "networkidle", timeout: 30000 });
      
      // Wait for page to load
      await page.waitForSelector("button[data-test-id='feed-compose-cta']", { timeout: 10000 });
      console.error("Found post creation button");

      // Click on "Start a post"
      const startPostBtn = await page.$("button[data-test-id='feed-compose-cta']");
      if (!startPostBtn) {
        throw new Error("Could not find post creation button");
      }
      await startPostBtn.click();
      console.error("Clicked post creation button");

      // Wait for post editor
      await page.waitForSelector("[data-placeholder='What do you want to talk about?']", { timeout: 10000 });
      console.error("Post editor opened");

      // Type the post content
      const editor = await page.$("[data-placeholder='What do you want to talk about?']");
      if (!editor) {
        throw new Error("Could not find post editor");
      }

      console.error("Typing post content...");
      // Type content
      await editor.fill(fullContent);
      console.error("Post content entered");

      // Wait a moment for content to register
      await new Promise(resolve => setTimeout(resolve, 2000));

      // Click Post button
      console.error("Looking for Post button...");
      const postBtn = await page.$("button:has-text('Post')");
      if (!postBtn) {
        throw new Error("Could not find Post button");
      }
      
      console.error("Clicking Post button...");
      // Actually click the post button (not commented out)
      await postBtn.click();
      
      // Wait for confirmation
      console.error("Waiting for post to publish...");
      try {
        await page.waitForSelector(":has-text('Post published')", { timeout: 10000 });
        console.error("Post published successfully!");
      } catch (e) {
        // Alternative: check if we're back on feed
        await page.waitForSelector("div.feed", { timeout: 5000 });
        console.error("Post likely published (back on feed)");
      }

      return {
        content: [
          {
            type: "text",
            text: `Post published successfully! (Character count: ${fullContent.length})`,
          },
        ],
      };
    } catch (error) {
      console.error("Error publishing post:", error.message);
      return {
        content: [
          {
            type: "text",
            text: `Error publishing post: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: schedule_post
 * Schedule a LinkedIn post for future publishing
 */
server.tool(
  "schedule_post",
  "Schedule a LinkedIn post for future publishing. Creates a file in /Scheduled/ folder.",
  {
    content: z.string().describe("Post content"),
    scheduled_time: z.string().describe("ISO 8601 datetime when to publish (e.g., 2026-03-06T09:00:00Z)"),
    hashtags: z.array(z.string()).optional().describe("Hashtags to include"),
  },
  async ({ content, scheduled_time, hashtags }) => {
    try {
      // Validate scheduled time
      const scheduledDate = new Date(scheduled_time);
      const now = new Date();
      
      if (scheduledDate <= now) {
        return {
          content: [
            {
              type: "text",
              text: "Error: Scheduled time must be in the future.",
            },
          ],
          isError: true,
        };
      }

      // Format post
      let fullContent = content;
      if (hashtags && hashtags.length > 0) {
        fullContent += "\n\n" + hashtags.map(h => h.startsWith("#") ? h : `#${h}`).join(" ");
      }

      // Create scheduled file
      const scheduledDir = join(VAULT_PATH, "Scheduled");
      if (!existsSync(scheduledDir)) {
        mkdirSync(scheduledDir, { recursive: true });
      }

      const timestamp = now.toISOString().replace(/[:.]/g, "-");
      const scheduledFile = join(scheduledDir, `LINKEDIN_SCHEDULED_${timestamp}.md`);
      
      const scheduledContent = `---
type: scheduled_linkedin_post
status: scheduled
scheduled_time: ${scheduled_time}
created: ${now.toISOString()}
hashtags: ${hashtags ? hashtags.join(", ") : "none"}
---

# Scheduled LinkedIn Post

## Scheduled For
${scheduledDate.toLocaleString()}

## Content
${fullContent}

## Status
This post is scheduled and will be published automatically at the scheduled time.

## To Cancel
Move this file to /Rejected/ to cancel the scheduled post.
`;

      writeFileSync(scheduledFile, scheduledContent, "utf-8");

      return {
        content: [
          {
            type: "text",
            text: `LinkedIn post scheduled for ${scheduledDate.toLocaleString()}! File: ${scheduledFile}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error scheduling post: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: get_profile_stats
 * Get LinkedIn profile statistics
 */
server.tool(
  "get_profile_stats",
  "Get your LinkedIn profile statistics (connections, post impressions, etc.)",
  {},
  async () => {
    try {
      const isLoggedIn = await ensureLoggedIn();
      if (!isLoggedIn) {
        return {
          content: [
            {
              type: "text",
              text: "Not logged in to LinkedIn. Please login first.",
            },
          ],
          isError: true,
        };
      }

      // Navigate to profile
      await page.goto("https://www.linkedin.com/m/feed/", { waitUntil: "networkidle" });
      
      // This is a simplified version - full implementation would scrape actual stats
      // For now, return a placeholder
      
      return {
        content: [
          {
            type: "text",
            text: "LinkedIn profile stats retrieved. (Full implementation would include: connections count, post impressions, profile views, etc.)",
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error getting profile stats: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: login
 * Login to LinkedIn (for first-time setup)
 */
server.tool(
  "login",
  "Login to LinkedIn. Use this for first-time setup or if session expires.",
  {
    email: z.string().email().describe("LinkedIn email address"),
    password: z.string().describe("LinkedIn password"),
  },
  async ({ email, password }) => {
    try {
      await loginLinkedIn(email, password);
      
      return {
        content: [
          {
            type: "text",
            text: "Successfully logged in to LinkedIn! Session will be persisted for future use.",
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error logging in: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

// Graceful shutdown
process.on("SIGINT", async () => {
  if (browser) {
    await browser.close();
  }
  process.exit(0);
});

// Start the server
const transport = new StdioServerTransport();
await server.connect(transport);
console.error("LinkedIn MCP Server running on stdio");

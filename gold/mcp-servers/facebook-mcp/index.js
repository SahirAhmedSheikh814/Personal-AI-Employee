/**
 * Facebook MCP Server
 *
 * Provides Facebook posting capabilities for the AI Employee system.
 * Uses Facebook Graph API for all operations.
 *
 * Supports: create_post, publish_post, schedule_post, get_page_stats, monitor_comments, monitor_messages
 *
 * Human-in-the-Loop: All posts require approval before publishing.
 * Gold Tier: Also monitors incoming comments and messages for lead detection.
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
const FACEBOOK_ACCESS_TOKEN = process.env.FACEBOOK_ACCESS_TOKEN;
const FACEBOOK_APP_ID = process.env.FACEBOOK_APP_ID;
const FACEBOOK_APP_SECRET = process.env.FACEBOOK_APP_SECRET;
const FACEBOOK_PAGE_ID = process.env.FACEBOOK_PAGE_ID || "me";
const FACEBOOK_API_VERSION = process.env.FACEBOOK_API_VERSION || "v19.0";

const VAULT_PATH = process.env.VAULT_PATH || join(__dirname, "..", "..", "AI_Employee_Vault");
const GRAPH_API_BASE = `https://graph.facebook.com/${FACEBOOK_API_VERSION}`;

// Validate configuration
if (!FACEBOOK_ACCESS_TOKEN) {
  console.error("⚠️  FACEBOOK_ACCESS_TOKEN not set in .env file");
  console.error("Please configure your Facebook credentials in .env");
}

/**
 * Make a Graph API request
 */
async function graphAPIRequest(endpoint, method = "GET", data = {}) {
  try {
    const url = `${GRAPH_API_BASE}/${endpoint}`;
    const params = {
      access_token: FACEBOOK_ACCESS_TOKEN,
      ...data
    };

    const response = await axios({
      method,
      url,
      params,
      headers: {
        "Content-Type": "application/json"
      }
    });

    return response.data;
  } catch (error) {
    if (error.response) {
      console.error(`Graph API Error: ${error.response.status} - ${JSON.stringify(error.response.data)}`);
      throw new Error(`Facebook API Error: ${error.response.data.error?.message || error.response.statusText}`);
    }
    throw error;
  }
}

/**
 * Initialize MCP Server
 */
const server = new McpServer({
  name: "facebook-mcp-server",
  version: "1.0.0",
  description: "Facebook Graph API capabilities for AI Employee - Gold Tier",
});

/**
 * Tool: create_post
 * Create a Facebook post (draft mode for HITL)
 */
server.tool(
  "create_post",
  "Create a Facebook post. This creates a draft for approval before publishing.",
  {
    content: z.string().describe("Post content (text)"),
    hashtags: z.array(z.string()).optional().describe("Hashtags to include"),
    link: z.string().optional().describe("Optional link URL to include"),
    image_url: z.string().optional().describe("Optional image URL"),
  },
  async ({ content, hashtags, link, image_url }) => {
    try {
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
      const draftFile = join(scheduledDir, `FACEBOOK_POST_${timestamp}.md`);

      const draftContent = `---
type: facebook_post
status: draft
created: ${new Date().toISOString()}
hashtags: ${hashtags ? hashtags.join(", ") : "none"}
link: ${link || "none"}
image_url: ${image_url || "none"}
---

# Facebook Post Draft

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
            text: `Facebook post draft created! File: ${draftFile}\n\nTo publish: Move this file to /Approved/ folder.\n\nCharacter count: ${fullContent.length}`,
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
 * Actually publish a Facebook post via Graph API
 */
server.tool(
  "publish_post",
  "Publish a Facebook post to the page via Graph API. Requires valid access token.",
  {
    content: z.string().describe("Post content to publish"),
    hashtags: z.array(z.string()).optional().describe("Hashtags to include"),
    link: z.string().optional().describe("Optional link URL"),
    image_url: z.string().optional().describe("Optional image URL"),
  },
  async ({ content, hashtags, link, image_url }) => {
    try {
      if (!FACEBOOK_ACCESS_TOKEN) {
        throw new Error("Facebook access token not configured. Please set FACEBOOK_ACCESS_TOKEN in .env");
      }

      // Format post
      let fullContent = content;
      if (hashtags && hashtags.length > 0) {
        fullContent += "\n\n" + hashtags.map(h => h.startsWith("#") ? h : `#${h}`).join(" ");
      }

      // Prepare post data
      const postData = {
        message: fullContent
      };

      if (link) {
        postData.link = link;
      }

      if (image_url) {
        postData.url = image_url;
      }

      console.error(`Publishing to Facebook page: ${FACEBOOK_PAGE_ID}`);
      console.error(`Post content length: ${fullContent.length} characters`);

      // Publish to Facebook
      const response = await graphAPIRequest(
        `${FACEBOOK_PAGE_ID}/feed`,
        "POST",
        postData
      );

      if (response && response.id) {
        console.error(`✅ Post published successfully! Post ID: ${response.id}`);

        return {
          content: [
            {
              type: "text",
              text: `Post published successfully! Post ID: ${response.id}\n\nCharacter count: ${fullContent.length}`,
            },
          ],
        };
      } else {
        throw new Error("No post ID returned from Facebook");
      }
    } catch (error) {
      console.error("Error publishing post:", error.message);
      // Check for detailed Axios error information
      if (error.response && error.response.data) {
        const fbError = error.response.data.error;
        const errorMessage = `Facebook API Error: ${fbError.message} (Code: ${fbError.code}, Type: ${fbError.type})`;
        console.error(errorMessage);
        return {
          content: [{ type: "text", text: errorMessage }],
          isError: true,
        };
      }
      // Fallback for other types of errors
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
 * Schedule a Facebook post for future publishing
 */
server.tool(
  "schedule_post",
  "Schedule a Facebook post for future publishing. Creates a file in /Scheduled/ folder.",
  {
    content: z.string().describe("Post content"),
    scheduled_time: z.string().describe("ISO 8601 datetime when to publish (e.g., 2026-03-06T09:00:00)"),
    hashtags: z.array(z.string()).optional().describe("Hashtags to include"),
    link: z.string().optional().describe("Optional link URL"),
  },
  async ({ content, scheduled_time, hashtags, link }) => {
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
      const scheduledFile = join(scheduledDir, `FACEBOOK_SCHEDULED_${timestamp}.md`);

      const scheduledContent = `---
type: scheduled_facebook_post
status: scheduled
scheduled_time: ${scheduled_time}
created: ${now.toISOString()}
hashtags: ${hashtags ? hashtags.join(", ") : "none"}
link: ${link || "none"}
---

# Scheduled Facebook Post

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
            text: `Facebook post scheduled for ${scheduledDate.toLocaleString()}! File: ${scheduledFile}`,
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
 * Tool: get_page_stats
 * Get Facebook page statistics
 */
server.tool(
  "get_page_stats",
  "Get your Facebook page statistics (likes, followers, post engagement, etc.)",
  {},
  async () => {
    try {
      if (!FACEBOOK_ACCESS_TOKEN) {
        throw new Error("Facebook access token not configured");
      }

      // Get page insights
      const response = await graphAPIRequest(
        `${FACEBOOK_PAGE_ID}`,
        "GET",
        {
          fields: "name,fan_count,followers_count,engagement_count,about,website"
        }
      );

      return {
        content: [
          {
            type: "text",
            text: `Facebook Page Stats:\n\nPage: ${response.name || "Unknown"}\nFollowers: ${response.fan_count || "N/A"}\nEngagement: ${response.engagement_count || "N/A"}\nAbout: ${response.about || "N/A"}\nWebsite: ${response.website || "N/A"}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error getting page stats: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: monitor_comments
 * Monitor recent comments on Facebook posts
 */
server.tool(
  "monitor_comments",
  "Get recent comments on Facebook posts. Returns comments from the last hour.",
  {
    post_id: z.string().optional().describe("Specific post ID to monitor (optional, monitors all posts if not provided)"),
    limit: z.number().optional().default(50).describe("Maximum number of comments to return"),
  },
  async ({ post_id, limit }) => {
    try {
      if (!FACEBOOK_ACCESS_TOKEN) {
        throw new Error("Facebook access token not configured");
      }

      let comments = [];

      if (post_id) {
        // Get comments for specific post
        const response = await graphAPIRequest(
          `${post_id}/comments`,
          "GET",
          {
            fields: "id,from,message,created_time,like_count",
            limit: limit
          }
        );

        comments = response.data || [];
      } else {
        // Get recent posts first, then their comments
        const postsResponse = await graphAPIRequest(
          `${FACEBOOK_PAGE_ID}/posts`,
          "GET",
          {
            fields: "id,message,created_time",
            limit: 10
          }
        );

        const posts = postsResponse.data || [];

        // Get comments for each post
        for (const post of posts.slice(0, 5)) {
          try {
            const commentsResponse = await graphAPIRequest(
              `${post.id}/comments`,
              "GET",
              {
                fields: "id,from,message,created_time,like_count",
                limit: Math.ceil(limit / 5)
              }
            );

            if (commentsResponse.data) {
              comments = comments.concat(commentsResponse.data);
            }
          } catch (err) {
            console.error(`Error getting comments for post ${post.id}:`, err.message);
          }
        }
      }

      if (comments.length === 0) {
        return {
          content: [
            {
              type: "text",
              text: "No recent comments found.",
            },
          ],
        };
      }

      // Format comments
      const formattedComments = comments.map(comment => {
        const fromName = comment.from?.name || "Unknown";
        const message = comment.message || "No message";
        const createdTime = comment.created_time || "Unknown";
        const likes = comment.like_count || 0;

        return `- **${fromName}** (${createdTime}) [${likes} likes]\n  "${message}"`;
      }).join("\n\n");

      return {
        content: [
          {
            type: "text",
            text: `Found ${comments.length} recent comment(s):\n\n${formattedComments}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error monitoring comments: ${error.message}`,
          },
        ],
        isError: true,
      };
    }
  }
);

/**
 * Tool: monitor_messages
 * Monitor recent direct messages/conversations on Facebook
 */
server.tool(
  "monitor_messages",
  "Get recent direct messages from Facebook Messenger conversations.",
  {
    limit: z.number().optional().default(20).describe("Maximum number of messages to return"),
  },
  async ({ limit }) => {
    try {
      if (!FACEBOOK_ACCESS_TOKEN) {
        throw new Error("Facebook access token not configured");
      }

      // Note: Facebook Messenger API requires page access token and specific permissions
      // This implementation uses the conversations endpoint if available
      const response = await graphAPIRequest(
        `me/conversations`,
        "GET",
        {
          fields: "id,snippet,updated_time,participants",
          limit: limit
        }
      );

      const conversations = response.data || [];

      if (conversations.length === 0) {
        return {
          content: [
            {
              type: "text",
              text: "No recent messages found. Note: Facebook Messenger API requires page access token with messaging permissions.",
            },
          ],
        };
      }

      // Format conversations
      const formattedConversations = conversations.map(conv => {
        const snippet = conv.snippet || "No preview";
        const updatedTime = conv.updated_time || "Unknown";
        const participantCount = conv.participants?.data?.length || 0;

        return `- **Updated:** ${updatedTime}\n  **Participants:** ${participantCount}\n  **Message:** "${snippet}"`;
      }).join("\n\n");

      return {
        content: [
          {
            type: "text",
            text: `Found ${conversations.length} recent conversation(s):\n\n${formattedConversations}`,
          },
        ],
      };
    } catch (error) {
      // Messenger API may not be available - return helpful message
      return {
        content: [
          {
            type: "text",
            text: `Note: Facebook Messenger API requires page access token with messaging_permissions.\n\nError: ${error.message}\n\nTo enable: Configure your Facebook app with Messenger product and grant necessary permissions.`,
          },
        ],
      };
    }
  }
);

/**
 * Tool: detect_leads
 * Analyze comments and messages for potential leads
 */
server.tool(
  "detect_leads",
  "Analyze recent comments and messages to identify potential business leads. Looks for keywords like 'interested', 'pricing', 'contact', 'buy', 'purchase', 'service', 'help'.",
  {
    time_window_hours: z.number().optional().default(24).describe("Time window to analyze (hours)"),
  },
  async ({ time_window_hours }) => {
    try {
      if (!FACEBOOK_ACCESS_TOKEN) {
        throw new Error("Facebook access token not configured");
      }

      const leadKeywords = ["interested", "pricing", "price", "cost", "contact", "buy", "purchase", "service", "help", "how", "more info", "tell me more", "quote"];
      const cutoffTime = new Date(Date.now() - time_window_hours * 60 * 60 * 1000);

      let leads = [];

      // Get recent posts and their comments
      const postsResponse = await graphAPIRequest(
        `${FACEBOOK_PAGE_ID}/posts`,
        "GET",
        {
          fields: "id,message,created_time",
          limit: 20
        }
      );

      const posts = postsResponse.data || [];

      for (const post of posts) {
        const postTime = new Date(post.created_time);
        if (postTime < cutoffTime) continue;

        try {
          const commentsResponse = await graphAPIRequest(
            `${post.id}/comments`,
            "GET",
            {
              fields: "id,from,message,created_time",
              limit: 100
            }
          );

          const comments = commentsResponse.data || [];

          for (const comment of comments) {
            const commentTime = new Date(comment.created_time);
            if (commentTime < cutoffTime) continue;

            const message = (comment.message || "").toLowerCase();
            const isLead = leadKeywords.some(keyword => message.includes(keyword));

            if (isLead) {
              leads.push({
                type: "comment",
                post_id: post.id,
                comment_id: comment.id,
                from: comment.from?.name || "Unknown",
                message: comment.message,
                created_time: comment.created_time,
                post_context: post.message?.substring(0, 100) || "No context"
              });
            }
          }
        } catch (err) {
          console.error(`Error analyzing comments for post ${post.id}:`, err.message);
        }
      }

      if (leads.length === 0) {
        return {
          content: [
            {
              type: "text",
              text: `No potential leads found in the last ${time_window_hours} hours.`,
            },
          ],
        };
      }

      // Format leads
      const formattedLeads = leads.map(lead => {
        return `**🎯 Potential Lead Detected**\n- **Name:** ${lead.from}\n- **Type:** ${lead.type}\n- **Message:** "${lead.message}"\n- **Time:** ${lead.created_time}\n- **Post Context:** ${lead.post_context}\n- **Action:** Create invoice or follow-up`;
      }).join("\n\n");

      return {
        content: [
          {
            type: "text",
            text: `Found ${leads.length} potential lead(s) in the last ${time_window_hours} hour(s):\n\n${formattedLeads}`,
          },
        ],
      };
    } catch (error) {
      return {
        content: [
          {
            type: "text",
            text: `Error detecting leads: ${error.message}`,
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
console.error("Facebook MCP Server running on stdio");
console.error(`Facebook API Version: ${FACEBOOK_API_VERSION}`);
console.error(`Page ID: ${FACEBOOK_PAGE_ID}`);

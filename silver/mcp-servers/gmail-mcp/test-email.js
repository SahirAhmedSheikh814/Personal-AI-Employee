// Test script to verify Gmail MCP email sending
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { spawn } from "child_process";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function testSendEmail() {
    const gmailMcpPath = path.join(__dirname, "index.js");
    
    console.log("Starting Gmail MCP server...");
    const mcpProcess = spawn("node", [gmailMcpPath], {
        stdio: ['pipe', 'pipe', 'pipe']
    });
    
    mcpProcess.stderr.on('data', (data) => {
        console.log("MCP Server:", data.toString());
    });
    
    const transport = new StdioClientTransport({
        process: mcpProcess
    });
    
    const client = new Client({
        name: "email-tester",
        version: "1.0.0"
    });
    
    console.log("Connecting to MCP server...");
    await client.connect(transport);
    
    console.log("Listing available tools...");
    const tools = await client.listTools();
    console.log("Available tools:", tools.tools.map(t => t.name).join(", "));
    
    console.log("\nSending test email...");
    const result = await client.callTool({
        name: "send_email",
        arguments: {
            to: "sahirahmedsheikh5@gmail.com",
            subject: "Test Email from MCP",
            body: "This is a test email sent via the Gmail MCP server.\n\nIf you receive this, the integration is working!\n\nBest regards,\nAI Employee",
            is_html: false
        }
    });
    
    console.log("Result:", JSON.stringify(result, null, 2));
    
    await client.close();
    mcpProcess.kill();
    
    console.log("\nTest complete!");
}

testSendEmail().catch(err => {
    console.error("ERROR:", err.message);
    console.error(err.stack);
    process.exit(1);
});

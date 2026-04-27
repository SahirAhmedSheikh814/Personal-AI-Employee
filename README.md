
# Personal AI Employee: An Autonomous Digital FTE

**Tagline:** *Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.*

**Author:** Sahir Ahmed Sheikh

Welcome to the Personal AI Employee project, an ambitious initiative to build a fully autonomous "Digital Full-Time Equivalent" (FTE). This system is designed to act as a proactive assistant, capable of managing personal and business affairs 24/7. By leveraging powerful reasoning engines like **Gemini** and **Qwen Code**, this project transforms the concept of an AI assistant from a reactive tool into a persistent, autonomous partner.

The core philosophy is **local-first and privacy-focused**. Your data and operations are managed within a local [Obsidian](https://obsidian.md/) vault, which serves as the AI's primary memory and your management dashboard.

---

## 🏛️ Core Architecture

The system is designed with a clear separation of concerns, mimicking a human employee's cognitive process: Perception → Reasoning → Action.

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Perception    │────▶│   Reasoning      │────▶│   Action        │
│   (Watchers)    │     │ (Gemini/Qwen)    │     │  (MCP Servers)  │
└─────────────────┘     └──────────────────┘     └─────────────────┘
         │                      │                      │
         └───────────────┐      │      ┌───────────────┘
                         ▼      ▼      ▼
                    ┌──────────────────────┐
                    │   Obsidian Vault     │
                    │  (Memory/Dashboard)  │
                    └──────────────────────┘
```

-   **🧠 The Brain (Reasoning):** **Gemini** and **Qwen Code** act as the central reasoning engines, capable of complex problem-solving, planning, and task execution.
-   **🗂️ The Memory (Obsidian):** A local Obsidian vault serves as the AI's long-term memory, knowledge base, and the primary user interface for monitoring and interaction.
-   **👀 The Senses (Watchers):** A suite of lightweight Python scripts act as "watchers," constantly monitoring external sources like Gmail, file systems, and social media for new events and data.
-   **✋ The Hands (MCP Servers):** [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) servers provide the agent with the "hands" to perform actions in the real world, such as sending emails, posting to social media, or interacting with web services.
-   **🧑‍⚖️ Human-in-the-Loop (HITL):** For sensitive actions like making payments or sending critical communications, the system enforces a strict approval workflow. The agent prepares the action and parks it in a designated folder, awaiting your explicit approval before execution.

---

## 🌟 Tiered Implementation

This repository is structured into three progressive tiers, each contained within its own folder. This approach allows for a gradual and comprehensible journey from a basic functional agent to a sophisticated, fully integrated digital employee.

| Tier | Folder | Status | Description |
| :--- | :--- | :---: | :--- |
| 🥉 **Bronze** | `/bronze` | ✅ Completed | **Foundational Assistant.** Establishes the core architecture with an Obsidian vault, a basic file watcher, and the ability for the AI to read from and write to the local file system. |
| 🥈 **Silver** | `/silver` | ✅ Completed | **Functional Assistant.** Introduces more complex capabilities, including multiple watchers (e.g., Gmail, LinkedIn), MCP servers for external actions, a Human-in-the-Loop (HITL) approval workflow, and post scheduling. |
| 🥇 **Gold** | `/gold` | ✅ Completed | **Autonomous Employee.** Represents the full vision, with deep integration into business systems like Odoo (ERP), advanced social media management (Facebook), and a persistent orchestration loop that keeps the agent working autonomously. |

---

## 🚀 Getting Started

To get started, navigate into the directory of the tier you wish to explore. Each folder is a self-contained project with its own detailed `README.md` and setup instructions.

For the full experience, it is recommended to start with the **Gold** tier.

```bash
# For the complete, autonomous agent experience
cd gold
```

Inside each tier's directory, you will find specific instructions for installation, configuration, and execution.

---

## 🔧 Command Reference

The following commands are common across the project tiers. Please refer to the README within each tier's folder for more specific usage.

| Command | Purpose |
|---------|---------|
| `python scripts/filesystem_watcher.py AI_Employee_Vault` | Start file watcher |
| `python scripts/gmail_watcher.py AI_Employee_Vault` | Start Gmail watcher |
| `python scripts/linkedin_watcher.py AI_Employee_Vault` | Start LinkedIn watcher |
| `python scripts/facebook_watcher.py AI_Employee_Vault` | **(Gold)** Start Facebook watcher |
| `python scripts/orchestrator.py AI_Employee_Vault` | Start orchestrator (auto-triggers Gemini) |
| `python scripts/generate_linkedin_post.py "prompt"` | Generate LinkedIn post with prompt |
| `python scripts/generate_facebook_post.py "prompt"`| **(Gold)** Generate Facebook post |
| `cd odoo && docker-compose up -d` | **(Gold)** Start Odoo ERP system |
| `Ctrl+C` | Stop running script |
| `start /B python ...` | Run in background (Windows) |

---

## ⚖️ Ethics & Responsible Automation

With great automation comes great responsibility. This project is built with safety and accountability as core principles.

-   **Human Accountability:** You are ultimately responsible for the actions of your AI Employee. The system is a tool that acts on your behalf.
-   **Transparency:** All actions are logged for audit, and the system is designed to be observable through the Obsidian dashboard.
-   **Safety:** The Human-in-the-Loop (HITL) workflow is mandatory for sensitive operations, ensuring you always have the final say.

Regular oversight is not just recommended—it is an essential part of using this system responsibly.

---

## 📄 License

This hackathon is licensed under the MIT License.  
You are free to use, modify, and distribute this project with proper attribution.
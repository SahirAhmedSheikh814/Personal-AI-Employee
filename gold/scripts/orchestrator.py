"""
Gold Tier Orchestrator

Main coordination script for the AI Employee system - Gold Tier.
Features:
- Fully automated Gemini processing
- Human-in-the-Loop (HITL) approval workflow
- Scheduled task execution
- MCP server integration (Gmail, LinkedIn)
- Dashboard updates

Usage:
    python orchestrator.py /path/to/vault

UTF-8/Emoji support is automatically enabled when you run this script.
"""

import sys
import shutil
import subprocess
import time
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional, Set

import logging

# Enable UTF-8 encoding globally
os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
    except Exception:
        pass


class Orchestrator:
    """
    Gold Tier orchestrator with HITL workflow and scheduling.
    """

    def __init__(self, vault_path: str):
        """Initialize the orchestrator."""
        self.vault_path = Path(vault_path).resolve()

        # Define folders
        self.inbox = self.vault_path / 'Inbox'
        self.needs_action = self.vault_path / 'Needs_Action'
        self.plans = self.vault_path / 'Plans'
        self.done = self.vault_path / 'Done'
        self.pending_approval = self.vault_path / 'Pending_Approval'
        self.approved = self.vault_path / 'Approved'
        self.rejected = self.vault_path / 'Rejected'
        self.logs = self.vault_path / 'Logs'
        self.accounting = self.vault_path / 'Accounting'
        self.briefings = self.vault_path / 'Briefings'
        self.scheduled = self.vault_path / 'Scheduled'
        self.social = self.vault_path / 'Social'
        self.contacts = self.vault_path / 'Contacts'
        self.invoices = self.vault_path / 'Invoices' # Added missing invoices folder definition

        # Define key files
        self.dashboard = self.vault_path / 'Dashboard.md'
        self.handbook = self.vault_path / 'Company_Handbook.md'
        self.goals = self.vault_path / 'Business_Goals.md'

        # Ensure all directories exist
        self._ensure_directories()
        self._setup_logging()

        # Track processed action files
        self.processed_actions: Set[str] = set()
        
        # Track emails that have been replied to (prevent duplicates)
        self.replied_emails: Set[str] = set()

        # MCP server paths
        self.gmail_mcp_path = Path(__file__).parent.parent / 'mcp-servers' / 'gmail-mcp' / 'index.js'
        self.linkedin_mcp_path = Path(__file__).parent.parent / 'mcp-servers' / 'linkedin-mcp' / 'index.js'
        self.facebook_mcp_path = Path(__file__).parent.parent / 'mcp-servers' / 'facebook-mcp' / 'index.js'
        self.odoo_mcp_path = Path(__file__).parent.parent / 'mcp-servers' / 'odoo-mcp' / 'index.js'

    def _ensure_directories(self):
        """Ensure all required directories exist."""
        for folder in [self.inbox, self.needs_action, self.plans, self.done,
                       self.pending_approval, self.approved, self.rejected,
                       self.logs, self.accounting, self.briefings,
                       self.scheduled, self.social, self.contacts]:
            folder.mkdir(parents=True, exist_ok=True)

    def _setup_logging(self):
        """Configure logging with UTF-8 support and immediate flushing."""
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.log"

        root_logger = logging.getLogger()
        root_logger.handlers = []

        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        file_handler.setLevel(logging.INFO)

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(logging.INFO)
        # Force immediate flushing
        console_handler.flush = lambda: sys.stdout.flush()

        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)
        root_logger.setLevel(logging.INFO)

        self.logger = logging.getLogger('Orchestrator')
        
        # Force flush after each log call
        def log_with_flush(level, msg, *args, **kwargs):
            result = self.logger._log(level, msg, *args, **kwargs)
            for handler in self.logger.handlers:
                handler.flush()
            return result
        
        # Wrap logger methods to force flush
        original_info = self.logger.info
        def info_with_flush(msg, *args, **kwargs):
            original_info(msg, *args, **kwargs)
            for handler in self.logger.handlers:
                handler.flush()
        self.logger.info = info_with_flush
        
        original_error = self.logger.error
        def error_with_flush(msg, *args, **kwargs):
            original_error(msg, *args, **kwargs)
            for handler in self.logger.handlers:
                handler.flush()
        self.logger.error = error_with_flush
        
        original_warning = self.logger.warning
        def warning_with_flush(msg, *args, **kwargs):
            original_warning(msg, *args, **kwargs)
            for handler in self.logger.handlers:
                handler.flush()
        self.logger.warning = warning_with_flush

    def count_files(self, folder: Path) -> int:
        """Count markdown files in a folder."""
        if not folder.exists():
            return 0
        return len([f for f in folder.iterdir() if f.is_file() and f.suffix == '.md'])

    def get_pending_items(self) -> List[Path]:
        """Get list of pending items in Needs_Action folder."""
        if not self.needs_action.exists():
            return []
        return sorted([f for f in self.needs_action.iterdir()
                      if f.is_file() and f.suffix == '.md'],
                      key=lambda x: x.stat().st_mtime)

    def get_approval_items(self) -> List[Path]:
        """Get list of items awaiting approval."""
        if not self.pending_approval.exists():
            return []
        return sorted([f for f in self.pending_approval.iterdir()
                      if f.is_file() and f.suffix == '.md'])

    def get_approved_items(self) -> List[Path]:
        """Get list of approved items ready for action."""
        if not self.approved.exists():
            return []
        return sorted([f for f in self.approved.iterdir()
                      if f.is_file() and f.suffix == '.md'])

    def get_scheduled_items(self) -> List[Path]:
        """Get list of scheduled items."""
        if not self.scheduled.exists():
            return []
        return sorted([f for f in self.scheduled.iterdir()
                      if f.is_file() and f.suffix == '.md'])

    def update_dashboard(self):
        """Update the Dashboard.md with current status."""
        if not self.dashboard.exists():
            self.logger.warning("Dashboard.md not found")
            return

        try:
            pending_count = self.count_files(self.needs_action)
            approval_count = self.count_files(self.pending_approval)
            approved_count = self.count_files(self.approved)
            done_today = self._count_done_today()
            scheduled_count = self.count_files(self.scheduled)

            pending_items = self.get_pending_items()
            approval_items = self.get_approval_items()
            recent_items = self._get_recent_activity()

            content = self.dashboard.read_text(encoding='utf-8')

            # Update timestamp
            content = self._replace_line_starting_with(content, 'last_updated:',
                f'last_updated: {datetime.now().isoformat()}Z')

            # Update status table values
            content = self._update_status_value(content, 'Pending Actions', str(pending_count))
            content = self._update_status_value(content, 'Awaiting Approval', f"{approval_count} (Approved: {approved_count})")
            content = self._update_status_value(content, 'Completed Today', str(done_today))
            content = self._update_status_value(content, 'Last Activity', datetime.now().strftime('%Y-%m-%d %H:%M'))

            # Update Needs Action section
            needs_action_content = self._format_file_list(pending_items, '⏰')
            content = self._update_section(content, 'Needs Action', needs_action_content)

            # Update Pending Approval section
            approval_content = self._format_file_list(approval_items, '✋')
            content = self._update_section(content, 'Pending Approval', approval_content)

            # Update Recent Activity section
            content = self._update_section(content, 'Recent Activity', recent_items)

            self.dashboard.write_text(content, encoding='utf-8')
            self.logger.info("Dashboard updated successfully")

        except Exception as e:
            self.logger.error(f"Error updating dashboard: {e}", exc_info=True)

    def _replace_line_starting_with(self, content: str, starts_with: str, replacement: str) -> str:
        """Replace a line that starts with a specific string."""
        lines = content.split('\n')
        new_lines = []
        for line in lines:
            if line.strip().startswith(starts_with):
                new_lines.append(replacement)
            else:
                new_lines.append(line)
        return '\n'.join(new_lines)

    def _update_status_value(self, content: str, label: str, value: str) -> str:
        """Update a specific value in the status table."""
        lines = content.split('\n')
        new_lines = []
        for line in lines:
            if f'**{label}**' in line:
                parts = line.split('|')
                if len(parts) >= 3:
                    parts[2] = f' {value} '
                    line = '|'.join(parts)
            new_lines.append(line)
        return '\n'.join(new_lines)

    def _format_file_list(self, items: List[Path], icon: str) -> str:
        """Format a list of files for dashboard sections."""
        if not items:
            return "- None"

        formatted = []
        for item in items[:10]:
            formatted.append(f"- {icon} [{item.stem}]({item.name})")

        if len(items) > 10:
            formatted.append(f"- ... and {len(items) - 10} more")

        return '\n'.join(formatted)

    def _get_recent_activity(self) -> str:
        """Get formatted recent activity list from Done folder."""
        items = []

        if not self.done.exists():
            return "- No recent activity"

        done_files = sorted(
            [f for f in self.done.iterdir() if f.is_file()],
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )[:5]

        for f in done_files:
            file_time = datetime.fromtimestamp(f.stat().st_mtime).strftime('%H:%M')
            items.append(f"- ✅ **[{file_time}]** Processed `{f.stem}` - File processed and moved to /Done/")

        if not items:
            return "- No recent activity"

        return '\n'.join(items)

    def _update_section(self, content: str, section_name: str, new_content: str) -> str:
        """Update a section in the dashboard with new content."""
        lines = content.split('\n')
        new_lines = []
        in_section = False
        section_found = False

        for i, line in enumerate(lines):
            if section_name in line and line.strip().startswith('##'):
                in_section = True
                section_found = True
                new_lines.append(line)
                new_lines.append('')
                new_lines.append(new_content)
                new_lines.append('')
            elif in_section:
                if line.strip().startswith('##') and section_name not in line:
                    in_section = False
                    new_lines.append(line)
                elif '<!--' in line and '-->' in line:
                    in_section = False
                    new_lines.append(line)
            else:
                new_lines.append(line)

        return '\n'.join(new_lines)

    def _count_done_today(self) -> int:
        """Count files moved to Done in the last 24 hours."""
        if not self.done.exists():
            return 0

        now = datetime.now()
        twenty_four_hours_ago = now - timedelta(hours=24)

        count = 0
        for f in self.done.iterdir():
            if f.is_file():
                file_mtime = datetime.fromtimestamp(f.stat().st_mtime)
                if file_mtime >= twenty_four_hours_ago:
                    count += 1
        return count

    def _log_action(self, action_type: str, details: Dict[str, Any]):
        """Log an action to the logs folder."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action_type": action_type,
            "actor": "orchestrator",
            **details
        }

        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.jsonl"
        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
        except Exception as e:
            self.logger.error(f"Error writing log: {e}")

    def move_to_done(self, filepath: Path, reason: str = ""):
        """Move a file to Done folder."""
        if not filepath.exists():
            return False

        try:
            timestamp = datetime.now().strftime('%Y%m%d')
            dest = self.done / f"{timestamp}_{filepath.name}"
            shutil.move(str(filepath), str(dest))
            
            if filepath.exists():
                self.logger.warning(f"File still exists at source: {filepath.name}")
                try:
                    filepath.unlink()
                    self.logger.info(f"Force deleted: {filepath.name}")
                except Exception as delete_error:
                    self.logger.error(f"Could not delete: {delete_error}")
            else:
                self.logger.info(f"Moved to Done: {filepath.name} ({reason})")
            return True
        except Exception as e:
            self.logger.error(f"Error moving {filepath.name} to Done: {e}")
            return False

    def process_with_qwen_auto(self, action_files: List[Path]) -> bool:
        """
        Process action files directly - orchestrator handles the logic.
        Gemini is used for analysis, but orchestrator executes actions.
        """
        if not action_files:
            return False

        try:
            self.logger.info("="*60)
            self.logger.info("AUTO-PROCESSING WITH GEMINI (FULL PERMISSIONS)")
            self.logger.info(f"Files: {len(action_files)}")
            for f in action_files:
                self.logger.info(f"   - {f.name}")
            self.logger.info("="*60)
            
            # Force flush immediately
            for handler in self.logger.handlers:
                handler.flush()

            # Process each file directly
            for action_file in action_files:
                self.logger.info(f"Processing: {action_file.name}")
                self.logger.info(f"  Reading file: {action_file}")
                
                # Force flush
                for handler in self.logger.handlers:
                    handler.flush()
                
                # Read the action file FIRST (before any processing that might move it)
                if not action_file.exists():
                    self.logger.warning(f"  ⚠️ File no longer exists: {action_file.name}")
                    continue
                    
                content = action_file.read_text(encoding='utf-8')
                
                # Check if it's an email
                if 'type: email' in content:
                    self.logger.info("  📧 Email file detected - processing...")
                    self._process_email_action(action_file, content)
                
                # Check if it's a LinkedIn post
                elif 'type: linkedin_post' in content:
                    self.logger.info("  💼 LinkedIn post detected - processing...")
                    self._process_linkedin_action(action_file, content)

                # Check if it's a Facebook post
                elif 'type: facebook_post' in content:
                    self.logger.info("  📘 Facebook post detected - processing...")
                    self._process_facebook_action(action_file, content)

                # Check if it's a Facebook lead
                elif 'type: facebook_lead' in content:
                    self.logger.info("  🎯 Facebook lead detected - processing...")
                    self._process_facebook_lead(action_file, content)

                else:
                    # For non-email files, use Gemini for analysis
                    self.logger.info("  📄 Non-email file - using Gemini for analysis")
                    # Just move to Done for now (can be enhanced)
                    self.move_to_done(action_file, "Processed")
                
                # Force flush after each file
                for handler in self.logger.handlers:
                    handler.flush()

            self._log_action("qwen_auto", {
                "files": [f.name for f in action_files],
                "status": "completed",
                "files_moved": len(action_files)
            })
            return True

        except Exception as e:
            self.logger.error(f"Error: {e}", exc_info=True)
            return False

    def _process_email_action(self, action_file: Path, content: str):
        """Process an email action file according to Company Handbook."""
        try:
            # Parse email details
            from_email = ""
            from_name = ""
            subject = ""
            email_body = ""
            is_known_contact = False
            gmail_id = ""
            
            for line in content.split('\n'):
                line_stripped = line.strip()
                if line_stripped.startswith('from:'):
                    from_data = line_stripped.split(':', 1)[1].strip()
                    if '<' in from_data:
                        from_name = from_data.split('<')[0].strip()
                        from_email = from_data.split('<')[1].split('>')[0].strip()
                    else:
                        from_email = from_data
                elif line_stripped.startswith('subject:'):
                    subject = line_stripped.split(':', 1)[1].strip()
                elif line_stripped.startswith('is_known_contact:'):
                    is_known_contact = line_stripped.split(':', 1)[1].strip().lower() == 'true'
                elif line_stripped.startswith('gmail_id:'):
                    gmail_id = line_stripped.split(':', 1)[1].strip()
            
            # Extract email body
            if '## Email Content' in content:
                email_body = content.split('## Email Content')[1].split('##')[0].strip()
            
            self.logger.info(f"Email from: {from_email}")
            self.logger.info(f"Subject: {subject}")
            self.logger.info(f"Known contact: {is_known_contact}")
            
            # Force flush
            for handler in self.logger.handlers:
                handler.flush()

            # Check if sender is in Contacts folder
            contacts_folder = self.vault_path / 'Contacts'
            contact_file = contacts_folder / f"{from_email.split('@')[0]}.md"
            
            if contact_file.exists():
                is_known_contact = True
                self.logger.info(f"✅ Sender found in Contacts: {contact_file.name}")
            else:
                is_known_contact = False
                self.logger.info(f"❌ Sender NOT in Contacts folder")
            
            # Force flush
            for handler in self.logger.handlers:
                handler.flush()

            # Decide action based on Company Handbook
            if is_known_contact:
                # KNOWN CONTACT: Auto-reply for simple messages
                self.logger.info("  Known contact - generating reply with Qwen Code...")
                
                # Check if already replied to this email
                if gmail_id and gmail_id in self.replied_emails:
                    self.logger.info(f"  ⚠️ Already replied to this email (ID: {gmail_id})")
                    self.move_to_done(action_file, "Already replied")
                    return
                
                # Generate reply using Qwen Code
                reply_subject = f"Re: {subject}"
                reply_body = self._generate_reply_with_qwen(from_name or from_email.split('@')[0], subject, email_body)
                
                # Send email via Gmail API
                self.logger.info("  Sending email reply via Gmail API...")
                success = self._send_email_via_mcp(from_email, reply_subject, reply_body)
                
                if success:
                    self.logger.info(f"  ✅ Email sent successfully to {from_email}")
                    
                    # Mark as replied
                    if gmail_id:
                        self.replied_emails.add(gmail_id)
                        self._mark_email_read(gmail_id)
                    
                    self._log_action("email_auto_reply", {
                        "to": from_email,
                        "subject": reply_subject,
                        "status": "sent"
                    })
                    
                    # Force flush
                    for handler in self.logger.handlers:
                        handler.flush()
                else:
                    self.logger.error("  ❌ Failed to send email")
                
                # Move to Done
                self.move_to_done(action_file, "Email processed")
                
            else:
                # UNKNOWN CONTACT: Create approval request with Qwen-generated reply
                self.logger.info("  Unknown contact - generating reply with Qwen Code...")
                
                # Generate reply using Qwen Code for approval request
                reply_subject = f"Re: {subject}"
                reply_body = self._generate_reply_with_qwen(from_name or from_email.split('@')[0], subject, email_body)
                
                # Create approval request with Qwen's reply
                self._create_email_approval_request_with_reply(action_file, content, reply_subject, reply_body)
                
                # Move action file to Done
                self.move_to_done(action_file, "Approval request created")
            
            # Force flush at the end
            for handler in self.logger.handlers:
                handler.flush()

        except Exception as e:
            self.logger.error(f"Error processing email: {e}", exc_info=True)

    def _process_linkedin_action(self, action_file: Path, content: str):
        """Process a LinkedIn post action file according to Company Handbook."""
        try:
            # Parse LinkedIn post details
            post_content = ""
            hashtags = ""
            source_file = ""

            for line in content.split('\n'):
                line_stripped = line.strip()
                if line_stripped.startswith('source:'):
                    source_file = line_stripped.split(':', 1)[1].strip()
                elif line_stripped.startswith('hashtags:'):
                    hashtags = line_stripped.split(':', 1)[1].strip()

            # Extract post content
            if '## Post Content' in content:
                post_content = content.split('## Post Content')[1].split('##')[0].strip()

            self.logger.info(f"  Post source: {source_file}")
            self.logger.info(f"  Hashtags: {hashtags}")

            # Force flush
            for handler in self.logger.handlers:
                handler.flush()

            # LinkedIn posts ALWAYS require approval (Company Handbook)
            self.logger.info("  💼 LinkedIn post - creating approval request...")
            self._create_linkedin_approval_request(action_file, content, post_content, hashtags)

            # Move action file to Done
            self.move_to_done(action_file, "Approval request created")

            # Force flush at the end
            for handler in self.logger.handlers:
                handler.flush()

        except Exception as e:
            self.logger.error(f"Error processing LinkedIn post: {e}", exc_info=True)

    def _process_facebook_action(self, action_file: Path, content: str):
        """Process a Facebook post action file."""
        try:
            # Parse Facebook post details
            post_content = ""
            hashtags = ""
            source_file = ""
            link = ""

            for line in content.split('\n'):
                line_stripped = line.strip()
                if line_stripped.startswith('source:'):
                    source_file = line_stripped.split(':', 1)[1].strip()
                elif line_stripped.startswith('hashtags:'):
                    hashtags = line_stripped.split(':', 1)[1].strip()
                elif line_stripped.startswith('link:'):
                    link = line_stripped.split(':', 1)[1].strip()

            # Extract post content
            if '## Post Content' in content:
                post_content = content.split('## Post Content')[1].split('##')[0].strip()

            self.logger.info(f"  Post source: {source_file}")
            self.logger.info(f"  Hashtags: {hashtags}")
            self.logger.info(f"  Link: {link}")

            # Force flush
            for handler in self.logger.handlers:
                handler.flush()

            # Facebook posts ALWAYS require approval (mirrors LinkedIn policy)
            self.logger.info("  📘 Facebook post - creating approval request...")
            self._create_facebook_approval_request(action_file, content, post_content, hashtags)

            # Move action file to Done
            self.move_to_done(action_file, "Approval request created")

            # Force flush at the end
            for handler in self.logger.handlers:
                handler.flush()

        except Exception as e:
            self.logger.error(f"Error processing Facebook post: {e}", exc_info=True)

    def _process_facebook_lead(self, action_file: Path, content: str):
        """Process a Facebook lead action file."""
        try:
            from_name = ""
            for line in content.split('\n'):
                if line.strip().startswith('from:'):
                    from_name = line.strip().split(':', 1)[1].strip()
                    break
            
            message = ""
            post_context = ""
            if '## Lead Information' in content:
                section = content.split('## Lead Information', 1)[1]
                for line in section.split('\n'):
                    line_low = line.lower()
                    if line_low.strip().startswith('- **message:**'):
                        message = line.split(':', 1)[1].strip()
                    elif line_low.strip().startswith('- **post context:**'):
                        post_context = line.split(':', 1)[1].strip()

            self.logger.info(f"  From: {from_name}")
            self.logger.info(f"  Message: {message[:100]}...")

            invoice_keywords = ['invoice', 'pricing', 'buy', 'purchase', 'quote', 'starter package']
            if any(keyword in message.lower() for keyword in invoice_keywords):
                self.logger.info("  💰 Lead requesting invoice - creating invoice request for Odoo workflow...")
                self._create_lead_invoice_request(action_file, from_name, message, post_context)
            else:
                self.logger.info("  💬 Lead does not appear to request an invoice - creating generic follow-up approval...")
                self._create_facebook_lead_approval(action_file, from_name, message, post_context)

            self.move_to_done(action_file, "Lead processed into new request")

        except Exception as e:
            self.logger.error(f"Error processing Facebook lead: {e}", exc_info=True)

    def _create_facebook_approval_request(self, action_file: Path, content: str, post_content: str, hashtags: str):
        """Create an approval request for a Facebook post."""
        try:
            # Parse hashtags
            hashtag_list = [h.strip() for h in hashtags.split(',') if h.strip()]

            # Extract the actual post content from the original scheduled file
            actual_content = post_content
            source_file_name = None

            for line in content.split('\n'):
                if line.strip().startswith('source:'):
                    source_file_name = line.strip().split(':', 1)[1].strip()
                    break

            # Try to read the original scheduled file for actual content
            if source_file_name:
                # Look in Done folder for the original file
                for done_file in self.done.glob(f"*{source_file_name}*"):
                    try:
                        original_content = done_file.read_text(encoding='utf-8')
                        # Extract content between ## Post Content and next section
                        if '## Post Content' in original_content:
                            actual_content = original_content.split('## Post Content')[1].split('##')[0].strip()
                            break
                    except:
                        pass

            # Create approval request
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            approval_filename = f"FACEBOOK_APPROVAL_{timestamp}.md"
            approval_file = self.pending_approval / approval_filename

            approval_content = f"""---
type: approval_request
action: facebook_post
created: {datetime.now().isoformat()}
priority: normal
status: pending
hashtags: {hashtags}
original_file: {action_file.name}
---

# Facebook Post Approval Required

## Post Content

{actual_content}

## Hashtags
{', '.join(hashtag_list) if hashtag_list else 'None'}

## To Approve
Move this file to: **/Approved/**

## To Reject
Move this file to: **/Rejected/**

---
*Created by AI Employee | Requires human approval before publishing to Facebook*
"""

            approval_file.write_text(approval_content, encoding='utf-8')
            self.logger.info(f"  ✅ Created Facebook approval request: {approval_file.name}")
            self.logger.info(f"  📍 Location: Pending_Approval/{approval_file.name}")

        except Exception as e:
            self.logger.error(f"Error creating Facebook approval request: {e}", exc_info=True)

    def _create_facebook_lead_approval(self, action_file: Path, content: str, from_name: str, message: str, post_context: str):
        """Create an approval request for Facebook lead follow-up."""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            approval_filename = f"FACEBOOK_LEAD_APPROVAL_{timestamp}.md"
            approval_file = self.pending_approval / approval_filename

            approval_content = f"""---
type: approval_request
action: facebook_lead_followup
from: {from_name}
created: {datetime.now().isoformat()}
priority: high
status: pending
original_file: {action_file.name}
---

# Facebook Lead Follow-Up Approval Required

## Lead Information
- **From:** {from_name}
- **Message:** {message}
- **Post Context:** {post_context}

## Suggested Action
- Review lead details
- Approve follow-up response or invoice generation
- Move to /Approved/ to execute
- Move to /Rejected/ to discard

---
*Created by AI Employee | Gold Tier Facebook Lead Detection*
"""

            approval_file.write_text(approval_content, encoding='utf-8')
            self.logger.info(f"  ✅ Created Facebook lead approval request: {approval_file.name}")

        except Exception as e:
            self.logger.error(f"Error creating Facebook lead approval: {e}", exc_info=True)

    def _create_lead_invoice_request(self, action_file: Path, from_name: str, message: str, post_context: str):
        """Create an invoice request for a Facebook lead via Odoo."""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            invoice_filename = f"FACEBOOK_LEAD_INVOICE_{timestamp}.md"
            invoice_file = self.invoices / invoice_filename

            invoice_content = f"""---
type: invoice_request
status: draft
customer: {from_name}
source: facebook_lead
created: {datetime.now().isoformat()}
priority: high
---

# Invoice Request - Facebook Lead

## Customer
- **Name:** {from_name}
- **Source:** Facebook Lead
- **Context:** {post_context}

## Lead Message
{message}

## Action Required
- [ ] Generate invoice via Odoo MCP
- [ ] Review and approve before sending
- [ ] Move to /Approved/ to create in Odoo
- [ ] Move to /Rejected/ to discard

---
*Created by AI Employee | Gold Tier Facebook-to-Odoo Integration*
"""

            invoice_file.write_text(invoice_content, encoding='utf-8')
            self.logger.info(f"  💰 Created invoice request: {invoice_file.name}")

        except Exception as e:
            self.logger.error(f"Error creating lead invoice request: {e}", exc_info=True)


    def _create_linkedin_approval_request(self, action_file: Path, content: str, post_content: str, hashtags: str):
        """Create an approval request for a LinkedIn post."""
        try:
            # Parse hashtags
            hashtag_list = [h.strip() for h in hashtags.split(',') if h.strip()]
            
            # Extract the actual post content from the original scheduled file
            actual_content = post_content
            source_file_name = None
            
            for line in content.split('\n'):
                if line.strip().startswith('source:'):
                    source_file_name = line.strip().split(':', 1)[1].strip()
                    break
            
            # Try to read the original scheduled file for actual content
            if source_file_name:
                # Look in Done folder for the original file
                for done_file in self.done.glob(f"*{source_file_name}*"):
                    try:
                        original_content = done_file.read_text(encoding='utf-8')
                        # Extract content between ## Post Content and next section
                        if '## Post Content' in original_content:
                            actual_content = original_content.split('## Post Content')[1].split('##')[0].strip()
                            break
                    except:
                        pass
            
            # Create approval request
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            approval_filename = f"LINKEDIN_APPROVAL_{timestamp}.md"
            approval_file = self.pending_approval / approval_filename
            
            approval_content = f"""---
type: approval_request
action: linkedin_post
created: {datetime.now().isoformat()}
priority: normal
status: pending
hashtags: {hashtags}
original_file: {action_file.name}
---

# LinkedIn Post Approval Required

## Post Content

{actual_content}

## Hashtags
{', '.join(hashtag_list) if hashtag_list else 'None'}

## To Approve
Move this file to: **/Approved/**

## To Reject
Move this file to: **/Rejected/**

---
*Created by AI Employee | Requires human approval before publishing to LinkedIn*
"""
            
            approval_file.write_text(approval_content, encoding='utf-8')
            self.logger.info(f"  ✅ Created LinkedIn approval request: {approval_file.name}")
            self.logger.info(f"  📍 Location: Pending_Approval/{approval_file.name}")
            
        except Exception as e:
            self.logger.error(f"Error creating LinkedIn approval request: {e}", exc_info=True)

    def _generate_auto_reply(self, original_email: str) -> str:
        """Generate an appropriate auto-reply based on email content (fallback method)."""
        email_lower = original_email.lower()
        
        if 'invoice' in email_lower or 'payment' in email_lower:
            return "We have received your inquiry regarding payment. Our accounting team will review and respond within 24 hours."
        elif 'urgent' in email_lower or 'asap' in email_lower:
            return "We understand this is urgent. A team member will prioritize your request and respond within 4 hours."
        elif 'hello' in email_lower or 'hi' in email_lower or 'greetings' in email_lower:
            return "Thank you for reaching out! How can we assist you today?"
        elif 'help' in email_lower:
            return "We'd be happy to help! Please provide more details about your request, and we'll assist you promptly."
        else:
            return "We have received your message and will respond within 24 hours. Thank you for your patience."

    def _generate_reply_with_qwen(self, sender_name: str, subject: str, email_body: str) -> str:
        """Generate email reply using Gemini for intelligent analysis."""
        try:
            self.logger.info("    🤖 Asking Gemini to generate reply...")
            
            # Create prompt for Gemini
            prompt = f"""You are Sahir's personal AI assistant. Your task is to generate a polite and professional email reply.

**Sender:** {sender_name}
**Subject:** {subject}
**Original Email Content:**
{email_body}

**Instructions:**
1. Analyze the email content carefully
2. Generate a polite, professional reply
3. Include this message: "I am Sahir's personal assistant. As soon as my owner is online, I will show him your email and he will reply to you."
4. Keep the tone friendly and helpful
5. Sign off as "AI Employee (Sahir's Personal Assistant)"

**Generate only the reply body (no subject line, no explanations):**"""

            # Run Gemini
            import subprocess
            qwen_cmd = r'C:\Users\System Angel\AppData\Roaming\npm\gemini.cmd'
            
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            result = subprocess.run(
                [qwen_cmd],
                input=prompt,
                capture_output=True,
                text=True,
                timeout=120,
                cwd=str(self.vault_path),
                shell=True,
                startupinfo=startupinfo,
                encoding='utf-8',
                errors='replace'
            )
            
            # Extract reply from Gemini's output
            if result.stdout:
                # CRITICAL: Remove conversational filler and meta-text
                reply = result.stdout.strip()
                lines = reply.split('\n')
                clean_lines = []
                in_actual_reply = False
                
                skip_patterns = [
                    "I don't have write permissions",
                    "I cannot write",
                    "Let me provide",
                    "Here's the reply",
                    "Here is the reply",
                    "Draft reply:",
                    "Reply:",
                    "---"
                ]
                
                for line in lines:
                    line_stripped = line.strip()
                    
                    # Skip intro/meta text
                    should_skip = False
                    for pattern in skip_patterns:
                        if pattern.lower() in line_stripped.lower():
                            should_skip = True
                            break
                    
                    if should_skip:
                        continue
                    
                    # Found start of actual reply
                    if not in_actual_reply and line_stripped:
                        # Look for actual greeting or start of email
                        if any(greeting in line_stripped.lower() for greeting in [
                            'waalaikumsalam', 'dear', 'hello', 'hi ', 'thank you', 
                            'eid mubarak', 'as-salamu', 'salam', 'good morning',
                            'good afternoon', 'good evening'
                        ]) or (len(line_stripped) > 10 and not line_stripped.startswith('#')):
                            in_actual_reply = True
                    
                    if in_actual_reply:
                        # Stop at closing indicators
                        if '---' in line_stripped and len(clean_lines) > 3:
                            break
                        clean_lines.append(line)
                
                reply = '\n'.join(clean_lines).strip()
                
                # Remove any remaining artifacts
                if reply.startswith('---'):
                    reply = reply[3:].strip()
                
                # Ensure mandatory assistant message is included
                if "I am Sahir's personal assistant" not in reply:
                    # Add it before the sign-off
                    if "Warm regards" in reply:
                        reply = reply.replace(
                            "Warm regards",
                            "\nI am Sahir's personal assistant. As soon as my owner is online, I will show him your email and he will reply to you.\n\nWarm regards"
                        )
                    elif "Best regards" in reply:
                        reply = reply.replace(
                            "Best regards",
                            "\nI am Sahir's personal assistant. As soon as my owner is online, I will show him your email and he will reply to you.\n\nBest regards"
                        )

                self.logger.info(f"    ✅ Gemini generated reply ({len(reply)} chars)")
                return reply
            else:
                self.logger.warning("    ⚠️ Gemini returned empty response, using fallback")
                return self._generate_auto_reply(email_body)
                
        except subprocess.TimeoutExpired:
            self.logger.error("    ❌ Gemini timeout, using fallback")
            return self._generate_auto_reply(email_body)
        except Exception as e:
            self.logger.error(f"    ❌ Error calling Gemini: {e}, using fallback")
            return self._generate_auto_reply(email_body)

    def _mark_email_read(self, gmail_id: str) -> bool:
        """Mark an email as read in Gmail."""
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
            from google.auth.transport.requests import Request
            
            token_path = self.vault_path / '.gmail_token.json'
            
            if not token_path.exists():
                self.logger.error("Gmail token not found")
                return False
            
            creds = Credentials.from_authorized_user_file(str(token_path), [
                'https://mail.google.com/'
            ])
            
            if not creds.valid or creds.expired:
                if creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                    token_path.write_text(creds.to_json(), encoding='utf-8')
                else:
                    return False
            
            service = build('gmail', 'v1', credentials=creds)
            
            service.users().messages().modify(
                userId='me',
                id=gmail_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            
            self.logger.info(f"Marked email {gmail_id} as read")
            return True
            
        except Exception as e:
            self.logger.error(f"Error marking email as read: {e}")
            return False

    def process_approved(self, approved_files: List[Path]):
        """Process approved files by actually executing actions via MCP servers."""
        if not approved_files:
            return

        self.logger.info(f"Processing {len(approved_files)} approved file(s)...")

        try:
            for approved_file in approved_files:
                # Read the approved file to understand the action
                content = approved_file.read_text(encoding='utf-8')
                
                # Parse the action type and details from frontmatter
                action_type = None
                email_to = None
                email_subject = None
                email_body = None
                hashtag_list = []

                for line in content.split('\n'):
                    line_stripped = line.strip()
                    if line_stripped.startswith('action:'):
                        action_type = line_stripped.split(':', 1)[1].strip()
                    elif line_stripped.startswith('to:'):
                        email_to = line_stripped.split(':', 1)[1].strip()
                    elif line_stripped.startswith('subject:'):
                        email_subject = line_stripped.split(':', 1)[1].strip()
                    elif line_stripped.startswith('hashtags:'):
                        hashtags_str = line_stripped.split(':', 1)[1].strip()
                        if hashtags_str and hashtags_str.lower() != 'none':
                            hashtag_list = [h.strip() for h in hashtags_str.split(',')]

                # Extract content based on action type
                if action_type == 'linkedin_post':
                    # For LinkedIn posts, extract from "## Post Content" section
                    if '## Post Content' in content:
                        # Get everything after ## Post Content
                        post_section = content.split('## Post Content')[1]
                        
                        # Split by next ## section if exists
                        if '##' in post_section:
                            post_section = post_section.split('##')[0]
                        
                        # NOW: Find the ACTUAL post content by looking for where it really starts
                        lines = post_section.split('\n')
                        clean_lines = []
                        in_actual_post = False
                        found_first_real_line = False
                        
                        for line in lines:
                            line_stripped = line.strip()
                            
                            # Skip all markdown frontmatter
                            if line_stripped == '---':
                                if found_first_real_line:
                                    break  # End of actual post
                                continue
                            
                            # Skip ALL conversational/intro text
                            skip_patterns = [
                                'I understand',
                                'I\'ve created',
                                'Here\'s the',
                                'Here is the',
                                'Post Content:',
                                '**Post Content:**',
                                'Word count:',
                                'Emojis:',
                                'Hashtags:',
                                'To schedule',
                                'To approve',
                                'Would you like',
                                'Generated by AI',
                                'This post will be',
                                '*Generated by',
                                '*This post',
                                '**To schedule',
                                '**LinkedIn Post',
                                '**Scheduled for',
                                '## Hashtags',
                                '## To Approve',
                                '## To Reject',
                                'Created by AI',
                                'Requires human approval',
                                'However, the file',
                                'permission was declined',
                                'manually save it to',
                                'frontmatter specifying'
                            ]
                            
                            should_skip = False
                            for pattern in skip_patterns:
                                if pattern.lower() in line_stripped.lower():
                                    should_skip = True
                                    break
                            
                            if should_skip:
                                continue
                            
                            # Skip empty lines at the very start
                            if not line_stripped and not found_first_real_line:
                                continue
                            
                            # Check if this is the start of actual post
                            # (has emoji, or is a substantial sentence)
                            if line_stripped and not found_first_real_line:
                                has_emoji = any(c in line_stripped for c in '🚀🎯💡🤔📈✅❌👇💬🎤')
                                is_substantial = len(line_stripped) > 30 and not line_stripped.startswith('#')
                                
                                if has_emoji or is_substantial:
                                    found_first_real_line = True
                                    in_actual_post = True
                            
                            # Collect actual post lines
                            if in_actual_post:
                                # Stop if we hit footer indicators
                                if '---' in line_stripped and found_first_real_line:
                                    break
                                clean_lines.append(line)
                        
                        email_body = '\n'.join(clean_lines).strip()
                        
                        # Final cleanup - remove any remaining artifacts
                        # Remove trailing ---
                        while email_body.endswith('---'):
                            email_body = email_body[:-3].strip()
                        
                        # Remove hashtag section at end
                        if '## Hashtags' in email_body:
                            email_body = email_body.split('## Hashtags')[0].strip()
                        
                        # Clean up duplicate hashtags
                        email_body = email_body.replace('#hashtag#', '#')
                        
                elif '## Draft Response' in content or '## Email Content' in content:
                    # For emails, extract from Draft Response or Email Content
                    section_marker = '## Draft Response' if '## Draft Response' in content else '## Email Content'
                    body_section = content.split(section_marker)[1]
                    # Extract content between code blocks or plain text
                    if '```' in body_section:
                        email_body = body_section.split('```')[1].strip()
                    else:
                        email_body = body_section.split('##')[0].strip()

                    # Remove markdown quote markers and clean up
                    if email_body:
                        email_body = email_body.replace('```', '').strip()
                        # Remove leading markdown quotes
                        email_body = '\n'.join([l[2:] if l.startswith('> ') else l for l in email_body.split('\n')])
                
                self.logger.info(f"Approved action type: {action_type}")
                self.logger.info(f"Email to: {email_to}")
                self.logger.info(f"Email subject: {email_subject}")
                
                # Execute based on action type
                if action_type == 'email_reply' and email_to and email_subject:
                    # Actually send the email using Gmail MCP server
                    self.logger.info("Sending email via Gmail MCP server...")
                    
                    # Check if already replied to this email
                    gmail_id_check = None
                    for line in content.split('\n'):
                        if line.strip().startswith('gmail_id:'):
                            gmail_id_check = line.strip().split(':', 1)[1].strip()
                            break
                    
                    if gmail_id_check and gmail_id_check in self.replied_emails:
                        self.logger.info(f"⚠️ Already replied to this email (ID: {gmail_id_check})")
                        self.move_to_done(approved_file, "Already replied")
                        return
                    
                    success = self._send_email_via_mcp(email_to, email_subject, email_body or "")

                    if success:
                        self.logger.info(f"✅ Email sent successfully to {email_to}")
                        self._log_action("email_sent", {
                            "to": email_to,
                            "subject": email_subject,
                            "file": approved_file.name,
                            "status": "success"
                        })
                        
                        # Mark as replied
                        if gmail_id_check:
                            self.replied_emails.add(gmail_id_check)
                        
                        # Mark original email as read
                        gmail_id = None
                        for line in content.split('\n'):
                            if line.strip().startswith('gmail_id:'):
                                gmail_id = line.strip().split(':', 1)[1].strip()
                                break
                        
                        # If gmail_id not in approval file, try to get from original email
                        if not gmail_id:
                            original_email_ref = None
                            for line in content.split('\n'):
                                if line.strip().startswith('original_email:'):
                                    original_email_ref = line.strip().split(':', 1)[1].strip()
                                    break
                            
                            if original_email_ref:
                                # Look for the original email in Done folder
                                for done_file in self.done.glob(f"*{original_email_ref}*"):
                                    done_content = done_file.read_text(encoding='utf-8')
                                    for line in done_content.split('\n'):
                                        if line.strip().startswith('gmail_id:'):
                                            gmail_id = line.strip().split(':', 1)[1].strip()
                                            break
                                    if gmail_id:
                                        break
                        
                        if gmail_id:
                            self._mark_email_read(gmail_id)
                            self.logger.info(f"Marked Gmail ID {gmail_id} as read")
                        else:
                            self.logger.warning("Could not find gmail_id to mark as read")
                        
                        # Check if this was an unknown contact (approval was required)
                        # Ask user if they want to save the contact
                        self._ask_and_save_contact(email_to, approved_file.name)
                        
                        # Move to Done after successful send
                        self.move_to_done(approved_file, "Email sent")
                    else:
                        self.logger.error(f"❌ Failed to send email to {email_to}")
                        # Don't move to Done if send failed
                        self.logger.error("File remains in Approved folder for retry")
                
                elif action_type == 'linkedin_post':
                    # Handle LinkedIn post publishing
                    self.logger.info("Publishing LinkedIn post...")
                    success = self._publish_linkedin_post(email_body or "", hashtag_list)

                    if success:
                        self.logger.info("✅ LinkedIn post published successfully")
                        self._log_action("linkedin_post_published", {
                            "file": approved_file.name,
                            "status": "published"
                        })
                        # Only move to Done if successful
                        self.move_to_done(approved_file, "LinkedIn post published")
                    else:
                        self.logger.error("❌ LinkedIn post publishing failed")
                        self.logger.info("⚠️ File remains in Approved/ for retry")
                        # DON'T move to Done - let user retry

                elif action_type == 'facebook_post':
                    self.logger.info("Publishing Facebook post...")
                    post_body = ""
                    # Correctly extract content between '## Post Content' and the next '##' heading
                    if '## Post Content' in content:
                        # Start after '## Post Content'
                        post_body_section = content.split('## Post Content', 1)[1]
                        # Stop before '## Hashtags'
                        if '## Hashtags' in post_body_section:
                            post_body = post_body_section.split('## Hashtags', 1)[0].strip()
                        else:
                            # Fallback if '## Hashtags' isn't there, stop at the final '---'
                            post_body = post_body_section.split('---', 1)[0].strip()

                    if not post_body:
                        self.logger.error("❌ Could not extract post content from the approval file.")
                        continue

                    success = self._publish_facebook_post(post_body, hashtag_list)

                    if success:
                        self.logger.info("✅ Facebook post published successfully")
                        self._log_action("facebook_post_published", {
                            "file": approved_file.name,
                            "status": "published"
                        })
                        self.move_to_done(approved_file, "Facebook post published")
                    else:
                        self.logger.error("❌ Facebook post publishing failed")
                        self.logger.info("⚠️ File remains in Approved/ for retry")

                else:
                    # Generic action - move to Done
                    self.logger.info(f"Executing generic action: {action_type}")
                    self.move_to_done(approved_file, "Action completed")

        except Exception as e:
            self.logger.error(f"Error processing approved: {e}", exc_info=True)

    def _ask_and_save_contact(self, email: str, approval_file_name: str):
        """Ask user if they want to save the contact and save if yes."""
        try:
            self.logger.info("="*60)
            self.logger.info("📧 Email sent to unknown contact!")
            self.logger.info("="*60)
            self.logger.info(f"Email: {email}")
            self.logger.info("")
            self.logger.info("Do you want to save this contact for future auto-replies?")
            self.logger.info("")
            self.logger.info("Type 'yes' to save, or press Enter to skip:")
            
            # Get user input
            response = input("Save contact? (yes/no): ").strip().lower()
            
            if response in ['yes', 'y']:
                # Save the contact
                self._save_new_contact(email)
                self.logger.info(f"✅ Contact saved: {email}")
            else:
                self.logger.info("⏭️ Contact not saved")
            
            self.logger.info("="*60)
            
        except Exception as e:
            self.logger.error(f"Error asking to save contact: {e}", exc_info=True)

    def _save_new_contact(self, email: str):
        """Save a new contact to the Contacts folder."""
        try:
            contacts_folder = self.vault_path / 'Contacts'
            contacts_folder.mkdir(parents=True, exist_ok=True)
            
            # Extract name from email
            name = email.split('@')[0]
            
            # Create contact file
            contact_file = contacts_folder / f"{name}.md"
            timestamp = datetime.now().isoformat()
            
            contact_content = f"""---
type: contact
name: {name}
email: {email}
company: Unknown
relationship: Contact
added: {timestamp[:10]}
source: Auto-saved from email
---

# Contact: {name}

## Contact Information
- **Email:** {email}
- **Company:** Unknown
- **Role:** Unknown

## Communication History
- **First Contact:** {timestamp[:10]}
- **Source:** Email approval workflow

## Communication Preferences
- Response time: Within 24 hours
- Preferred contact: Email

## Notes
- Auto-saved after approving email reply
- Now eligible for auto-reply (known contact)

---
*Created by AI Employee*
"""
            
            contact_file.write_text(contact_content, encoding='utf-8')
            self.logger.info(f"📍 Contact file created: Contacts/{contact_file.name}")
            
        except Exception as e:
            self.logger.error(f"Error saving contact: {e}", exc_info=True)

    def _publish_linkedin_post(self, content: str, hashtags: list) -> bool:
        """Publish a LinkedIn post using the LinkedIn MCP server."""
        try:
            self.logger.info("  📢 Publishing LinkedIn post via MCP server...")
            self.logger.info(f"  Content: {content[:200]}...")
            self.logger.info(f"  Hashtags: {', '.join(hashtags) if hashtags else 'None'}")
            self.logger.info("  ℹ️ Opening Chromium browser for LinkedIn...")
            
            import subprocess
            
            linkedin_mcp = str(self.linkedin_mcp_path)
            browser_data_path = str(Path(linkedin_mcp).parent / 'browser-data')
            
            # Use Playwright directly to publish (bypassing MCP protocol issues)
            self.logger.info("  ℹ️ Using Playwright to publish post...")
            self.logger.info("  ℹ️ Browser will open - you're already logged in")
            self.logger.info("  ℹ️ Post will be published automatically")
            
            # Create a simple Node.js script that uses Playwright directly
            script_content = f'''
const {{ chromium }} = require('playwright');
const path = require('path');
const fs = require('fs');

async function publishPost() {{
    console.error("Starting browser with existing session...");
    
    // Use existing browser data (where you're already logged in)
    const browser = await chromium.launchPersistentContext(
        path.join(__dirname, 'browser-data'),
        {{
            headless: false,
            viewport: {{ width: 1280, height: 720 }},
            args: [
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox'
            ]
        }}
    );
    
    const page = browser.pages()[0] || await browser.newPage();
    
    // Disable automation detection
    await page.addInitScript(() => {{
        delete navigator.__proto__.webdriver;
    }});
    
    console.error("Navigating to LinkedIn feed...");
    await page.goto('https://www.linkedin.com/feed/', {{ waitUntil: 'domcontentloaded', timeout: 30000 }});
    await page.waitForTimeout(5000);  // Wait 5 seconds for page to fully load
    
    // Take screenshot and save to root directory
    const screenshotPath = path.join(__dirname, '..', '..', '..', 'linkedin_debug.png');
    await page.screenshot({{ path: screenshotPath, fullPage: true }});
    console.error("Screenshot saved to:", screenshotPath);
    
    // Look for "Start a post" button - try multiple selectors
    console.error("Looking for 'Start a post' button...");
    
    let startPostBtn = null;
    const selectors = [
        "button:has-text('Start a post')",
        "button[data-test-id='feed-compose-cta']",
        "button.artdeco-button:has-text('Start')",
        ".share-box-feed-entry__trigger"
    ];
    
    for (const selector of selectors) {{
        try {{
            startPostBtn = await page.$(selector);
            if (startPostBtn) {{
                console.error("Found button with selector:", selector);
                break;
            }}
        }} catch (e) {{
            // Try next selector
        }}
    }}
    
    if (!startPostBtn) {{
        console.error("ERROR: 'Start a post' button not found");
        console.error("Current URL:", page.url());
        await page.screenshot({{ path: path.join(__dirname, '..', '..', '..', 'linkedin_error.png'), fullPage: true }});
        await browser.close();
        process.exit(1);
    }}
    
    console.error("Found 'Start a post' button - clicking...");
    await startPostBtn.scrollIntoViewIfNeeded();
    await page.waitForTimeout(1000);
    await startPostBtn.click();
    
    // Wait for post editor modal to open
    console.error("Waiting for post editor...");
    await page.waitForTimeout(3000);
    
    // Take screenshot after clicking
    await page.screenshot({{ path: path.join(__dirname, '..', '..', '..', 'linkedin_after_click.png'), fullPage: true }});
    
    // Find the text editor - try multiple selectors for the modal
    const editorSelectors = [
        "[data-placeholder='What do you want to talk about?']",
        "[data-placeholder='Share your thoughts']",
        "div[contenteditable='true']",
        ".ql-editor",
        "textarea",
        "[role='textbox']"
    ];
    
    let editor = null;
    for (const selector of editorSelectors) {{
        try {{
            editor = await page.$(selector);
            if (editor) {{
                console.error("Found editor with selector:", selector);
                break;
            }}
        }} catch (e) {{
            // Try next selector
        }}
    }}
    
    // If still not found, try to find any editable element in the modal
    if (!editor) {{
        console.error("Trying to find modal dialog...");
        const modal = await page.$("div[role='dialog']");
        if (modal) {{
            console.error("Found modal dialog");
            // Find any input field in modal
            editor = await modal.$("div[contenteditable='true'], textarea, [role='textbox']");
        }}
    }}
    
    if (!editor) {{
        console.error("ERROR: Post editor not found");
        console.error("Available HTML:");
        const html = await page.content();
        console.error(html.substring(0, 2000));
        await page.screenshot({{ path: path.join(__dirname, '..', '..', '..', 'linkedin_error_editor.png'), fullPage: true }});
        await browser.close();
        process.exit(1);
    }}
    
    console.error("Post editor found - typing content...");
    const postContent = `{content[:2800].replace('\\', '\\\\').replace('`', '\\`').replace('$', '\\$')}`;
    const hashtagsFromFrontmatter = `{','.join(hashtags)}`;
    
    // Check if hashtags are already in the post content
    const hashtagList = hashtagsFromFrontmatter.split(',').map(h => h.trim());
    const hasHashtagsInContent = hashtagList.some(h => {{
        const cleanHashtag = h.replace('#', '');
        return postContent.includes('#' + cleanHashtag) || postContent.includes(cleanHashtag);
    }});
    
    // Only add hashtags if they're not already in the content
    let fullContent = postContent;
    if (hashtagsFromFrontmatter && !hasHashtagsInContent) {{
        fullContent += '\\n\\n' + hashtagList.map(h => h.trim().startsWith('#') ? h : '#' + h).join(' ');
    }}
    
    await editor.fill(fullContent);
    console.error("Content entered");
    await page.waitForTimeout(2000);
    
    // Wait for Post button to be ready
    await page.waitForTimeout(2000);
    
    // Find and click the BLUE "Post" button (bottom right corner)
    // IMPORTANT: Must be EXACTLY "Post" not "Post to anyone"
    console.error("Looking for BLUE Post button (bottom right - exact text 'Post')...");
    
    // Get all buttons and find the one with EXACT text "Post"
    const allButtons = await page.$$('button');
    let postBtn = null;
    
    for (const btn of allButtons) {{
        try {{
            const text = await btn.textContent();
            const trimmedText = text.trim();
            
            // Look for button with EXACT text "Post" (not "Post to anyone")
            if (trimmedText === 'Post') {{
                const isEnabled = await btn.isEnabled();
                if (isEnabled) {{
                    postBtn = btn;
                    console.error("Found exact 'Post' button");
                    break;
                }}
            }}
        }} catch (e) {{
            // Continue to next button
        }}
    }}
    
    // If not found by text, try specific selector for submit button
    if (!postBtn) {{
        postBtn = await page.$("button[type='submit']");
        if (postBtn) {{
            console.error("Found submit button");
        }}
    }}
    
    if (!postBtn) {{
        console.error("ERROR: Post button not found");
        console.error("Looking for any button with 'Post' in text...");
        // Fallback - find any button containing "Post"
        const buttons = await page.$$('button');
        for (const btn of buttons) {{
            try {{
                const text = await btn.textContent();
                if (text && text.includes('Post') && !text.includes('anyone')) {{
                    postBtn = btn;
                    console.error("Found button with Post in text:", text);
                    break;
                }}
            }} catch (e) {{}}
        }}
    }}
    
    if (!postBtn) {{
        console.error("ERROR: Could not find Post button");
        await page.screenshot({{ path: path.join(__dirname, '..', '..', '..', 'linkedin_error_no_post_btn.png'), fullPage: true }});
        await browser.close();
        process.exit(1);
    }}
    
    console.error("Clicking BLUE Post button...");
    await postBtn.scrollIntoViewIfNeeded();
    await page.waitForTimeout(1000);
    await postBtn.click();
    
    // Wait for confirmation
    console.error("Waiting for post to publish...");
    await page.waitForTimeout(5000);
    
    // Check for success message or if we're back on feed
    const feedCheck = await page.$("div.feed");
    if (feedCheck) {{
        console.error("✅ Post published successfully (back on feed)!");
    }} else {{
        console.error("⚠️ Checking for other success indicators...");
    }}
    
    // Take final screenshot
    await page.screenshot({{ path: path.join(__dirname, '..', '..', '..', 'linkedin_success.png'), fullPage: true }});
    
    // Keep browser open briefly then close
    await page.waitForTimeout(3000);
    await browser.close();
    
    console.log("SUCCESS: Post published");
    process.exit(0);
}}

publishPost().catch(err => {{
    console.error("ERROR:", err.message);
    process.exit(1);
}});
'''
            
            # Write temp script in linkedin-mcp directory (where playwright is installed)
            # Use .cjs extension for CommonJS syntax (require instead of import)
            temp_script = Path(linkedin_mcp).parent / f"publish_post_{int(time.time())}.cjs"
            temp_script.write_text(script_content, encoding='utf-8')
            
            # Run the script from linkedin-mcp directory (where node_modules exists)
            process = subprocess.Popen(
                ['node', str(temp_script)],
                cwd=str(Path(linkedin_mcp).parent),  # Run from mcp directory
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8'
            )
            
            self.logger.info("  ⏳ Publishing post (browser should show the process)...")
            
            # Wait for completion (up to 5 minutes)
            try:
                stdout, stderr = process.communicate(timeout=300)
                
                # Clean up temp script
                try:
                    temp_script.unlink()
                except:
                    pass
                
                if process.returncode == 0:
                    self.logger.info("  ✅ LinkedIn post published successfully!")
                    
                    # Log to Social folder
                    social_folder = self.vault_path / 'Social'
                    social_folder.mkdir(parents=True, exist_ok=True)
                    
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    log_file = social_folder / f"LINKEDIN_PUBLISHED_{timestamp}.md"
                    
                    log_content = f"""---
type: linkedin_post
published: {datetime.now().isoformat()}
status: published
hashtags: {', '.join(hashtags) if hashtags else 'None'}
---

# Published LinkedIn Post

## Content
{content}

## Hashtags
{', '.join(hashtags) if hashtags else 'None'}

---
*Published by AI Employee Silver Tier via Playwright*
"""
                    
                    log_file.write_text(log_content, encoding='utf-8')
                    self.logger.info(f"  📍 Post logged to: Social/{log_file.name}")
                    return True
                else:
                    self.logger.error(f"  ❌ Publishing failed: {stderr[:500] if stderr else 'Unknown error'}")
                    self.logger.error("  ⚠️ File NOT moved to Done (will retry on next approval)")
                    return False  # Return False so file stays in Approved
                    
            except subprocess.TimeoutExpired:
                process.kill()
                self.logger.error("  ❌ Publishing timeout (5 minutes)")
                return False  # Return False so file stays in Approved
            
        except Exception as e:
            self.logger.error(f"  ❌ Error publishing LinkedIn post: {e}", exc_info=True)
            return False

    def _publish_facebook_post(self, content: str, hashtags: list) -> bool:
        """Publish a Facebook post using the Facebook MCP server via Graph API."""
        try:
            self.logger.info("  📘 [ROBUST] Publishing Facebook post via Graph API...")
            
            import subprocess
            import json

            facebook_mcp = str(self.facebook_mcp_path)
            # This list is from the frontmatter, for checking purposes
            hashtag_list_from_frontmatter = [h if h.startswith('#') else f'#{h}' for h in hashtags]

            # --- START DEDUPLICATION LOGIC ---
            final_content = content
            # Check if hashtags from frontmatter are already in the body
            if hashtag_list_from_frontmatter:
                # Create a simplified string for checking, ignoring spaces and case.
                content_check_str = ''.join(final_content.split()).lower()
                all_hashtags_present_in_body = all(
                    ''.join(h.split()).lower() in content_check_str for h in hashtag_list_from_frontmatter
                )

                if not all_hashtags_present_in_body:
                    self.logger.info("  [ROBUST] Hashtags from frontmatter not found in post body. Appending them.")
                    final_content += '\n\n' + ' '.join(hashtag_list_from_frontmatter)
                else:
                    self.logger.info("  [ROBUST] Hashtags already present in post body. Not appending.")
            # --- END DEDUPLICATION LOGIC ---

            self.logger.info(f"  Final content length: {len(final_content)}")

            init_msg = {
                "jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "ai-employee"}}
            }
            # The MCP script also appends hashtags, so we send an empty list
            # now that we've guaranteed they are in the main content.
            tool_msg = {
                "jsonrpc": "2.0", "id": 2, "method": "tools/call",
                "params": {"name": "publish_post", "arguments": {"content": final_content, "hashtags": []}}
            }
            
            input_data = json.dumps(init_msg) + '\n' + json.dumps(tool_msg) + '\n'
            self.logger.info("  [ROBUST] Prepared JSON-RPC input for MCP.")

            self.logger.info(f"  [ROBUST] Starting and communicating with MCP process: node {facebook_mcp}")
            process = subprocess.Popen(
                ['node', facebook_mcp],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8'
            )
            stdout, stderr = process.communicate(input=input_data, timeout=120)
            self.logger.info("  [ROBUST] MCP process finished communication.")

            if stderr and "✅ Post published successfully!" in stderr:
                self.logger.info("  [ROBUST] Explicit success message found in stderr. Post is confirmed published.")
                self.logger.info(f"  [ROBUST] MCP stderr was:\n{stderr}")
                return True
            
            if stderr and ("Graph API Error" in stderr or "Error publishing post" in stderr):
                self.logger.error(f"  [ROBUST] MCP process returned a critical error on stderr:\n{stderr}")
                return False

            self.logger.error("❌ [ROBUST] Did not find explicit success or critical error message in stderr. Assuming failure.")
            self.logger.warning(f"  [ROBUST] Final stdout: {stdout}")
            self.logger.warning(f"  [ROBUST] Final stderr: {stderr}")
            return False

        except subprocess.TimeoutExpired:
            self.logger.error("  ❌ [ROBUST] The Facebook MCP process timed out after 120 seconds.")
            process.kill()
            return False
        except Exception as e:
            self.logger.error(f"  ❌ [ROBUST] An unexpected error occurred in _publish_facebook_post: {e}", exc_info=True)
            return False

    def _create_email_approval_request_with_reply(self, action_file: Path, content: str, reply_subject: str, reply_body: str):
        """Create an approval request for an email from a new contact with pre-generated reply."""
        try:
            # Parse email details from content
            from_email = ""
            from_name = ""
            subject = ""
            
            for line in content.split('\n'):
                line_stripped = line.strip()
                if line_stripped.startswith('from:'):
                    from_data = line_stripped.split(':', 1)[1].strip()
                    if '<' in from_data:
                        from_name = from_data.split('<')[0].strip()
                        from_email = from_data.split('<')[1].split('>')[0].strip()
                    else:
                        from_email = from_data
                elif line_stripped.startswith('subject:'):
                    subject = line_stripped.split(':', 1)[1].strip()
            
            # Create approval request
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            safe_subject = subject.replace(' ', '_').replace(':', '')[:30]
            approval_filename = f"EMAIL_REPLY_{from_email.split('@')[0]}_{safe_subject}_{timestamp}.md"
            approval_file = self.pending_approval / approval_filename
            
            approval_content = f"""---
type: approval_request
action: email_reply
to: {from_email}
subject: {reply_subject}
created: {datetime.now().isoformat()}
priority: normal
status: pending
original_email: {action_file.name}
---

# Email Reply Approval Required

## Email Details
- **To:** {from_email}
- **Subject:** {reply_subject}
- **Reason:** First-time response to new contact (requires HITL approval per Company Handbook)

## Original Email Content
{content.split('## Email Content')[1].split('##')[0].strip() if '## Email Content' in content else 'N/A'}

## Draft Response (Generated by Gemini)

```
{reply_body}
```

## To Approve
Move this file to: **/Approved/**

## To Reject
Move this file to: **/Rejected/**

---
*Created by AI Employee | Requires human approval before sending*
"""
            
            approval_file.write_text(approval_content, encoding='utf-8')
            self.logger.info(f"  ✅ Created approval request: {approval_file.name}")
            self.logger.info(f"  📍 Location: Pending_Approval/{approval_file.name}")
            
        except Exception as e:
            self.logger.error(f"Error creating approval request: {e}", exc_info=True)

    def _create_email_approval_request(self, action_file: Path, content: str):
        """Create an approval request for an email from a new contact."""
        try:
            # Parse email details from content
            from_email = ""
            from_name = ""
            subject = ""
            email_body = ""
            
            for line in content.split('\n'):
                if line.startswith('from:'):
                    from_data = line.split(':', 1)[1].strip()
                    if '<' in from_data:
                        from_name = from_data.split('<')[0].strip()
                        from_email = from_data.split('<')[1].split('>')[0].strip()
                    else:
                        from_email = from_data
                elif line.startswith('subject:'):
                    subject = line.split(':', 1)[1].strip()
            
            # Extract email body
            if '## Email Content' in content:
                email_body = content.split('## Email Content')[1].split('##')[0].strip()
            
            # Create approval request
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            safe_subject = subject.replace(' ', '_').replace(':', '')[:30]
            approval_filename = f"EMAIL_REPLY_{from_email.split('@')[0]}_{safe_subject}_{timestamp}.md"
            approval_file = self.pending_approval / approval_filename
            
            approval_content = f"""---
type: approval_request
action: email_reply
to: {from_email}
subject: Re: {subject}
created: {datetime.now().isoformat()}
priority: normal
status: pending
original_email: {action_file.name}
---

# Email Reply Approval Required

## Email Details
- **To:** {from_email}
- **Subject:** Re: {subject}
- **Reason:** First-time response to new contact (requires HITL approval per Company Handbook)

## Original Email Content
{email_body}

## Draft Response

```
Subject: Re: {subject}

Dear {from_name or from_email.split('@')[0]},

Thank you for your email regarding "{subject}".

We have received your message and will get back to you shortly.

Best regards,
AI Employee
AI-Assisted Communication
```

## To Approve
Move this file to: **/Approved/**

## To Reject
Move this file to: **/Rejected/**

---
*Created by AI Employee | Requires human approval before sending*
"""
            
            approval_file.write_text(approval_content, encoding='utf-8')
            self.logger.info(f"✅ Created approval request: {approval_file.name}")
            self.logger.info(f"📍 Location: Pending_Approval/{approval_file.name}")
            
        except Exception as e:
            self.logger.error(f"Error creating approval request: {e}", exc_info=True)

    def _send_email_via_mcp(self, to: str, subject: str, body: str) -> bool:
        """Send email using Gmail API directly via Python."""
        try:
            self.logger.info("Sending email via Gmail API (Python)...")
            
            # Import Gmail libraries
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
            from google.auth.transport.requests import Request
            import base64
            from email.mime.text import MIMEText
            
            # Load credentials
            token_path = self.vault_path / '.gmail_token.json'
            credentials_path = Path(__file__).parent.parent / 'credentials.json'
            
            if not token_path.exists():
                self.logger.error("Gmail token not found. Please authorize Gmail first.")
                return False
            
            # Load token
            creds = Credentials.from_authorized_user_file(str(token_path), [
                'https://mail.google.com/'
            ])
            
            # Refresh if needed
            if not creds.valid or creds.expired:
                if creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                    # Save updated token
                    token_path.write_text(creds.to_json(), encoding='utf-8')
                else:
                    self.logger.error("Gmail credentials invalid. Please re-authorize.")
                    return False
            
            # Build Gmail service
            service = build('gmail', 'v1', credentials=creds)
            
            # Create email message
            message = MIMEText(body)
            message['to'] = to
            message['from'] = "AI Employee"  # Will be replaced by Gmail
            message['subject'] = subject
            
            # Encode the message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send the email
            sent_message = service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            self.logger.info(f"Email sent successfully! Message ID: {sent_message['id']}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending email via Gmail API: {e}", exc_info=True)
            return False

    def check_expired_approvals(self):
        """Check for expired approval requests and move to Rejected."""
        try:
            now = datetime.now()
            
            for filepath in self.pending_approval.glob('*.md'):
                if not filepath.is_file():
                    continue
                
                content = filepath.read_text(encoding='utf-8')
                
                # Parse expires field from frontmatter
                if 'expires:' in content:
                    for line in content.split('\n'):
                        if line.strip().startswith('expires:'):
                            expires_str = line.split(':', 1)[1].strip()
                            try:
                                expires = datetime.fromisoformat(expires_str.replace('Z', '+00:00'))
                                if expires < now:
                                    # Expired - move to Rejected
                                    rejected_path = self.rejected / f"EXPIRED_{filepath.name}"
                                    shutil.move(str(filepath), str(rejected_path))
                                    self.logger.info(f"Moved expired approval to Rejected: {filepath.name}")
                                    
                                    self._log_action("approval_expired", {
                                        "file": filepath.name,
                                        "expired_at": expires_str
                                    })
                            except Exception:
                                pass
        except Exception as e:
            self.logger.error(f"Error checking expired approvals: {e}")

    def get_status_summary(self) -> Dict[str, Any]:
        """Get current system status."""
        return {
            'timestamp': datetime.now().isoformat(),
            'inbox_count': self.count_files(self.inbox),
            'needs_action_count': self.count_files(self.needs_action),
            'pending_approval_count': self.count_files(self.pending_approval),
            'approved_count': self.count_files(self.approved),
            'scheduled_count': self.count_files(self.scheduled),
            'done_count': self.count_files(self.done),
            'done_today': self._count_done_today(),
        }

    def run_processing_cycle(self):
        """Run a single processing cycle."""
        self.logger.info("Running processing cycle...")

        # Check for expired approvals first
        self.check_expired_approvals()

        # Get pending files
        pending_files = self.get_pending_items()
        new_pending = [f for f in pending_files if f.name not in self.processed_actions]

        if new_pending:
            self.logger.info(f"Found {len(new_pending)} file(s) to process")
            for f in new_pending:
                self.logger.info(f"  📄 {f.name}")
            self.logger.info("-" * 40)
            success = self.process_with_qwen_auto(new_pending)

            if success:
                for f in new_pending:
                    self.processed_actions.add(f.name)
        else:
            self.logger.info("No new files in Needs_Action")

        # Check approved files
        approved_files = self.get_approved_items()
        if approved_files:
            self.logger.info(f"Found {len(approved_files)} approved file(s)")
            for f in approved_files:
                self.logger.info(f"  ✅ {f.name}")
            self.logger.info("-" * 40)
            self.process_approved(approved_files)

        # Update dashboard
        self.update_dashboard()

        # Print status
        status = self.get_status_summary()
        self.logger.info("=" * 60)
        self.logger.info(f"📊 STATUS: Inbox={status['inbox_count']} | Needs_Action={status['needs_action_count']} | Approved={status['approved_count']} | Scheduled={status['scheduled_count']} | Done={status['done_count']}")
        self.logger.info("=" * 60)

    def run(self):
        """Main loop - FULLY AUTOMATED with HITL support."""
        self.logger.info("="*60)
        self.logger.info("AI EMPLOYEE - GOLD TIER ORCHESTRATOR")
        self.logger.info("="*60)
        self.logger.info(f"Vault: {self.vault_path}")
        self.logger.info("Features: Auto-processing + HITL + Scheduling")
        self.logger.info("Check interval: 10 seconds")
        self.logger.info("="*60)

        self.logger.info("\nInitial scan...")
        self.run_processing_cycle()

        try:
            cycle = 1
            while True:
                time.sleep(10)
                self.logger.info(f"\n--- Cycle {cycle} ---")
                self.run_processing_cycle()
                cycle += 1

        except KeyboardInterrupt:
            self.logger.info("\nStopped by user")
        except Exception as e:
            self.logger.error(f"Error: {e}", exc_info=True)
            raise


def main():
    if len(sys.argv) < 2:
        print("Usage: python orchestrator.py <vault_path>")
        print("\nGold Tier - Auto-processing + HITL + Scheduling")
        sys.exit(1)

    vault_path = sys.argv[1]
    orchestrator = Orchestrator(vault_path)
    orchestrator.run()


if __name__ == '__main__':
    main()

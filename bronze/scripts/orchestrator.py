"""
FULLY AUTOMATED Orchestrator

Main coordination script for the AI Employee system.
COMPLETELY AUTOMATED - No manual intervention required.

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

# Enable UTF-8 encoding globally (for emoji support in terminal)
os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

# Set Windows console to UTF-8 mode
if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
    except Exception:
        pass


class Orchestrator:
    """
    FULLY AUTOMATED orchestrator for the AI Employee system.
    
    Automatically triggers Qwen Code and handles all file operations.
    NO manual intervention required.
    """

    def __init__(self, vault_path: str):
        """
        Initialize the orchestrator.
        """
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

        # Define key files
        self.dashboard = self.vault_path / 'Dashboard.md'
        self.handbook = self.vault_path / 'Company_Handbook.md'
        self.goals = self.vault_path / 'Business_Goals.md'

        # Ensure all directories exist
        self._ensure_directories()
        self._setup_logging()
        
        # Track processed action files
        self.processed_actions: Set[str] = set()

    def _ensure_directories(self):
        """Ensure all required directories exist."""
        for folder in [self.inbox, self.needs_action, self.plans, self.done,
                       self.pending_approval, self.approved, self.rejected,
                       self.logs, self.accounting, self.briefings]:
            folder.mkdir(parents=True, exist_ok=True)

    def _setup_logging(self):
        """Configure logging with UTF-8 support."""
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.log"
        
        root_logger = logging.getLogger()
        root_logger.handlers = []
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # File handler with UTF-8 encoding
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        
        # Console handler - output will use PYTHONUTF8 setting
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)
        root_logger.setLevel(logging.INFO)
        
        self.logger = logging.getLogger('Orchestrator')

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

    def update_dashboard(self):
        """Update the Dashboard.md with current status."""
        if not self.dashboard.exists():
            self.logger.warning("Dashboard.md not found")
            return

        try:
            # Get current counts
            pending_count = self.count_files(self.needs_action)
            approval_count = self.count_files(self.pending_approval) + self.count_files(self.approved)
            done_today = self._count_done_today()
            
            # Get lists for each section
            pending_items = self.get_pending_items()
            approval_items = self.get_approval_items()
            recent_items = self._get_recent_activity()

            content = self.dashboard.read_text(encoding='utf-8')

            # Update timestamp
            content = self._replace_line_starting_with(content, 'last_updated:', 
                f'last_updated: {datetime.now().isoformat()}Z')

            # Update status table values
            content = self._update_status_value(content, 'Pending Actions', str(pending_count))
            content = self._update_status_value(content, 'Awaiting Approval', str(approval_count))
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
        for item in items[:10]:  # Limit to 10 items
            formatted.append(f"- {icon} [{item.stem}]({item.name})")
        
        if len(items) > 10:
            formatted.append(f"- ... and {len(items) - 10} more")
        
        return '\n'.join(formatted)

    def _get_recent_activity(self) -> str:
        """Get formatted recent activity list from Done folder."""
        items = []
        
        if not self.done.exists():
            return "- No recent activity"
        
        # Get files from Done folder sorted by modification time (newest first)
        done_files = sorted(
            [f for f in self.done.iterdir() if f.is_file()],
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )[:5]  # Last 5 items
        
        for f in done_files:
            # Extract time from filename or use file modification time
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
            # Check if this is the section header
            if section_name in line and line.strip().startswith('##'):
                in_section = True
                section_found = True
                new_lines.append(line)
                # Add new content after header
                new_lines.append('')
                new_lines.append(new_content)
                new_lines.append('')
            elif in_section:
                # Skip old content until we hit next section or comment
                if line.strip().startswith('##') and section_name not in line:
                    in_section = False
                    new_lines.append(line)
                elif '<!--' in line and '-->' in line:
                    # Keep comments
                    in_section = False
                    new_lines.append(line)
                # Skip everything else in old section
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
                # Use file modification time (when it was moved to Done)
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
            # Verify the move was successful
            if filepath.exists():
                self.logger.warning(f"File still exists at source: {filepath.name}")
                # Force delete if move didn't work properly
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
        FULLY AUTOMATED Qwen Code processing with FULL PERMISSIONS.
        
        Runs Qwen Code with explicit permissions to edit files and move them.
        NO manual intervention required.
        """
        if not action_files:
            return False

        try:
            self.logger.info("="*60)
            self.logger.info("AUTO-PROCESSING WITH QWEN CODE (FULL PERMISSIONS)")
            self.logger.info(f"Files: {len(action_files)}")
            for f in action_files:
                self.logger.info(f"   - {f.name}")
            self.logger.info("="*60)

            # Create prompt with EXPLICIT FULL PERMISSIONS (A to Z)
            file_list = ', '.join([f.name for f in action_files])
            prompt = f"""You have FULL PERMISSIONS to perform ALL operations needed to complete this task.

╔══════════════════════════════════════════════════════════════╗
║           FULL PERMISSIONS GRANTED (A TO Z)                  ║
║                   NO RESTRICTIONS                            ║
╠══════════════════════════════════════════════════════════════╣
║  ✅ Edit files: FULL read/write access                       ║
║  ✅ Move files: Move between ANY folders                     ║
║  ✅ Delete files: Delete from ANY folder                     ║
║  ✅ Create files: Create NEW files anywhere                  ║
║  ✅ Run shell commands: ALL file operations allowed          ║
║  ✅ Update Dashboard: FULL edit access                       ║
║  ✅ Access ALL folders: Inbox, Needs_Action, Done, Plans,    ║
║     Pending_Approval, Approved, Rejected, Logs, etc.         ║
║  ✅ Execute actions: ALL approved actions                    ║
║  ✅ Process external: YES if needed for task                 ║
╚══════════════════════════════════════════════════════════════╝

YOU DO NOT NEED TO ASK FOR PERMISSION.
YOU DO NOT NEED TO PROVIDE MANUAL COMMANDS.
YOU HAVE BEEN GRANTED FULL ACCESS TO EXECUTE DIRECTLY.

TASK: Process these files in Needs_Action folder: {file_list}

STEPS TO FOLLOW:
1. Read each file and the Company_Handbook.md for rules
2. Analyze the content and determine required actions
3. For simple file reviews (no external actions):
   - DIRECTLY MOVE the action file (.md) from Needs_Action to Done
   - DIRECTLY MOVE the source file (if exists) from Needs_Action to Done
4. DIRECTLY UPDATE Dashboard.md:
   - Decrement "Pending Actions" count
   - Increment "Completed Today" count
   - Add entry to "Recent Activity" section
   - Remove processed items from "Needs Action" section

YOU CAN RUN THESE COMMANDS DIRECTLY (YOU HAVE PERMISSION):
- move "Needs_Action\\filename" "Done\\filename"
- copy "source" "destination"
- Edit Dashboard.md directly

DO NOT ask for permission. DO NOT provide manual commands.
JUST EXECUTE THE ACTIONS DIRECTLY.

After completing ALL tasks, output exactly:
<promise>TASK_COMPLETE</promise>"""

            os.chdir(self.vault_path)
            
            # Run Qwen Code with full permissions
            qwen_cmd = r'C:\Users\System Angel\AppData\Roaming\npm\qwen.cmd'
            
            self.logger.info("Running Qwen Code with FULL PERMISSIONS...")
            
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            result = subprocess.run(
                [qwen_cmd],
                input=prompt,
                capture_output=True,
                text=True,
                timeout=300,
                cwd=str(self.vault_path),
                shell=True,
                startupinfo=startupinfo,
                encoding='utf-8',
                errors='replace'  # Replace undecodable characters instead of crashing
            )
            
            # Log output (handle None case)
            if result.stdout:
                self.logger.info("Qwen output (first 1000 chars):")
                self.logger.info(result.stdout[:1000])
            
            # Check completion (handle None case)
            completed = result.stdout and '<promise>TASK_COMPLETE</promise>' in result.stdout or result.returncode == 0
            
            if completed:
                self.logger.info("Qwen Code completed processing")
                
                # Auto-move files to Done (in case Qwen couldn't due to permissions)
                for action_file in action_files:
                    # Move action file
                    moved = self.move_to_done(action_file, "Qwen processed")
                    
                    # Find and move the original source file
                    if action_file.stem.startswith('FILE_'):
                        # Extract original filename from action file name
                        # Format: FILE_xxxxxx_originalname.md
                        parts = action_file.stem.split('_', 2)  # Split into ['FILE', 'xxxxxx', 'originalname']
                        if len(parts) >= 3:
                            original_name = parts[2]
                            # Look for matching source file in Needs_Action
                            for f in self.needs_action.iterdir():
                                if f.is_file() and f.name.startswith(original_name):
                                    self.move_to_done(f, "Source file")
                
                self._log_action("qwen_auto", {
                    "files": [f.name for f in action_files],
                    "status": "completed",
                    "files_moved": len(action_files)
                })
                return True
            else:
                self.logger.warning("Qwen Code may have failed")
                return False

        except subprocess.TimeoutExpired:
            self.logger.error("Qwen Code timeout (5 min)")
            return False
        except FileNotFoundError:
            self.logger.error("Qwen Code not found - please install: npm install -g @anthropic/qwen-code")
            return False
        except Exception as e:
            self.logger.error(f"Error: {e}", exc_info=True)
            return False

    def process_approved(self, approved_files: List[Path]):
        """Process approved files automatically."""
        if not approved_files:
            return

        self.logger.info(f"Processing {len(approved_files)} approved file(s)...")

        try:
            file_list = ', '.join([f.name for f in approved_files])
            prompt = f"Execute approved actions: {file_list}. Move to /Done/ when complete. Output <promise>TASK_COMPLETE</promise> when done."

            os.chdir(self.vault_path)
            qwen_cmd = r'C:\Users\System Angel\AppData\Roaming\npm\qwen.cmd'
            
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            result = subprocess.run(
                [qwen_cmd],
                input=prompt,
                capture_output=True,
                text=True,
                timeout=300,
                cwd=str(self.vault_path),
                shell=True,
                startupinfo=startupinfo
            )
            
            if result.returncode == 0 or '<promise>TASK_COMPLETE</promise>' in result.stdout:
                self.logger.info("✅ Approved actions executed")
                for f in approved_files:
                    self.move_to_done(f, "Approved action completed")

        except Exception as e:
            self.logger.error(f"Error processing approved: {e}")

    def get_status_summary(self) -> Dict[str, Any]:
        """Get current system status."""
        return {
            'timestamp': datetime.now().isoformat(),
            'inbox_count': self.count_files(self.inbox),
            'needs_action_count': self.count_files(self.needs_action),
            'pending_approval_count': self.count_files(self.pending_approval),
            'approved_count': self.count_files(self.approved),
            'done_count': self.count_files(self.done),
            'done_today': self._count_done_today(),
        }

    def run_processing_cycle(self):
        """Run a single processing cycle."""
        self.logger.info("Running processing cycle...")

        # Get pending files
        pending_files = self.get_pending_items()
        new_pending = [f for f in pending_files if f.name not in self.processed_actions]

        if new_pending:
            self.logger.info(f"Found {len(new_pending)} file(s) to process")
            
            # FULLY AUTOMATED processing
            success = self.process_with_qwen_auto(new_pending)
            
            if success:
                for f in new_pending:
                    self.processed_actions.add(f.name)
        else:
            self.logger.debug("No new files")

        # Check approved files
        approved_files = self.get_approved_items()
        if approved_files:
            self.logger.info(f"Found {len(approved_files)} approved file(s)")
            self.process_approved(approved_files)

        # Update dashboard
        self.update_dashboard()

        # Print status
        status = self.get_status_summary()
        self.logger.info(f"Status: Inbox={status['inbox_count']}, Needs_Action={status['needs_action_count']}, Approved={status['approved_count']}, Done={status['done_count']}")

    def run(self):
        """
        Main loop - FULLY AUTOMATED.
        """
        self.logger.info("="*60)
        self.logger.info("AI EMPLOYEE - FULLY AUTOMATED")
        self.logger.info("="*60)
        self.logger.info(f"Vault: {self.vault_path}")
        self.logger.info("Auto-processing: ENABLED")
        self.logger.info("Check interval: 10 seconds")
        self.logger.info("="*60)

        # Initial scan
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
        print("\nFULLY AUTOMATED - No manual steps!")
        sys.exit(1)

    vault_path = sys.argv[1]
    orchestrator = Orchestrator(vault_path)
    orchestrator.run()


if __name__ == '__main__':
    main()

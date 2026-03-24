"""
File System Watcher

Monitors the Inbox folder for new files and moves them to Needs_Action.
Uses watchdog for instant file detection instead of polling.
This is the Bronze Tier watcher - no API credentials required.

Usage:
    python filesystem_watcher.py /path/to/vault
    
UTF-8/Emoji support is automatically enabled when you run this script.
"""

import sys
import hashlib
import shutil
import time
import logging
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional, Set

# Enable UTF-8 encoding globally (for emoji support in terminal)
os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

# Set Windows console to UTF-8 mode
if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
    except Exception:
        pass

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False
    print("Warning: watchdog not installed. Using polling mode.")
    print("Install with: pip install watchdog")


class InboxHandler(FileSystemEventHandler):
    """Handle file system events in the Inbox folder."""

    def __init__(self, watcher):
        self.watcher = watcher

    def on_created(self, event):
        """Called when a file is created."""
        if event.is_directory:
            return
        filepath = Path(event.src_path)
        # Skip temporary files (Word temp files, system files)
        if filepath.name.startswith('~') or filepath.name.startswith('.'):
            return
        if filepath.suffix.lower() == '.tmp':
            return
        if filepath.suffix and not filepath.name.startswith('.'):
            self.watcher.logger.info(f"File created: {filepath.name}")
            self.watcher.process_file(filepath)

    def on_modified(self, event):
        """Called when a file is modified."""
        if event.is_directory:
            return
        filepath = Path(event.src_path)
        # Skip temporary files (Word temp files, system files)
        if filepath.name.startswith('~') or filepath.name.startswith('.'):
            return
        if filepath.suffix.lower() == '.tmp':
            return
        if filepath.suffix and not filepath.name.startswith('.'):
            # Check if file is new (not in processed set)
            file_hash = self.watcher._calculate_hash(filepath)
            if file_hash and file_hash not in self.watcher.processed_hashes:
                self.watcher.logger.info(f"File modified/new: {filepath.name}")
                self.watcher.process_file(filepath)


class FileSystemWatcher:
    """
    Watches the Inbox folder for new files and moves them to Needs_Action.
    Uses watchdog for instant detection, with polling fallback.
    """

    def __init__(self, vault_path: str, check_interval: int = 5):
        """
        Initialize the file system watcher.

        Args:
            vault_path: Path to the Obsidian vault root
            check_interval: Seconds between checks in polling mode (default: 5)
        """
        self.vault_path = Path(vault_path).resolve()
        self.check_interval = check_interval

        # Define folders
        self.needs_action = self.vault_path / 'Needs_Action'
        self.logs = self.vault_path / 'Logs'

        # Watch the Inbox folder directly inside the vault
        self.inbox_folder = self.vault_path / 'Inbox'
        self.inbox_folder.mkdir(parents=True, exist_ok=True)
        self.needs_action.mkdir(parents=True, exist_ok=True)
        self.logs.mkdir(parents=True, exist_ok=True)

        # Setup logging
        self._setup_logging()

        # Track processed files by hash
        self.processed_hashes: Set[str] = set()
        self._load_processed_hashes()

        # Track files currently being processed
        self.processing_files: Set[str] = set()

    def _setup_logging(self):
        """Configure logging."""
        log_file = self.logs / f"{datetime.now().strftime('%Y-%m-%d')}.log"

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('FileSystemWatcher')

    def _load_processed_hashes(self):
        """Load previously processed file hashes."""
        hash_file = self.vault_path / '.processed_files'
        if hash_file.exists():
            try:
                content = hash_file.read_text(encoding='utf-8')
                self.processed_hashes = set(line.strip() for line in content.splitlines() if line.strip())
                self.logger.info(f"Loaded {len(self.processed_hashes)} previously processed file hashes")
            except Exception as e:
                self.logger.warning(f"Could not load processed files hash: {e}")
                self.processed_hashes = set()

    def _save_hash(self, file_hash: str):
        """Save a processed file hash."""
        hash_file = self.vault_path / '.processed_files'
        try:
            with open(hash_file, 'a', encoding='utf-8') as f:
                f.write(f"{file_hash}\n")
            self.processed_hashes.add(file_hash)
        except Exception as e:
            self.logger.error(f"Could not save processed file hash: {e}")

    def _calculate_hash(self, filepath: Path) -> Optional[str]:
        """Calculate MD5 hash of a file."""
        try:
            hash_md5 = hashlib.md5()
            with open(filepath, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            self.logger.error(f"Could not calculate hash for {filepath.name}: {e}")
            return None

    def _get_file_metadata(self, filepath: Path) -> Dict[str, Any]:
        """Get metadata about a file."""
        stat = filepath.stat()
        return {
            'name': filepath.name,
            'size': stat.st_size,
            'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
            'extension': filepath.suffix.lower(),
        }

    def _detect_keywords(self, filepath: Path) -> List[str]:
        """Detect keywords in text files that indicate urgency."""
        keywords = ['urgent', 'asap', 'invoice', 'payment', 'help', 'important', 'review']
        detected = []

        # Only scan text-based files
        text_extensions = {'.txt', '.md', '.log', '.csv', '.json', '.xml', '.html'}
        if filepath.suffix.lower() not in text_extensions:
            return detected

        try:
            content = filepath.read_text(encoding='utf-8', errors='ignore').lower()
            for keyword in keywords:
                if keyword in content:
                    detected.append(keyword)
        except Exception as e:
            self.logger.debug(f"Could not read file {filepath}: {e}")

        return detected

    def _scan_existing_files(self) -> List[Path]:
        """Scan Inbox for existing files that haven't been processed."""
        new_files = []

        try:
            for filepath in self.inbox_folder.iterdir():
                # Skip temporary files (Word temp files, system files)
                if filepath.name.startswith('~') or filepath.name.startswith('.'):
                    self.logger.debug(f"Skipping temporary file: {filepath.name}")
                    continue
                if filepath.suffix.lower() == '.tmp':
                    self.logger.debug(f"Skipping temp file: {filepath.name}")
                    continue
                    
                if filepath.is_file() and not filepath.name.startswith('.'):
                    file_hash = self._calculate_hash(filepath)

                    if file_hash and file_hash not in self.processed_hashes:
                        if filepath.name not in self.processing_files:
                            self.logger.info(f"Found existing file: {filepath.name}")
                            new_files.append(filepath)
        except Exception as e:
            self.logger.error(f"Error scanning Inbox folder: {e}")

        return new_files

    def process_file(self, filepath: Path) -> Optional[Path]:
        """
        Process a file from Inbox: create action file and move the original.

        Args:
            filepath: Path to the file in Inbox

        Returns:
            Path to created action file, or None if failed
        """
        # Skip temporary files (Word temp files, system files)
        if filepath.name.startswith('~') or filepath.name.startswith('.'):
            self.logger.debug(f"Skipping temporary file: {filepath.name}")
            return None
        if filepath.suffix.lower() == '.tmp':
            self.logger.debug(f"Skipping temp file: {filepath.name}")
            return None
            
        # Skip if already processing
        if filepath.name in self.processing_files:
            self.logger.debug(f"Already processing: {filepath.name}")
            return None

        self.processing_files.add(filepath.name)

        try:
            # Calculate hash FIRST (before moving)
            file_hash = self._calculate_hash(filepath)
            if not file_hash:
                self.logger.warning(f"Could not calculate hash for {filepath.name}, skipping")
                return None

            # Skip if already processed
            if file_hash in self.processed_hashes:
                self.logger.debug(f"Already processed: {filepath.name}")
                return None

            self.logger.info(f"Processing file: {filepath.name}")

            # Get metadata and detect keywords
            metadata = self._get_file_metadata(filepath)
            keywords = self._detect_keywords(filepath)

            # Determine priority
            priority = 'high' if keywords else 'normal'

            # Generate unique ID
            unique_id = hashlib.md5(f"{filepath.name}{datetime.now().isoformat()}".encode()).hexdigest()[:8]

            # Create action file content
            content = f"""---
type: file_drop
source: {filepath.name}
size: {metadata['size']}
extension: {metadata['extension']}
detected: {datetime.now().isoformat()}
priority: {priority}
status: pending
keywords: {', '.join(keywords) if keywords else 'none'}
---

# File for Processing

## Source File
- **Name:** {filepath.name}
- **Size:** {metadata['size']:,} bytes
- **Type:** {metadata['extension']}
- **Detected:** {metadata['created']}

## Detected Keywords
{', '.join(keywords) if keywords else 'No urgency keywords detected'}

## Suggested Actions
- [ ] Review file content
- [ ] Determine required action
- [ ] Process and move to /Done
- [ ] Archive original file

## Notes
<!-- AI Employee: Add analysis and actions taken here -->

"""

            # Create action file in Needs_Action
            filename = f"FILE_{unique_id}_{filepath.stem}.md"
            action_filepath = self.needs_action / filename
            action_filepath.write_text(content, encoding='utf-8')

            # Move original file from Inbox to Needs_Action
            dest_filepath = self.needs_action / filepath.name
            try:
                shutil.move(str(filepath), str(dest_filepath))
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
                    self.logger.info(f"Moved {filepath.name} to Needs_Action")
            except Exception as move_error:
                self.logger.warning(f"Could not move file {filepath.name}: {move_error}")
                self.logger.info("File will remain in Inbox")

            # Mark as processed
            self._save_hash(file_hash)

            self.logger.info(f"Created action file: {action_filepath.name}")
            return action_filepath

        except Exception as e:
            self.logger.error(f"Error processing file {filepath.name}: {e}", exc_info=True)
            return None
        finally:
            self.processing_files.discard(filepath.name)

    def run_with_watchdog(self):
        """Run using watchdog for instant file detection."""
        self.logger.info("="*60)
        self.logger.info("Starting FileSystemWatcher with watchdog (instant detection)")
        self.logger.info("="*60)
        self.logger.info(f"Vault path: {self.vault_path}")
        self.logger.info(f"Watching Inbox folder: {self.inbox_folder}")

        # Process any existing files first
        self.logger.info("Scanning for existing files in Inbox...")
        existing_files = self._scan_existing_files()
        if existing_files:
            self.logger.info(f"Found {len(existing_files)} existing file(s) to process")
            for filepath in existing_files:
                self.process_file(filepath)
        else:
            self.logger.info("No existing files to process")

        # Set up watchdog observer
        event_handler = InboxHandler(self)
        observer = Observer()
        observer.schedule(event_handler, str(self.inbox_folder), recursive=False)
        observer.start()
        self.logger.info("Watchdog observer started - waiting for new files...")
        self.logger.info("Press Ctrl+C to stop")
        self.logger.info("="*60)

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Watcher stopped by user")
            observer.stop()
        except Exception as e:
            self.logger.error(f"Watcher error: {e}", exc_info=True)
            observer.stop()

        observer.join()
        self.logger.info("Watcher shutdown complete")

    def run_with_polling(self):
        """Run using polling (fallback if watchdog not available)."""
        self.logger.info("Starting FileSystemWatcher with polling mode")
        self.logger.info(f"Vault path: {self.vault_path}")
        self.logger.info(f"Check interval: {self.check_interval} seconds")

        try:
            while True:
                # Scan for existing files
                files = self._scan_existing_files()
                for filepath in files:
                    self.process_file(filepath)

                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            self.logger.info("Watcher stopped by user")
        except Exception as e:
            self.logger.error(f"Watcher error: {e}", exc_info=True)
            raise

    def run(self):
        """Main run method - uses watchdog if available, otherwise polling."""
        if WATCHDOG_AVAILABLE:
            self.run_with_watchdog()
        else:
            self.run_with_polling()


def main():
    """Main entry point for the filesystem watcher."""
    if len(sys.argv) < 2:
        print("Usage: python filesystem_watcher.py <vault_path> [check_interval]")
        print("\nExample:")
        print("  python filesystem_watcher.py ./AI_Employee_Vault 30")
        print("\nNote: Uses watchdog for instant detection (recommended)")
        print("      Falls back to polling if watchdog not installed")
        sys.exit(1)

    vault_path = sys.argv[1]
    check_interval = int(sys.argv[2]) if len(sys.argv) > 2 else 5

    watcher = FileSystemWatcher(vault_path, check_interval)
    watcher.run()


if __name__ == '__main__':
    main()

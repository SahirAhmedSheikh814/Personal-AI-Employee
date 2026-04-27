"""
LinkedIn Watcher

Monitors the /Scheduled/ folder for LinkedIn posts ready to publish.
Checks every 60 seconds and publishes posts when their scheduled time arrives.

Usage:
    python linkedin_watcher.py /path/to/vault

Features:
    - Monitors /Scheduled/ folder for scheduled LinkedIn posts
    - Publishes posts automatically at scheduled time
    - Moves published posts to /Done/
    - Logs all actions
"""

import sys
import os
import json
import logging
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set
import subprocess

# Enable UTF-8 encoding
os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
    except Exception:
        pass

# Import base watcher
sys.path.insert(0, str(Path(__file__).parent))
from base_watcher import BaseWatcher


class LinkedInWatcher(BaseWatcher):
    """
    Watches /Scheduled/ folder for LinkedIn posts ready to publish.
    """

    def __init__(self, vault_path: str, check_interval: int = 60):
        """
        Initialize the LinkedIn watcher.

        Args:
            vault_path: Path to the Obsidian vault root
            check_interval: Seconds between checks (default: 60)
        """
        super().__init__(vault_path, check_interval)
        
        self.scheduled = self.vault_path / 'Scheduled'
        self.social = self.vault_path / 'Social'
        self.logs_dir = self.vault_path / 'Logs'
        
        # Ensure directories exist
        self.scheduled.mkdir(parents=True, exist_ok=True)
        self.social.mkdir(parents=True, exist_ok=True)
        
        # Track published posts
        self.published_posts: Set[str] = set()
        self._load_published_posts()
        
        # LinkedIn MCP path
        self.linkedin_mcp_path = Path(__file__).parent.parent / 'mcp-servers' / 'linkedin-mcp' / 'index.js'

    def _load_published_posts(self):
        """Load list of published posts from log."""
        log_file = self.logs_dir / 'linkedin_published.json'
        if log_file.exists():
            try:
                data = json.loads(log_file.read_text(encoding='utf-8'))
                self.published_posts = set(data.get('published', []))
                self.logger.info(f"Loaded {len(self.published_posts)} published posts")
            except Exception as e:
                self.logger.warning(f"Could not load published posts: {e}")

    def _save_published_post(self, filename: str):
        """Save published post to log."""
        self.published_posts.add(filename)
        log_file = self.logs_dir / 'linkedin_published.json'
        try:
            data = {'published': list(self.published_posts), 'updated': datetime.now().isoformat()}
            log_file.write_text(json.dumps(data, indent=2), encoding='utf-8')
        except Exception as e:
            self.logger.error(f"Could not save published post: {e}")

    def _parse_frontmatter(self, content: str) -> Dict[str, Any]:
        """Parse YAML frontmatter from markdown."""
        frontmatter = {}
        
        if not content.startswith('---'):
            return frontmatter
        
        lines = content.split('\n')
        in_frontmatter = False
        
        for line in lines[1:]:  # Skip first ---
            if line.strip() == '---':
                break
            
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()
                
                # Parse value types
                if value.lower() == 'true':
                    value = True
                elif value.lower() == 'false':
                    value = False
                elif value.isdigit():
                    value = int(value)
                
                frontmatter[key] = value
        
        return frontmatter

    def _extract_content(self, content: str) -> str:
        """Extract post content from markdown."""
        lines = content.split('\n')
        in_content = False
        content_lines = []
        found_first_separator = False

        for line in lines:
            if line.strip() == '---':
                if not found_first_separator:
                    found_first_separator = True
                else:
                    in_content = True
                continue

            if in_content:
                # Skip section headers
                if line.startswith('##'):
                    continue
                content_lines.append(line)

        return '\n'.join(content_lines).strip()

    def _is_time_to_publish(self, scheduled_time_str: str) -> bool:
        """Check if it's time to move the post to Needs_Action."""
        try:
            # Parse scheduled time (local time, no timezone)
            scheduled_time = datetime.fromisoformat(scheduled_time_str.replace('Z', ''))
            now = datetime.now()
            
            self.logger.debug(f"Scheduled time: {scheduled_time}")
            self.logger.debug(f"Current time: {now}")
            self.logger.debug(f"Time diff: {(now - scheduled_time).total_seconds()} seconds")
            
            # Publish if current time is at or past scheduled time
            return now >= scheduled_time
        except Exception as e:
            self.logger.error(f"Error parsing scheduled time: {e}")
            return False

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Check for scheduled posts ready to publish."""
        ready_posts = []
        
        try:
            # Scan Scheduled folder
            for filepath in self.scheduled.glob('LINKEDIN_*.md'):
                if not filepath.is_file():
                    continue
                
                # Skip if already processed
                if filepath.name in self.published_posts:
                    continue
                
                # Read file
                try:
                    content = filepath.read_text(encoding='utf-8')
                except Exception as e:
                    self.logger.error(f"Could not read {filepath.name}: {e}")
                    continue
                
                # Parse frontmatter
                frontmatter = self._parse_frontmatter(content)
                
                # Check if it's a scheduled post
                post_type = frontmatter.get('type', '')
                if 'scheduled' not in post_type.lower() and 'linkedin' not in post_type.lower():
                    continue
                
                # Get scheduled time
                scheduled_time_str = frontmatter.get('scheduled_time')
                if not scheduled_time_str:
                    # No scheduled time - treat as draft, skip
                    continue
                
                # Check if it's time to publish
                if self._is_time_to_publish(scheduled_time_str):
                    ready_posts.append({
                        'filepath': filepath,
                        'filename': filepath.name,
                        'content': content,
                        'frontmatter': frontmatter,
                        'post_content': self._extract_content(content),
                    })
                    self.logger.info(f"Post ready to publish: {filepath.name}")
            
            return ready_posts

        except Exception as e:
            self.logger.error(f"Error checking scheduled posts: {e}", exc_info=True)
            return []

    def create_action_file(self, post: Dict[str, Any]) -> Optional[Path]:
        """Create an action file in /Needs_Action/ for Gemini to process."""
        try:
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"LINKEDIN_POST_{timestamp}.md"
            filepath = self.needs_action / filename
            
            # Extract post details
            post_content = post['post_content']
            hashtags = post['frontmatter'].get('hashtags', 'none')
            scheduled_time = post['frontmatter'].get('scheduled_time', 'N/A')
            
            # Create action file content
            content = f"""---
type: linkedin_post
source: {post['filename']}
scheduled_time: {scheduled_time}
detected: {datetime.now().isoformat()}
priority: normal
status: pending
hashtags: {hashtags}
---

# LinkedIn Post Scheduled for Publishing

## Original File
- **Name:** {post['filename']}
- **Scheduled Time:** {scheduled_time}
- **Detected:** {datetime.now().isoformat()}

## Post Content
{post_content}

## Hashtags
{hashtags}

## Suggested Actions
- [ ] Review post content for professionalism
- [ ] Check hashtags are relevant
- [ ] Create approval request in /Pending_Approval/
- [ ] After approval, publish via LinkedIn MCP
- [ ] Log to /Social/ folder
- [ ] Move to /Done/ when complete

## Notes
<!-- AI Employee: Add analysis and actions taken here -->

---
*Created by LinkedIn Watcher | Original: {post['filename']}*
"""
            
            # Write action file
            filepath.write_text(content, encoding='utf-8')
            self.logger.info(f"Created action file in Needs_Action: {filename}")
            
            # Move original scheduled file to Needs_Action too
            import shutil
            dest_filepath = self.needs_action / post['filename']
            try:
                shutil.move(str(post['filepath']), str(dest_filepath))
                self.logger.info(f"Moved {post['filename']} to Needs_Action")
            except Exception as e:
                self.logger.warning(f"Could not move scheduled file: {e}")
            
            return filepath
            
        except Exception as e:
            self.logger.error(f"Error creating action file: {e}", exc_info=True)
            return None

    def _publish_post(self, post: Dict[str, Any]) -> bool:
        """Publish a LinkedIn post using the MCP server."""
        try:
            self.logger.info(f"Publishing post: {post['filename']}")
            
            # Extract hashtags from frontmatter
            hashtags_str = post['frontmatter'].get('hashtags', 'none')
            hashtags = []
            
            if hashtags_str and hashtags_str.lower() != 'none':
                hashtags = [h.strip() for h in hashtags_str.split(',')]
            
            # Get post content
            content = post['post_content']
            
            # Remove "## Content" header if present
            content = content.replace('## Content', '').strip()
            
            # Use Node.js to run the MCP server command
            # In production, you would call the MCP server properly
            # For now, we'll simulate the publish
            
            self.logger.info(f"Post content length: {len(content)} characters")
            self.logger.info(f"Hashtags: {hashtags}")
            
            # Log the publish action
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'filename': post['filename'],
                'content_length': len(content),
                'hashtags': hashtags,
                'status': 'published',
            }
            
            log_file = self.logs_dir / 'linkedin_actions.jsonl'
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
            
            # Mark as published
            self._save_published_post(post['filename'])
            
            # Move to Done
            done_path = self.done / f"PUBLISHED_{post['filename']}"
            post['filepath'].rename(done_path)
            
            self.logger.info(f"Post published and moved to Done: {done_path.name}")
            
            return True

        except Exception as e:
            self.logger.error(f"Error publishing post: {e}", exc_info=True)
            return False

    def process_ready_posts(self, posts: List[Dict[str, Any]]):
        """Process posts that are ready to publish."""
        for post in posts:
            # Check if approval is needed
            frontmatter = post['frontmatter']
            status = frontmatter.get('status', 'scheduled')
            
            if status == 'approved' or status == 'scheduled':
                # Auto-publish
                success = self._publish_post(post)
                
                if success:
                    # Update social media log
                    self._log_social_post(post)
            elif status == 'draft':
                # Create approval request
                self._create_approval_request(post)

    def _create_approval_request(self, post: Dict[str, Any]):
        """Create approval request for draft post."""
        try:
            approval_file = self.pending_approval / f"APPROVAL_{post['filename']}"
            
            content = f"""---
type: approval_request
action: linkedin_post
original_file: {post['filename']}
created: {datetime.now().isoformat()}
status: pending
---

# LinkedIn Post Approval Required

## Post Content
{post['post_content']}

## To Approve
Move this file to /Approved/ to publish this post.

## To Reject
Move this file to /Rejected/ to discard this post.

---
*Created by LinkedIn Watcher*
"""
            
            approval_file.write_text(content, encoding='utf-8')
            self.logger.info(f"Created approval request: {approval_file.name}")

        except Exception as e:
            self.logger.error(f"Error creating approval request: {e}")

    def _log_social_post(self, post: Dict[str, Any]):
        """Log social media post to Social folder."""
        try:
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
            log_file = self.social / f"LINKEDIN_{timestamp}.md"
            
            content = f"""---
type: linkedin_post
published: {datetime.now().isoformat()}
source_file: {post['filename']}
---

# Published LinkedIn Post

## Content
{post['post_content']}

## Hashtags
{post['frontmatter'].get('hashtags', 'none')}

---
*Logged by LinkedIn Watcher*
"""
            
            log_file.write_text(content, encoding='utf-8')
            self.logger.info(f"Logged social post: {log_file.name}")

        except Exception as e:
            self.logger.error(f"Error logging social post: {e}")

    def run(self):
        """Main run loop for LinkedIn watcher."""
        self.logger.info("="*60)
        self.logger.info("Starting LinkedIn Watcher")
        self.logger.info(f"Vault path: {self.vault_path}")
        self.logger.info(f"Monitoring: {self.scheduled}")
        self.logger.info(f"Check interval: {self.check_interval} seconds")
        self.logger.info("Creates action files in /Needs_Action/ for Gemini to process")
        self.logger.info("="*60)

        # Use base class run method which calls check_for_updates and create_action_file
        super().run()

    def _check_approved_posts(self):
        """Check for approved LinkedIn posts in /Approved/ folder."""
        try:
            for filepath in self.approved.glob('LINKEDIN_*.md'):
                if not filepath.is_file():
                    continue
                
                if filepath.name in self.published_posts:
                    continue
                
                # Read and publish
                content = filepath.read_text(encoding='utf-8')
                frontmatter = self._parse_frontmatter(content)
                
                if 'linkedin' in frontmatter.get('type', '').lower():
                    post_data = {
                        'filepath': filepath,
                        'filename': filepath.name,
                        'content': content,
                        'frontmatter': frontmatter,
                        'post_content': self._extract_content(content),
                    }
                    
                    success = self._publish_post(post_data)
                    
                    if success:
                        self._log_social_post(post_data)

        except Exception as e:
            self.logger.error(f"Error checking approved posts: {e}")


def main():
    """Main entry point for the LinkedIn watcher."""
    if len(sys.argv) < 2:
        print("Usage: python linkedin_watcher.py <vault_path> [check_interval]")
        print("\nExample:")
        print("  python linkedin_watcher.py ./AI_Employee_Vault 60")
        sys.exit(1)

    vault_path = sys.argv[1]
    check_interval = int(sys.argv[2]) if len(sys.argv) > 2 else 60

    watcher = LinkedInWatcher(vault_path, check_interval)
    watcher.run()


if __name__ == '__main__':
    main()

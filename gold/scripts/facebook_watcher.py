"""
Facebook Watcher

Monitors Facebook for scheduled posts, comments, and messages using Facebook Graph API.
Checks every 60 seconds and processes posts when their scheduled time arrives.
Also monitors for incoming comments and messages to detect leads.

Usage:
    python facebook_watcher.py /path/to/vault

Features:
    - Monitors /Scheduled/ folder for scheduled Facebook posts
    - Publishes posts automatically at scheduled time (after approval)
    - Monitors Facebook comments for leads
    - Monitors Facebook messages
    - Detects leads and creates invoices via Odoo
    - Logs all actions
"""

import sys
import os
import json
import logging
import time
import requests
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set
from dotenv import load_dotenv

# Enable UTF-8 encoding
os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
    except Exception:
        pass

# Load environment variables
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Import base watcher
sys.path.insert(0, str(Path(__file__).parent))
from base_watcher import BaseWatcher


class FacebookWatcher(BaseWatcher):
    """
    Watches Facebook for scheduled posts, comments, and messages.
    Uses Facebook Graph API for all operations.
    """

    def __init__(self, vault_path: str, check_interval: int = 60):
        """
        Initialize the Facebook watcher.

        Args:
            vault_path: Path to the Obsidian vault root
            check_interval: Seconds between checks (default: 60)
        """
        super().__init__(vault_path, check_interval)

        self.scheduled = self.vault_path / 'Scheduled'
        self.social = self.vault_path / 'Social'
        self.logs_dir = self.vault_path / 'Logs'
        self.invoices = self.vault_path / 'Invoices'

        # Ensure directories exist
        self.scheduled.mkdir(parents=True, exist_ok=True)
        self.social.mkdir(parents=True, exist_ok=True)
        self.invoices.mkdir(parents=True, exist_ok=True)

        # Track published posts
        self.published_posts: Set[str] = set()
        self._load_published_posts()

        # Facebook Graph API configuration
        self.access_token = os.getenv('FACEBOOK_ACCESS_TOKEN', '')
        self.app_id = os.getenv('FACEBOOK_APP_ID', '')
        self.app_secret = os.getenv('FACEBOOK_APP_SECRET', '')
        self.page_id = os.getenv('FACEBOOK_PAGE_ID', 'me')
        self.api_version = os.getenv('FACEBOOK_API_VERSION', 'v19.0')

        self.graph_api_base = f'https://graph.facebook.com/{self.api_version}'

        # Lead detection keywords
        self.lead_keywords = ['interested', 'pricing', 'price', 'cost', 'contact', 
                             'buy', 'purchase', 'service', 'help', 'how', 'more info', 
                             'tell me more', 'quote', 'invoice']

        # Track processed comments/messages
        self.processed_interactions: Set[str] = set()
        self._load_processed_interactions()

    def _load_published_posts(self):
        """Load list of published posts from log."""
        log_file = self.logs_dir / 'facebook_published.json'
        if log_file.exists():
            try:
                data = json.loads(log_file.read_text(encoding='utf-8'))
                self.published_posts = set(data.get('published', []))
                self.logger.info(f"Loaded {len(self.published_posts)} published Facebook posts")
            except Exception as e:
                self.logger.warning(f"Could not load published posts: {e}")

    def _save_published_post(self, filename: str):
        """Save published post to log."""
        self.published_posts.add(filename)
        log_file = self.logs_dir / 'facebook_published.json'
        try:
            data = {'published': list(self.published_posts), 'updated': datetime.now().isoformat()}
            log_file.write_text(json.dumps(data, indent=2), encoding='utf-8')
        except Exception as e:
            self.logger.error(f"Could not save published post: {e}")

    def _load_processed_interactions(self):
        """Load previously processed comments/messages."""
        log_file = self.logs_dir / 'facebook_interactions.json'
        if log_file.exists():
            try:
                data = json.loads(log_file.read_text(encoding='utf-8'))
                self.processed_interactions = set(data.get('processed', []))
                self.logger.info(f"Loaded {len(self.processed_interactions)} processed interactions")
            except Exception as e:
                self.logger.warning(f"Could not load processed interactions: {e}")

    def _save_processed_interaction(self, interaction_id: str):
        """Save processed interaction to log."""
        self.processed_interactions.add(interaction_id)
        log_file = self.logs_dir / 'facebook_interactions.json'
        try:
            data = {'processed': list(self.processed_interactions), 'updated': datetime.now().isoformat()}
            log_file.write_text(json.dumps(data, indent=2), encoding='utf-8')
        except Exception as e:
            self.logger.error(f"Could not save processed interaction: {e}")

    def _graph_api_request(self, endpoint: str, method: str = "GET", data: Dict = None) -> Dict:
        """Make a Facebook Graph API request."""
        try:
            url = f'{self.graph_api_base}/{endpoint}'
            params = {
                'access_token': self.access_token
            }

            # Add data to params for GET requests, or to body for POST
            if data:
                if method == "GET":
                    params.update(data)
                    response = requests.get(url, params=params, timeout=30)
                elif method == "POST":
                    # Facebook Graph API expects form data, not JSON
                    response = requests.post(url, params=params, data=data, timeout=30)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
            else:
                if method == "GET":
                    response = requests.get(url, params=params, timeout=30)
                elif method == "POST":
                    response = requests.post(url, params=params, timeout=30)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            return response.json()

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Facebook API request failed: {e}")
            return {}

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
        """Extract post content from markdown by looking for '## Post Content'."""
        post_content_marker = '## Post Content'
        
        if post_content_marker in content:
            # Get everything after the '## Post Content' marker
            after_marker = content.split(post_content_marker, 1)[1]
            
            # Find the start of the actual content within this section, ignoring empty lines immediately after the marker
            lines = after_marker.strip().split('\n')
            clean_lines = []
            for line in lines:
                if line.strip() == '---': # Stop if another frontmatter separator is found
                    break
                clean_lines.append(line)
            
            # Join and clean up any remaining leading/trailing whitespace
            return '\n'.join(clean_lines).strip()
        
        # Fallback if '## Post Content' marker is not found (should not happen for generated scheduled posts)
        self.logger.warning("Could not find '## Post Content' marker in scheduled file. Returning full content.")
        return content.strip()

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
            for filepath in self.scheduled.glob('FACEBOOK_*.md'):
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
                if 'scheduled' not in post_type.lower() and 'facebook' not in post_type.lower():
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
                    self.logger.info(f"Facebook post ready to publish: {filepath.name}")

            return ready_posts

        except Exception as e:
            self.logger.error(f"Error checking scheduled Facebook posts: {e}", exc_info=True)
            return []

    def create_action_file(self, post: Dict[str, Any]) -> Optional[Path]:
        """Create an action file in /Needs_Action/ for Gemini to process."""
        try:
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"FACEBOOK_POST_{timestamp}.md"
            filepath = self.needs_action / filename

            # Extract post details
            post_content = post['post_content']
            hashtags = post['frontmatter'].get('hashtags', 'none')
            scheduled_time = post['frontmatter'].get('scheduled_time', 'N/A')
            link = post['frontmatter'].get('link', 'none')

            # Create action file content
            content = f"""---
type: facebook_post
source: {post['filename']}
scheduled_time: {scheduled_time}
detected: {datetime.now().isoformat()}
priority: normal
status: pending
hashtags: {hashtags}
link: {link}
---

# Facebook Post Scheduled for Publishing

## Original File
- **Name:** {post['filename']}
- **Scheduled Time:** {scheduled_time}
- **Detected:** {datetime.now().isoformat()}

## Post Content
{post_content}

## Hashtags
{hashtags}

## Link
{link}

## Suggested Actions
- [ ] Review post content for professionalism
- [ ] Check hashtags are relevant
- [ ] Create approval request in /Pending_Approval/
- [ ] After approval, publish via Facebook Graph API MCP
- [ ] Log to /Social/ folder
- [ ] Move to /Done/ when complete

## Notes
<!-- AI Employee: Add analysis and actions taken here -->

---
*Created by Facebook Watcher | Original: {post['filename']}*
"""

            # Write action file
            filepath.write_text(content, encoding='utf-8')
            self.logger.info(f"Created Facebook action file in Needs_Action: {filename}")

            return filepath

        except Exception as e:
            self.logger.error(f"Error creating Facebook action file: {e}", exc_info=True)
            return None

    def _publish_post(self, post: Dict[str, Any]) -> bool:
        """Publish a Facebook post using the Graph API."""
        try:
            self.logger.info(f"Publishing Facebook post: {post['filename']}")

            # Extract hashtags from frontmatter
            hashtags_str = post['frontmatter'].get('hashtags', 'none')
            hashtags = []

            if hashtags_str and hashtags_str.lower() != 'none':
                hashtags = [h.strip() for h in hashtags_str.split(',')]

            # Get post content
            content = post['post_content']

            # Remove "## Content" header if present
            content = content.replace('## Content', '').strip()

            # Format hashtags
            hashtag_text = ' '.join([h if h.startswith('#') else f'#{h}' for h in hashtags])
            full_content = f"{content}\n\n{hashtag_text}" if hashtags else content

            # Get link if present
            link = post['frontmatter'].get('link', 'none')

            # Publish via Graph API
            if not self.access_token:
                self.logger.error("Facebook access token not configured")
                return False

            endpoint = f'{self.page_id}/feed'
            data = {
                'message': full_content
            }

            if link and link.lower() != 'none':
                data['link'] = link

            response = self._graph_api_request(endpoint, method="POST", data=data)

            if 'id' in response:
                post_id = response['id']
                self.logger.info(f"Facebook post published successfully! Post ID: {post_id}")

                # Log the publish action
                log_entry = {
                    'timestamp': datetime.now().isoformat(),
                    'filename': post['filename'],
                    'facebook_post_id': post_id,
                    'content_length': len(content),
                    'hashtags': hashtags,
                    'status': 'published',
                }

                log_file = self.logs_dir / 'facebook_actions.jsonl'
                with open(log_file, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(log_entry) + '\n')

                # Mark as published
                self._save_published_post(post['filename'])

                # Move to Done
                done_path = self.done / f"PUBLISHED_FACEBOOK_{post['filename']}"
                if post['filepath'].exists():
                    post['filepath'].rename(done_path)

                self.logger.info(f"Facebook post published and moved to Done: {done_path.name}")

                return True
            else:
                self.logger.error(f"Facebook API did not return post ID: {response}")
                return False

        except Exception as e:
            self.logger.error(f"Error publishing Facebook post: {e}", exc_info=True)
            return False

    def _log_social_post(self, post: Dict[str, Any]):
        """Log social media post to Social folder."""
        try:
            timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
            log_file = self.social / f"FACEBOOK_{timestamp}.md"

            content = f"""---
type: facebook_post
published: {datetime.now().isoformat()}
source_file: {post['filename']}
---

# Published Facebook Post

## Content
{post['post_content']}

## Hashtags
{post['frontmatter'].get('hashtags', 'none')}

---
*Logged by Facebook Watcher*
"""

            log_file.write_text(content, encoding='utf-8')
            self.logger.info(f"Logged Facebook social post: {log_file.name}")

        except Exception as e:
            self.logger.error(f"Error logging Facebook social post: {e}")

    def monitor_comments_and_messages(self):
        """
        Monitor Facebook for new comments and messages to detect leads.
        First checks comments on recent posts, then checks for unread private messages.
        """
        # 1. Monitor Comments (Original Logic)
        try:
            if not self.access_token:
                self.logger.warning("Facebook access token not configured, skipping all monitoring.")
                return

            self.logger.info("Checking for new comments on recent posts...")
            posts_response = self._graph_api_request(
                f'{self.page_id}/posts',
                data={'fields': 'id,message,created_time', 'limit': 10}
            )
            posts = posts_response.get('data', [])

            for post in posts:
                post_id = post.get('id')
                if not post_id:
                    continue
                
                comments_response = self._graph_api_request(
                    f'{post_id}/comments',
                    data={'fields': 'id,from,message,created_time', 'limit': 50}
                )
                comments = comments_response.get('data', [])

                for comment in comments:
                    comment_id = comment.get('id')
                    if not comment_id or comment_id in self.processed_interactions:
                        continue
                    
                    self._save_processed_interaction(comment_id)
                    message = (comment.get('message', '') or '').lower()
                    if any(keyword in message for keyword in self.lead_keywords):
                        self.logger.info(f"🎯 Potential lead detected from Facebook comment: {comment.get('from', {}).get('name', 'Unknown')}")
                        self._create_lead_action_file(
                            lead_type='facebook_comment',
                            source_id=comment_id,
                            from_name=comment.get('from', {}).get('name', 'Unknown'),
                            message=comment.get('message', ''),
                            post_context=post.get('message', '')[:200] if post.get('message') else 'No context',
                            created_time=comment.get('created_time', datetime.now().isoformat())
                        )
        except Exception as e:
            self.logger.error(f"Error monitoring Facebook comments: {e}", exc_info=True)

        # 2. Monitor Private Messages (New Logic)
        try:
            if not self.access_token:
                return # Already warned above

            self.logger.info("Checking for new private messages...")
            conversations_response = self._graph_api_request(
                f'{self.page_id}/conversations',
                data={
                    'fields': 'id,unread_count,participants,messages.limit(1){id,from,message,created_time}',
                    'limit': 25
                }
            )
            conversations = conversations_response.get('data', [])

            for convo in conversations:
                if convo.get('unread_count', 0) > 0:
                    messages = convo.get('messages', {}).get('data', [])
                    if not messages:
                        continue
                    
                    latest_message = messages[0]
                    message_id = latest_message.get('id')

                    if not message_id or message_id in self.processed_interactions:
                        continue
                        
                    self._save_processed_interaction(message_id)
                    message_text = (latest_message.get('message', '') or '').lower()

                    if any(keyword in message_text for keyword in self.lead_keywords):
                        participants = convo.get('participants', {}).get('data', [])
                        user_participant = next((p for p in participants if p.get('id') != self.page_id), None)
                        from_name = user_participant.get('name', 'Unknown User') if user_participant else 'Unknown User'

                        self.logger.info(f"Potential lead detected from Facebook message from '{from_name}'")
                        self._create_lead_action_file(
                            lead_type='facebook_message',
                            source_id=message_id,
                            from_name=from_name,
                            message=latest_message.get('message', ''),
                            post_context='Direct Message',
                            created_time=latest_message.get('created_time', datetime.now().isoformat())
                        )
        except Exception as e:
            self.logger.error(f"Error monitoring Facebook messages: {e}", exc_info=True)

    def _create_lead_action_file(self, lead_type: str, source_id: str, from_name: str, 
                                  message: str, post_context: str, created_time: str):
        """Create an action file for a detected lead."""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"FACEBOOK_LEAD_{timestamp}.md"
            filepath = self.needs_action / filename

            content = f"""---
type: facebook_lead
lead_type: {lead_type}
source_id: {source_id}
from: {from_name}
detected: {datetime.now().isoformat()}
priority: high
status: pending
---

# Facebook Lead Detected

## Lead Information
- **Type:** {lead_type}
- **From:** {from_name}
- **Message:** {message}
- **Post Context:** {post_context}
- **Detected:** {datetime.now().isoformat()}

## Suggested Actions
- [ ] Review lead details
- [ ] Generate invoice via Odoo MCP if applicable
- [ ] Create follow-up response
- [ ] Add to /Contacts/ if new contact
- [ ] Move to /Done/ when complete

## Notes
<!-- AI Employee: Add analysis and actions taken here -->

---
*Created by Facebook Watcher | Lead Detection*
"""

            filepath.write_text(content, encoding='utf-8')
            self.logger.info(f"Created Facebook lead action file: {filename}")

        except Exception as e:
            self.logger.error(f"Error creating Facebook lead action file: {e}", exc_info=True)

    def run(self):
        """Main run loop for Facebook watcher."""
        self.logger.info("="*60)
        self.logger.info("Starting Facebook Watcher")
        self.logger.info(f"Vault path: {self.vault_path}")
        self.logger.info(f"Monitoring: {self.scheduled}")
        self.logger.info(f"Check interval: {self.check_interval} seconds")
        self.logger.info("Creates action files in /Needs_Action/ for Gemini")
        self.logger.info(f"Facebook Page ID: {self.page_id}")
        self.logger.info("="*60)

        # Check if configured
        if not self.access_token:
            self.logger.warning("⚠️  FACEBOOK_ACCESS_TOKEN not set in .env")
            self.logger.warning("Facebook posting will not work. Please configure credentials.")

        # Use base class run method which calls check_for_updates and create_action_file
        # Additionally monitor comments/leads on each cycle
        try:
            while True:
                try:
                    # Check for scheduled posts
                    items = self.check_for_updates()
                    for item in items:
                        new_action_file = self.create_action_file(item)
                        # After creating the new action file, remove the original from /Scheduled
                        if new_action_file and new_action_file.exists():
                            original_filepath = item.get('filepath')
                            if original_filepath and original_filepath.exists():
                                try:
                                    original_filepath.unlink()
                                    self.logger.info(f"Original scheduled file removed: {original_filepath.name}")
                                except Exception as e:
                                    self.logger.error(f"Failed to remove original scheduled file {original_filepath.name}: {e}")

                    # Monitor comments and messages for leads
                    self.monitor_comments_and_messages()

                except Exception as e:
                    self.logger.error(f"Error in Facebook watcher loop: {e}", exc_info=True)

                time.sleep(self.check_interval)

        except KeyboardInterrupt:
            self.logger.info("Facebook Watcher stopped by user")
        except Exception as e:
            self.logger.error(f"Fatal error in Facebook Watcher: {e}", exc_info=True)
            raise


def main():
    """Main entry point for the Facebook watcher."""
    if len(sys.argv) < 2:
        print("Usage: python facebook_watcher.py <vault_path> [check_interval]")
        print("\nExample:")
        print("  python facebook_watcher.py ./AI_Employee_Vault 60")
        sys.exit(1)

    vault_path = sys.argv[1]
    check_interval = int(sys.argv[2]) if len(sys.argv) > 2 else 60

    watcher = FacebookWatcher(vault_path, check_interval)
    watcher.run()


if __name__ == '__main__':
    main()

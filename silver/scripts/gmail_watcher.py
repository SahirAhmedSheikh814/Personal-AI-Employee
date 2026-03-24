"""
Gmail Watcher

Monitors Gmail for new unread emails and creates action files in Needs_Action folder.
Uses Gmail API to fetch emails.

Usage:
    python gmail_watcher.py /path/to/vault

Setup:
    1. Enable Gmail API in Google Cloud Console
    2. Download credentials.json to the silver directory
    3. First run will require OAuth authorization
"""

import sys
import os
import base64
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional, Set
from email.parser import Parser

# Enable UTF-8 encoding
os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
    except Exception:
        pass

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from google.auth.transport.requests import Request
    from google.auth.exceptions import RefreshError
    from google.oauth2 import service_account
    GMAIL_AVAILABLE = True
except ImportError:
    GMAIL_AVAILABLE = False
    print("Warning: Google libraries not installed. Install with: pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client")

# Import base watcher
sys.path.insert(0, str(Path(__file__).parent))
from base_watcher import BaseWatcher


# Gmail API scopes - Using readonly first, then request additional scopes
SCOPES = [
    'https://mail.google.com/',  # Full mail access (combines all gmail scopes)
]


class GmailWatcher(BaseWatcher):
    """
    Watches Gmail for new unread emails and creates action files.
    """

    def __init__(self, vault_path: str, credentials_path: str, check_interval: int = 120):
        """
        Initialize the Gmail watcher.

        Args:
            vault_path: Path to the Obsidian vault root
            credentials_path: Path to Gmail credentials.json
            check_interval: Seconds between checks (default: 120)
        """
        super().__init__(vault_path, check_interval)
        
        self.credentials_path = Path(credentials_path)
        self.token_path = self.vault_path / '.gmail_token.json'
        self.service = None
        self.contacts_file = self.vault_path / 'Contacts' / 'known_contacts.json'
        
        # Load known contacts
        self.known_contacts = self._load_known_contacts()
        
        # Keywords that indicate urgency
        self.urgent_keywords = ['urgent', 'asap', 'invoice', 'payment', 'help', 'important', 'contract', 'legal']
        
        # Initialize Gmail service
        self._initialize_service()

    def _load_known_contacts(self) -> Set[str]:
        """Load known contacts from Contacts folder."""
        contacts = set()
        contacts_dir = self.vault_path / 'Contacts'
        
        if contacts_dir.exists():
            # Load from contact files
            for contact_file in contacts_dir.glob('*.md'):
                try:
                    content = contact_file.read_text(encoding='utf-8')
                    # Extract email from frontmatter
                    if 'email:' in content.lower():
                        for line in content.split('\n'):
                            if line.lower().startswith('email:'):
                                email = line.split(':', 1)[1].strip()
                                contacts.add(email.lower())
                except Exception as e:
                    self.logger.debug(f"Could not read contact file: {e}")
        
        return contacts

    def _initialize_service(self):
        """Initialize Gmail API service."""
        if not GMAIL_AVAILABLE:
            self.logger.error("Gmail libraries not available")
            return

        if not self.credentials_path.exists():
            self.logger.error(f"Credentials file not found: {self.credentials_path}")
            return

        try:
            creds = None
            
            # Load existing token
            if self.token_path.exists():
                try:
                    creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)
                    self.logger.info("Loaded existing Gmail token")
                except Exception as e:
                    self.logger.warning(f"Could not load token: {e}")
                    creds = None

            # Refresh or get new credentials
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    try:
                        creds.refresh(Request())
                        self.logger.info("Refreshed Gmail credentials")
                    except RefreshError as e:
                        self.logger.error(f"Could not refresh token: {e}")
                        self.logger.error("Please re-authorize Gmail access")
                        return
                else:
                    # Need to authorize
                    self.logger.info("Starting OAuth flow for Gmail...")
                    try:
                        flow = InstalledAppFlow.from_client_secrets_file(
                            str(self.credentials_path), SCOPES
                        )
                        creds = flow.run_local_server(port=0, open_browser=False)
                        
                        if creds:
                            # Save token
                            self.token_path.write_text(creds.to_json(), encoding='utf-8')
                            self.logger.info("Gmail authorization successful")
                    except Exception as e:
                        self.logger.error(f"OAuth flow failed: {e}")
                        self.logger.info("To authorize: Run this script and follow the OAuth link")
                        return

            # Build service
            self.service = build('gmail', 'v1', credentials=creds)
            self.logger.info("Gmail service initialized")

        except Exception as e:
            self.logger.error(f"Error initializing Gmail service: {e}", exc_info=True)

    def _is_known_contact(self, email: str) -> bool:
        """Check if email is from a known contact."""
        email_lower = email.lower()
        
        # Check exact match
        if email_lower in self.known_contacts:
            return True
        
        # Check domain match (same company)
        for known in self.known_contacts:
            if known.endswith('@' + email_lower.split('@')[1]):
                return True
        
        return False

    def _detect_priority(self, subject: str, snippet: str) -> str:
        """Detect email priority based on content."""
        text = (subject + ' ' + snippet).lower()
        
        # Check for urgent keywords
        for keyword in self.urgent_keywords:
            if keyword in text:
                return 'high'
        
        # Check for questions (may need response)
        if '?' in subject or '?' in snippet:
            return 'normal'
        
        return 'low'

    def _extract_email_addresses(self, headers: List[Dict]) -> Dict[str, str]:
        """Extract email addresses from headers."""
        emails = {}
        for header in headers:
            name = header.get('name', '')
            value = header.get('value', '')
            
            if name in ['From', 'To', 'Cc', 'Reply-To']:
                # Extract email from format like "Name <email@example.com>"
                if '<' in value and '>' in value:
                    email = value.split('<')[1].split('>')[0].strip()
                else:
                    email = value.strip()
                
                emails[name] = email
        
        return emails

    def _get_email_body(self, payload: Dict) -> str:
        """Extract email body from payload."""
        body = ""
        
        if 'parts' in payload:
            # Multipart message
            for part in payload['parts']:
                mime_type = part.get('mimeType', '')
                
                # Prefer plain text, fallback to HTML
                if mime_type == 'text/plain' and 'data' in part['body']:
                    body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='replace')
                    break
                elif mime_type == 'text/html' and 'data' in part['body'] and not body:
                    body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='replace')
        elif 'body' in payload and 'data' in payload['body']:
            # Simple message
            body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8', errors='replace')
        
        # Truncate if too long
        if len(body) > 2000:
            body = body[:2000] + "... (truncated)"
        
        return body

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Check for new unread emails."""
        if not self.service:
            self.logger.warning("Gmail service not initialized")
            return []

        try:
            # Search for unread emails
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=20
            ).execute()

            messages = results.get('messages', [])
            new_emails = []

            for msg in messages:
                msg_id = msg['id']
                
                # Skip if already processed
                if msg_id in self.processed_ids:
                    continue

                # Get full message
                message = self.service.users().messages().get(
                    userId='me',
                    id=msg_id,
                    format='full'
                ).execute()

                # Extract headers
                headers = message['payload'].get('headers', [])
                email_data = self._extract_email_addresses(headers)
                
                from_email = email_data.get('From', 'Unknown')
                from_name = from_email
                if '<' in from_email:
                    from_name = from_email.split('<')[0].strip()
                    from_email = from_email.split('<')[1].split('>')[0].strip()
                
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
                date = next((h['value'] for h in headers if h['name'] == 'Date'), 'Unknown')
                snippet = message.get('snippet', '')
                
                # Get body
                body = self._get_email_body(message['payload'])
                
                # Determine priority
                priority = self._detect_priority(subject, snippet)
                
                # Check if known contact
                is_known = self._is_known_contact(from_email)
                
                new_emails.append({
                    'id': msg_id,
                    'from_email': from_email,
                    'from_name': from_name,
                    'subject': subject,
                    'date': date,
                    'snippet': snippet,
                    'body': body,
                    'priority': priority,
                    'is_known_contact': is_known,
                    'thread_id': message.get('threadId'),
                })

                self.processed_ids.add(msg_id)

            return new_emails

        except Exception as e:
            self.logger.error(f"Error checking Gmail: {e}", exc_info=True)
            
            # Try to reinitialize service on error
            self._initialize_service()
            return []

    def create_action_file(self, email: Dict[str, Any]) -> Optional[Path]:
        """Create an action file for a new email."""
        try:
            # Generate filename
            safe_subject = "".join(c if c.isalnum() or c in ' -_' else '_' for c in email['subject'][:50])
            safe_from = email['from_email'].split('@')[0]
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            filename = f"EMAIL_{safe_from}_{safe_subject}_{timestamp}.md"
            filepath = self.needs_action / filename

            # Determine suggested actions
            suggested_actions = []
            
            if email['priority'] == 'high':
                suggested_actions.append("- [ ] **URGENT**: Respond within 4 hours")
            
            if not email['is_known_contact']:
                suggested_actions.append("- [ ] Verify sender identity")
                suggested_actions.append("- [ ] Check if requires approval before responding")
            
            if 'invoice' in email['subject'].lower() or 'payment' in email['subject'].lower():
                suggested_actions.append("- [ ] Review financial details")
                suggested_actions.append("- [ ] Create approval request if payment needed")
            
            if '?' in email['subject'] or '?' in email['snippet']:
                suggested_actions.append("- [ ] Draft response")
            
            # Default actions
            suggested_actions.extend([
                "- [ ] Read full email content",
                "- [ ] Determine required action",
                "- [ ] Mark email as read in Gmail",
                "- [ ] Move to /Done/ when complete",
            ])

            # Create action file content
            content = f"""---
type: email
from: {email['from_name']} <{email['from_email']}>
subject: {email['subject']}
received: {email['date']}
detected: {datetime.now().isoformat()}
priority: {email['priority']}
status: unread
is_known_contact: {str(email['is_known_contact']).lower()}
gmail_id: {email['id']}
thread_id: {email['thread_id']}
---

# Email: {email['subject']}

## Sender
- **Name:** {email['from_name']}
- **Email:** {email['from_email']}
- **Known Contact:** {'✅ Yes' if email['is_known_contact'] else '❌ No'}

## Email Content
{email['body']}

## Suggested Actions
{chr(10).join(suggested_actions)}

## Response Draft
<!-- Draft your response here -->


## Notes
<!-- AI Employee: Add analysis and actions taken here -->

---
*Created by Gmail Watcher | Gmail ID: {email['id']}*
"""

            # Write file
            filepath.write_text(content, encoding='utf-8')
            self.logger.info(f"Created action file for email from {email['from_email']}: {filename}")
            
            return filepath

        except Exception as e:
            self.logger.error(f"Error creating action file: {e}", exc_info=True)
            return None

    def mark_email_read(self, gmail_id: str):
        """Mark an email as read in Gmail."""
        if not self.service:
            return
        
        try:
            self.service.users().messages().modify(
                userId='me',
                id=gmail_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            self.logger.info(f"Marked email {gmail_id} as read")
        except Exception as e:
            self.logger.error(f"Error marking email as read: {e}")


def main():
    """Main entry point for the Gmail watcher."""
    if len(sys.argv) < 2:
        print("Usage: python gmail_watcher.py <vault_path> [check_interval]")
        print("\nExample:")
        print("  python gmail_watcher.py ./AI_Employee_Vault 120")
        print("\nNote: First run will require Gmail OAuth authorization")
        sys.exit(1)

    vault_path = sys.argv[1]
    check_interval = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    
    # Find credentials file
    credentials_path = Path(vault_path).parent / 'credentials.json'
    if not credentials_path.exists():
        # Try current directory
        credentials_path = Path('credentials.json')
    
    if not credentials_path.exists():
        print(f"Error: credentials.json not found")
        print("Please download from Google Cloud Console")
        sys.exit(1)

    watcher = GmailWatcher(vault_path, str(credentials_path), check_interval)
    watcher.run()


if __name__ == '__main__':
    main()

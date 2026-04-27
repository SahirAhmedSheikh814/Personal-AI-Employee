"""
Facebook Post Generator

Generate professional Facebook posts using Gemini.
Provide a detailed prompt with topic, context, and scheduled time.

Usage:
    python generate_facebook_post.py "<your full prompt>"

Examples:
    python generate_facebook_post.py "Write a post about our new AI automation service. Schedule for 9/3/2026 5:15 AM"
    python generate_facebook_post.py "Create a post about business productivity tips. Make it engaging. Schedule for tomorrow 10 AM"
    python generate_facebook_post.py "Write about our company milestone achievement. Keep it professional. Schedule for 3/10/2026 2:00 PM"
"""

import sys
import os
import subprocess
from pathlib import Path
from datetime import datetime, timedelta

# Enable UTF-8 encoding
os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

if sys.platform == 'win32':
    try:
        os.system('chcp 65001 >nul 2>&1')
    except Exception:
        pass

# Get vault path
VAULT_PATH = Path(__file__).parent.parent / 'AI_Employee_Vault'
SCHEDULED_PATH = VAULT_PATH / 'Scheduled'

# Ensure Scheduled folder exists
SCHEDULED_PATH.mkdir(parents=True, exist_ok=True)


def generate_post_with_qwen(user_prompt: str) -> str:
    """Generate a professional Facebook post using Gemini with full prompt."""
    print(f"\nAsking Gemini to generate Facebook post...\n")
    print(f"Your prompt: {user_prompt}\n")

    # Create prompt for Gemini Code - pass user's prompt directly
    prompt = f"""You are a professional Facebook content creator. Your task is to create a highly engaging, professional, and humanized Facebook post based on the user's request.

**User's Request:**
{user_prompt}

**Requirements:**
1. Write a compelling hook (first 2-3 lines) to grab attention
2. Keep the tone professional yet conversational and friendly
3. Use short paragraphs for readability
4. Include relevant emojis (Facebook allows more emojis than LinkedIn - use 5-10)
5. Add a clear call-to-action at the end (e.g., "Comment below", "Share your thoughts", "Click the link")
6. Include 3-5 relevant hashtags at the end (Facebook uses fewer hashtags than LinkedIn)
7. Keep it between 100-400 words (Facebook allows longer posts)
8. Make it sound human, not AI-generated
9. Avoid corporate jargon
10. Focus on value and engagement for the reader
11. Follow any specific instructions from the user's prompt
12. Include questions to encourage comments and engagement

**Generate ONLY the post content (no explanations, no meta-text):**"""

    # Run Gemini
    qwen_cmd = r'C:\Users\System Angel\AppData\Roaming\npm\gemini.cmd'

    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

    try:
        result = subprocess.run(
            [qwen_cmd],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(VAULT_PATH),
            shell=True,
            startupinfo=startupinfo,
            encoding='utf-8',
            errors='replace'
        )

        if result.stdout:
            # Extract the post (remove any meta-commentary)
            post = result.stdout.strip()

            # Remove common Gemini prefixes
            for prefix in ["Here's a post:", "Here's the post:", "Facebook post:", "Post:"]:
                if post.startswith(prefix):
                    post = post[len(prefix):].strip()

            # Remove markdown code blocks if present
            if post.startswith('```'):
                lines = post.split('\n')
                post = '\n'.join(lines[1:-1]).strip()

            return post
        else:
            print("⚠️ Gemini returned empty response")
            return None

    except subprocess.TimeoutExpired:
        print("❌ Gemini timeout")
        return None
    except Exception as e:
        print(f"❌ Error calling Gemini: {e}")
        return None


def extract_hashtags(post: str) -> list:
    """Extract hashtags from the post."""
    import re
    hashtags = re.findall(r'#\w+', post)
    return hashtags


def save_scheduled_post(post_content: str, topic: str, user_prompt: str = ""):
    """Save the generated post to /Scheduled/ folder."""
    # Generate filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_topic = "".join(c if c.isalnum() or c in ' -_' else '_' for c in topic[:30])
    filename = f"FACEBOOK_SCHEDULED_{safe_topic}_{timestamp}.md"
    filepath = SCHEDULED_PATH / filename

    # Parse scheduled time from user prompt if specified
    scheduled_time = datetime.now() + timedelta(hours=1)  # Default: 1 hour from now

    # Try to extract scheduled time from user prompt
    if user_prompt:
        import re
        # Look for patterns like "5:15 AM", "17:15", "5:15 PM", "9/3/2026 5:15 AM"
        time_patterns = [
            r'(\d{1,2}):(\d{2})\s*(AM|PM)?',
            r'(\d{1,2})/(\d{1,2})/(\d{4})\s+(\d{1,2}):(\d{2})\s*(AM|PM)?'
        ]

        for pattern in time_patterns:
            match = re.search(pattern, user_prompt, re.IGNORECASE)
            if match:
                # Found time in prompt - use it
                groups = match.groups()
                if len(groups) >= 3 and groups[2]:  # Has AM/PM
                    hour = int(groups[0])
                    minute = int(groups[1])
                    ampm = groups[2].upper() if groups[2] else None
                    if ampm == 'PM' and hour != 12:
                        hour += 12
                    elif ampm == 'AM' and hour == 12:
                        hour = 0
                    scheduled_time = scheduled_time.replace(hour=hour, minute=minute, second=0, microsecond=0)
                break

    # Use local time format (no Z suffix)
    scheduled_time_str = scheduled_time.strftime('%Y-%m-%dT%H:%M:%S')

    # Extract hashtags
    hashtags = extract_hashtags(post_content)

    # Create the scheduled post file
    file_content = f"""---
type: scheduled_facebook_post
status: scheduled
scheduled_time: {scheduled_time_str}
created: {datetime.now().isoformat()}
hashtags: {', '.join(hashtags)}
topic: {topic}
---

# Scheduled Facebook Post

## Scheduled For
{scheduled_time.strftime('%B %d, %Y at %I:%M %p')}

## Topic
{topic}

## Post Content

{post_content}

---
*Generated by AI Employee using Gemini*
*This post will be published automatically at the scheduled time*
"""

    # Write file
    filepath.write_text(file_content, encoding='utf-8')

    return filepath, scheduled_time_str, hashtags


def main():
    """Main function."""
    if len(sys.argv) < 2:
        print("Usage: python generate_facebook_post.py \"<your full prompt>\"")
        print("\nExamples:")
        print('  python generate_facebook_post.py "Write a post about our new AI automation service. Schedule for 9/3/2026 5:15 AM"')
        print('  python generate_facebook_post.py "Create a post about business productivity tips. Make it engaging. Schedule for tomorrow 10 AM"')
        sys.exit(1)

    # Get full prompt from command line
    user_prompt = ' '.join(sys.argv[1:])

    print("="*60)
    print("Facebook Post Generator")
    print("="*60)
    print(f"\nYour Prompt: {user_prompt}\n")

    # Generate post with Qwen
    post_content = generate_post_with_qwen(user_prompt)

    if not post_content:
        print("\nFailed to generate post. Please try again.")
        sys.exit(1)

    print("\nPost generated successfully!\n")
    print("-"*60)
    # Encode emojis for Windows console
    try:
        print(post_content.encode('utf-8', errors='replace').decode('utf-8', errors='replace'))
    except:
        print(post_content.encode('ascii', errors='replace').decode('ascii', errors='replace'))
    print("-"*60)

    # Save to Scheduled folder
    filepath, scheduled_time, hashtags = save_scheduled_post(post_content, user_prompt[:50], user_prompt)

    print(f"\nPost saved to Scheduled folder!")
    print(f"File: {filepath.name}")
    print(f"Scheduled for: {scheduled_time}")
    print(f"Hashtags: {', '.join(hashtags)}")
    print(f"\nFacebook Watcher will detect this post at the scheduled time")
    print(f"and move it to /Needs_Action/ for processing.")
    print(f"\nNext Steps:")
    print(f"   1. Orchestrator will detect the post")
    print(f"   2. Gemini will review and create approval request")
    print(f"   3. You approve by moving to /Approved/")
    print(f"   4. Post will be published to Facebook via Graph API")
    print("="*60)


if __name__ == '__main__':
    main()

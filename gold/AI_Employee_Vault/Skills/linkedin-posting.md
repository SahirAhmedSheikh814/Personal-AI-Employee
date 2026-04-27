---
name: linkedin-posting
version: 1.0.0
description: Manage LinkedIn posts and social media presence
author: AI Employee
tier: Silver
---

# LinkedIn Posting Skill

This skill enables the AI Employee to manage LinkedIn posts and social media presence using the LinkedIn MCP server.

## Capabilities

- **Create Posts**: Draft LinkedIn posts for approval
- **Schedule Posts**: Schedule posts for future publishing
- **Publish Posts**: Publish approved posts automatically
- **Track Engagement**: Log published posts for analytics
- **Content Planning**: Plan content calendar

## Usage

### Create a LinkedIn Post

```markdown
To create a LinkedIn post:

1. Determine the post content based on:
   - Business updates
   - Industry insights
   - Project completions
   - Thought leadership

2. Follow LinkedIn best practices:
   - Keep content under 3000 characters
   - Include 3-5 relevant hashtags
   - Add call-to-action if appropriate
   - Maintain professional tone

3. Create post draft in /Scheduled/ or /Pending_Approval/
4. Wait for approval before publishing
```

### Post Content Guidelines

#### Good Post Structure
```markdown
1. Hook (first 2-3 lines to grab attention)
2. Main content (value/insight)
3. Call-to-action (optional)
4. Relevant hashtags (3-5)
```

#### Example Post
```markdown
🚀 Exciting News!

We just completed a major milestone for our client's AI integration project. 
The results speak for themselves:
- 40% reduction in manual processing time
- 99% accuracy in data handling
- 24/7 automated operations

Proud of what the team has accomplished!

#AI #Automation #BusinessGrowth #Technology
```

### Schedule a Post

```markdown
To schedule a post:

1. Create post content
2. Determine optimal posting time:
   - Tuesday-Thursday: 9-11 AM (highest engagement)
   - Avoid weekends for business content
   - Consider timezone of target audience

3. Create scheduled post file in /Scheduled/
4. LinkedIn Watcher will publish automatically
```

## MCP Server Integration

### LinkedIn MCP Tools

| Tool | Purpose | HITL Required |
|------|---------|---------------|
| `create_post` | Create post draft | Yes (always) |
| `publish_post` | Publish to LinkedIn | Yes (approval) |
| `schedule_post` | Schedule for later | Yes (approval) |
| `get_profile_stats` | Get analytics | No |
| `login` | First-time login | Human only |

### Example MCP Call

```javascript
// Create post draft
await linkedin_mcp.create_post({
  content: 'Exciting business update...',
  hashtags: ['AI', 'Automation', 'Growth'],
  visibility: 'public'
});

// Schedule post
await linkedin_mcp.schedule_post({
  content: 'Monday motivation...',
  scheduled_time: '2026-03-10T09:00:00Z',
  hashtags: ['MondayMotivation', 'Business']
});
```

## Content Calendar

### Weekly Posting Schedule

| Day | Time | Content Type |
|-----|------|--------------|
| Monday | 9:00 AM | Motivation/Goals |
| Tuesday | 10:00 AM | Industry Insight |
| Wednesday | 11:00 AM | Client Success |
| Thursday | 9:00 AM | Thought Leadership |
| Friday | 3:00 PM | Week Wrap-up |

### Content Categories

1. **Business Updates** (40%)
   - Project completions
   - Milestones achieved
   - Team growth

2. **Industry Insights** (30%)
   - Trends analysis
   - Tips and tricks
   - Best practices

3. **Thought Leadership** (20%)
   - Opinions on industry news
   - Future predictions
   - Lessons learned

4. **Personal/Team** (10%)
   - Behind the scenes
   - Team achievements
   - Company culture

## Approval Workflow

### Draft Creation
```markdown
1. Create post content
2. Review against Company Handbook
3. Create file in /Pending_Approval/ or /Scheduled/
4. Include hashtags and timing
```

### Approval Request Format
```markdown
---
type: approval_request
action: linkedin_post
content_length: 450
hashtags: AI, Automation
scheduled_time: 2026-03-10T09:00:00Z
created: 2026-03-05T10:00:00Z
status: pending
---

# LinkedIn Post Approval

## Content
{post_content}

## To Approve
Move this file to /Approved/ to publish.

## To Reject
Move this file to /Rejected/ to discard.
```

## Posting Best Practices

### Do's ✅
- Keep posts professional yet conversational
- Use emojis sparingly (1-3 per post)
- Include relevant hashtags
- Engage with comments (within 24 hours)
- Post consistently (3-5 times per week)
- Share valuable insights

### Don't's ❌
- Don't post controversial opinions
- Don't share confidential information
- Don't over-promote (follow 80/20 rule)
- Don't use too many hashtags (max 5)
- Don't post without approval
- Don't engage in arguments

## Analytics Tracking

### Metrics to Track

| Metric | Target | Frequency |
|--------|--------|-----------|
| Posts per week | 3-5 | Weekly |
| Average engagement | 50+ | Per post |
| Profile views | 100+/week | Weekly |
| Connection growth | 20+/week | Weekly |

### Logging Published Posts

```markdown
Each published post should be logged in /Social/:

---
type: linkedin_post
published: 2026-03-05T09:00:00Z
content_hash: abc123
hashtags: AI, Automation
---

# Published LinkedIn Post

## Content
{full_content}

## Performance (to be updated)
- Impressions: _
- Likes: _
- Comments: _
- Shares: _
```

## Error Handling

### Common Issues

| Issue | Resolution |
|-------|------------|
| Not logged in | Human must login via browser |
| Post failed | Check content length, retry |
| Rate limited | Wait 24 hours, reduce frequency |
| Session expired | Re-login required |

## Security & Privacy

### Never Post Without Approval:
- Financial results
- Client information (without permission)
- Internal company matters
- Controversial topics
- Political or religious content

### Content Review Checklist:
- [ ] No confidential information
- [ ] Professional tone maintained
- [ ] Facts verified
- [ ] Hashtags relevant
- [ ] No typos or errors
- [ ] Approved by human

## Success Criteria

- ✅ 3-5 posts published per week
- ✅ All posts approved before publishing
- ✅ Professional brand voice maintained
- ✅ Posts logged in /Social/ folder
- ✅ No unauthorized posts published
- ✅ Engagement tracked and reported

---

*LinkedIn Posting Skill v1.0.0 - Silver Tier*

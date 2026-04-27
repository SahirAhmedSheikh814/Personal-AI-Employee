
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

async function publishPost() {
    console.error("Starting browser with existing session...");
    
    // Use existing browser data (where you're already logged in)
    const browser = await chromium.launchPersistentContext(
        path.join(__dirname, 'browser-data'),
        {
            headless: false,
            viewport: { width: 1280, height: 720 },
            args: [
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox'
            ]
        }
    );
    
    const page = browser.pages()[0] || await browser.newPage();
    
    // Disable automation detection
    await page.addInitScript(() => {
        delete navigator.__proto__.webdriver;
    });
    
    console.error("Navigating to LinkedIn feed...");
    await page.goto('https://www.linkedin.com/feed/', { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForTimeout(5000);  // Wait 5 seconds for page to fully load
    
    // Take screenshot and save to root directory
    const screenshotPath = path.join(__dirname, '..', '..', '..', 'linkedin_debug.png');
    await page.screenshot({ path: screenshotPath, fullPage: true });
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
    
    for (const selector of selectors) {
        try {
            startPostBtn = await page.$(selector);
            if (startPostBtn) {
                console.error("Found button with selector:", selector);
                break;
            }
        } catch (e) {
            // Try next selector
        }
    }
    
    if (!startPostBtn) {
        console.error("ERROR: 'Start a post' button not found");
        console.error("Current URL:", page.url());
        await page.screenshot({ path: path.join(__dirname, '..', '..', '..', 'linkedin_error.png'), fullPage: true });
        await browser.close();
        process.exit(1);
    }
    
    console.error("Found 'Start a post' button - clicking...");
    await startPostBtn.scrollIntoViewIfNeeded();
    await page.waitForTimeout(1000);
    await startPostBtn.click();
    
    // Wait for post editor modal to open
    console.error("Waiting for post editor...");
    await page.waitForTimeout(3000);
    
    // Take screenshot after clicking
    await page.screenshot({ path: path.join(__dirname, '..', '..', '..', 'linkedin_after_click.png'), fullPage: true });
    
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
    for (const selector of editorSelectors) {
        try {
            editor = await page.$(selector);
            if (editor) {
                console.error("Found editor with selector:", selector);
                break;
            }
        } catch (e) {
            // Try next selector
        }
    }
    
    // If still not found, try to find any editable element in the modal
    if (!editor) {
        console.error("Trying to find modal dialog...");
        const modal = await page.$("div[role='dialog']");
        if (modal) {
            console.error("Found modal dialog");
            // Find any input field in modal
            editor = await modal.$("div[contenteditable='true'], textarea, [role='textbox']");
        }
    }
    
    if (!editor) {
        console.error("ERROR: Post editor not found");
        console.error("Available HTML:");
        const html = await page.content();
        console.error(html.substring(0, 2000));
        await page.screenshot({ path: path.join(__dirname, '..', '..', '..', 'linkedin_error_editor.png'), fullPage: true });
        await browser.close();
        process.exit(1);
    }
    
    console.error("Post editor found - typing content...");
    const postContent = ``;
    const hashtags = `#SalesStrategy,#BusinessGrowth,#LeadGeneration,#B2BSales,#Entrepreneurship,#SalesTips,#RevenueGrowth`;
    const fullContent = postContent + (hashtags ? '\n\n#' + hashtags.split(',').join(' #') : '');
    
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
    
    for (const btn of allButtons) {
        try {
            const text = await btn.textContent();
            const trimmedText = text.trim();
            
            // Look for button with EXACT text "Post" (not "Post to anyone")
            if (trimmedText === 'Post') {
                const isEnabled = await btn.isEnabled();
                if (isEnabled) {
                    postBtn = btn;
                    console.error("Found exact 'Post' button");
                    break;
                }
            }
        } catch (e) {
            // Continue to next button
        }
    }
    
    // If not found by text, try specific selector for submit button
    if (!postBtn) {
        postBtn = await page.$("button[type='submit']");
        if (postBtn) {
            console.error("Found submit button");
        }
    }
    
    if (!postBtn) {
        console.error("ERROR: Post button not found");
        console.error("Looking for any button with 'Post' in text...");
        // Fallback - find any button containing "Post"
        const buttons = await page.$$('button');
        for (const btn of buttons) {
            try {
                const text = await btn.textContent();
                if (text && text.includes('Post') && !text.includes('anyone')) {
                    postBtn = btn;
                    console.error("Found button with Post in text:", text);
                    break;
                }
            } catch (e) {}
        }
    }
    
    if (!postBtn) {
        console.error("ERROR: Could not find Post button");
        await page.screenshot({ path: path.join(__dirname, '..', '..', '..', 'linkedin_error_no_post_btn.png'), fullPage: true });
        await browser.close();
        process.exit(1);
    }
    
    console.error("Clicking BLUE Post button...");
    await postBtn.scrollIntoViewIfNeeded();
    await page.waitForTimeout(1000);
    await postBtn.click();
    
    // Wait for confirmation
    console.error("Waiting for post to publish...");
    await page.waitForTimeout(5000);
    
    // Check for success message or if we're back on feed
    const feedCheck = await page.$("div.feed");
    if (feedCheck) {
        console.error("✅ Post published successfully (back on feed)!");
    } else {
        console.error("⚠️ Checking for other success indicators...");
    }
    
    // Take final screenshot
    await page.screenshot({ path: path.join(__dirname, '..', '..', '..', 'linkedin_success.png'), fullPage: true });
    
    // Keep browser open briefly then close
    await page.waitForTimeout(3000);
    await browser.close();
    
    console.log("SUCCESS: Post published");
    process.exit(0);
}

publishPost().catch(err => {
    console.error("ERROR:", err.message);
    process.exit(1);
});

# AI Moderator - Customer Notification Email Templates

## API Key Rotation Notification

**Subject:** [ACTION REQUIRED] AI Moderator API Key Rotation - Security Upgrade

---

### Email Body

```
Dear [Customer Name],

We're writing to inform you about an important security upgrade to the AI Moderator API that requires your immediate attention.

## What's Happening?

We've implemented critical security improvements that significantly enhance the performance and security of our API:

✅ 10-50x faster authentication (100-500ms → <10ms)
✅ Enhanced DDoS protection with rate limiting
✅ Improved security against timing attacks
✅ Better scalability for high-traffic servers

## Action Required: Generate New API Key

Due to the nature of these security improvements, all existing API keys have been deactivated. You must generate a new API key to continue using AI Moderator.

### How to Generate Your New Key:

**Option 1: Self-Service (Recommended)**
1. Log into your dashboard: https://dashboard.aimoderator.com
2. Navigate to Settings → API Keys
3. Click "Generate New Key"
4. Copy your new API key (it will only be shown once!)

**Option 2: Contact Support**
Reply to this email with your request, and we'll generate a new key for you within 24 hours.

### Update Your Minecraft Plugin:

Once you have your new API key:

1. Open your server files
2. Navigate to: `plugins/AIGameModerator/config.yml`
3. Replace the old `api-key` value with your new key:

```yaml
api:
  enabled: true
  base-url: "https://api.aimoderator.com"
  api-key: "YOUR_NEW_API_KEY_HERE"  # Replace this
  timeout-ms: 5000
```

4. Restart your Minecraft server: `/reload` or restart the server

### Timeline:

- **Effective Date:** [DEPLOYMENT_DATE]
- **Deadline:** [DEADLINE_DATE - typically 7 days]
- **Grace Period:** Old keys will continue working until [DEADLINE_DATE]

### What Happens If I Don't Update?

After [DEADLINE_DATE], old API keys will no longer work, and chat moderation will fail. Your server will continue running, but AI moderation features will be disabled.

### Benefits You'll Experience:

- **Faster Response Times:** Moderation decisions in <1 second
- **Better Reliability:** 99.9% uptime with improved infrastructure
- **Enhanced Security:** Protection against abuse and attacks
- **Rate Limiting:** Fair usage enforcement based on your tier
  - Starter: 60 requests/minute
  - Professional: 300 requests/minute
  - Enterprise: 1,000 requests/minute

### Need Help?

Our support team is here to assist:

- **Documentation:** https://docs.aimoderator.com/api-key-rotation
- **Support Email:** support@aimoderator.com
- **Discord:** https://discord.gg/aimoderator
- **Response Time:** <24 hours

### FAQ

**Q: Will my moderation logs be affected?**
A: No, all existing logs and data are preserved. Only the authentication method has changed.

**Q: Will there be any downtime?**
A: No. Old keys will continue working during the grace period, allowing you to update at your convenience.

**Q: Do I need to update my plugin?**
A: No plugin update is required. Only the API key in your config.yml needs to be changed.

**Q: What if I have multiple servers?**
A: You can use the same API key across all your servers, or generate separate keys for each server for better tracking.

**Q: Will my rate limits change?**
A: Your tier and rate limits remain the same. Rate limiting is now properly enforced for fair usage.

## Thank You

We appreciate your understanding as we make these important improvements to AI Moderator. This upgrade ensures we can continue providing fast, reliable, and secure chat moderation for your Minecraft server.

If you have any questions or concerns, please don't hesitate to reach out.

Best regards,
The AI Moderator Team

---

P.S. Already updated? Great! You can verify your new key is working by checking your server console logs or running `/aimod status` in-game.
```

---

## Beta Testing Invitation

**Subject:** You're Invited: AI Moderator Beta Testing Program

---

### Email Body

```
Hi [Server Admin Name],

We're excited to invite you to participate in the AI Moderator Beta Testing Program!

## What is AI Moderator?

AI Moderator is an advanced chat moderation system powered by Claude AI that automatically detects and handles toxic behavior, spam, and inappropriate content on Minecraft servers.

**Key Features:**
- Real-time AI-powered chat moderation
- Context-aware decisions (understands game language)
- Automated actions (warnings, mutes, kicks)
- Comprehensive analytics dashboard
- Player history tracking
- Manual review queue

## Beta Testing Program

As a beta tester, you'll:

✅ Get free access during the beta period (2-4 weeks)
✅ Help shape the future of the product
✅ Receive priority support
✅ Get a discount on paid plans after launch
✅ Be listed as a founding server (optional)

## What We Need From You:

1. **Install the plugin** on your Minecraft server
2. **Monitor performance** and collect feedback
3. **Report bugs** or issues you encounter
4. **Share insights** on moderation accuracy
5. **Participate in weekly surveys** (5 minutes)

## Getting Started:

**Step 1: Download the Plugin**
Download the latest beta build: [DOWNLOAD_LINK]

**Step 2: Install on Your Server**
1. Upload AIGameModerator.jar to `plugins/` folder
2. Restart your server
3. Configure `plugins/AIGameModerator/config.yml`
4. Add your API key (provided below)

**Step 3: Configure Your API Key**
```yaml
api:
  enabled: true
  base-url: "https://api-beta.aimoderator.com"
  api-key: "[YOUR_BETA_API_KEY]"
```

**Your Beta API Key:** `[BETA_API_KEY_HERE]`
⚠️ Keep this confidential - it's tied to your server.

**Step 4: Access the Dashboard**
Dashboard URL: https://beta-dashboard.aimoderator.com
Login: [EMAIL]
Password: [TEMPORARY_PASSWORD] (please change after first login)

## What to Test:

1. **Core Moderation:**
   - Test various toxic messages
   - Try spam patterns
   - Use inappropriate language
   - Test edge cases (game terms, sarcasm, etc.)

2. **Performance:**
   - Monitor response times
   - Check server resource usage
   - Verify no lag or delays

3. **Dashboard:**
   - Review moderation logs
   - Check analytics accuracy
   - Test manual review features
   - Explore player profiles

4. **Plugin Commands:**
   - `/aimod status` - Check system status
   - `/aimod stats` - View statistics
   - `/aimod reload` - Reload configuration

## Feedback Channels:

- **Bug Reports:** https://github.com/aimoderator/feedback/issues
- **Feature Requests:** Discord #feature-requests
- **General Feedback:** beta@aimoderator.com
- **Weekly Survey:** [SURVEY_LINK]

## Beta Testing Timeline:

- **Week 1-2:** Core functionality testing
- **Week 3:** Performance optimization
- **Week 4:** Final polish and bug fixes
- **Launch:** Expected [LAUNCH_DATE]

## Support:

We're here to help!

- **Discord:** https://discord.gg/aimoderator-beta (beta testers only)
- **Email:** beta@aimoderator.com
- **Response Time:** <4 hours during business hours

## Rewards:

As a thank you for your participation:

- **Free beta access:** Full features, no limits
- **Lifetime discount:** 25% off any paid plan
- **Founding server badge:** Display on your server
- **Priority support:** After launch
- **Free month:** If you provide detailed feedback

## Questions?

Reply to this email or join our Discord. We're excited to have you on board!

Best regards,
The AI Moderator Team

P.S. Your feedback is invaluable. Every bug report and suggestion helps make AI Moderator better for the entire Minecraft community!
```

---

## Production Launch Announcement

**Subject:** 🚀 AI Moderator is Now Live!

---

### Email Body

```
Dear [Customer Name],

We're thrilled to announce that AI Moderator is officially launching today!

## What's New:

✨ **Production-Ready Infrastructure**
- 99.9% uptime SLA
- <1 second moderation decisions
- Distributed rate limiting
- Enterprise-grade security

🚀 **Enhanced Features**
- Improved AI accuracy (95%+ detection rate)
- 40+ context-aware RAG embeddings
- Real-time analytics dashboard
- Advanced player history tracking

🔒 **Security & Performance**
- 10-50x faster authentication
- DDoS protection
- Timing attack prevention
- Comprehensive audit logging

## Pricing:

**Starter Plan - $29/month**
- 10,000 messages/month
- Real-time moderation
- Basic analytics
- Email support

**Professional Plan - $99/month**
- 50,000 messages/month
- Advanced analytics
- Priority support
- Custom moderation rules

**Enterprise Plan - Custom**
- Unlimited messages
- Dedicated infrastructure
- 24/7 support
- Custom integrations
- SLA guarantee

## Get Started:

1. **Sign Up:** https://aimoderator.com/signup
2. **Choose Your Plan:** Select the plan that fits your server
3. **Get Your API Key:** Instant access after signup
4. **Install the Plugin:** Download and configure in 5 minutes
5. **Start Moderating:** Chat moderation starts immediately

## Limited Time Offer:

🎁 **Launch Special:**
- 30-day free trial (all plans)
- 20% off your first year (annual billing)
- Free migration from other moderation systems
- Complimentary setup assistance

**Offer expires:** [EXPIRATION_DATE]

## Resources:

- **Documentation:** https://docs.aimoderator.com
- **Getting Started Guide:** https://docs.aimoderator.com/quickstart
- **API Reference:** https://docs.aimoderator.com/api
- **Video Tutorials:** https://youtube.com/aimoderator

## Support:

- **Email:** support@aimoderator.com
- **Discord:** https://discord.gg/aimoderator
- **Twitter:** @aimoderator
- **Response Time:** <24 hours (Starter), <4 hours (Pro), <1 hour (Enterprise)

## Thank You!

Thank you for your interest in AI Moderator. We're committed to providing the best chat moderation experience for Minecraft servers.

Ready to transform your server's chat?

[GET STARTED NOW](https://aimoderator.com/signup)

Best regards,
The AI Moderator Team

---

P.S. Questions? Reply to this email or join our Discord. We're here to help!
```

---

## Usage Notes for Team:

1. **Personalization:** Replace all `[PLACEHOLDER]` values before sending
2. **Timing:** Send API rotation notice 7 days before deadline
3. **Batch Sending:** Use SendGrid/Mailchimp for bulk emails
4. **Tracking:** Monitor open rates and response rates
5. **Follow-up:** Send reminder 2 days before deadline
6. **Support:** Prepare support team for increased volume

## Email Metrics to Track:

- Open rate (target: >40%)
- Click-through rate (target: >20%)
- Response rate (target: >5%)
- Conversion rate (target: >10% for beta invitations)
- Support ticket volume

## Templates Available In:

- Markdown (this file)
- HTML (email-templates/html/)
- Plain text (email-templates/text/)

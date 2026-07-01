# Rust Plugin Deployment Guide

This guide covers deploying the Wardian plugin to Rust servers and publishing to uMod.

## Pre-Deployment Checklist

- [ ] Plugin tested on local Rust server
- [ ] API integration verified (200 responses)
- [ ] All moderation actions tested (warn/mute/kick/ban)
- [ ] Admin commands tested
- [ ] Configuration options validated
- [ ] Usage limit handling tested (402 responses)
- [ ] Error handling verified

## Testing on Local Server

### 1. Setup Test Environment

```bash
# Install Rust dedicated server (via SteamCMD)
steamcmd +login anonymous +app_update 258550 validate +quit

# Install Oxide/uMod
# Download from https://umod.org/games/rust
# Extract to rust-server directory
```

### 2. Install Plugin

```bash
# Copy plugin to oxide/plugins
cp Wardian.cs /path/to/rust-server/oxide/plugins/

# Start server
./RustDedicated -batchmode +server.port 28015 +server.level "Procedural Map" +server.seed 12345 +server.worldsize 3000 +server.maxplayers 10 +server.hostname "Wardian Test Server" +server.description "Testing Wardian AI"
```

### 3. Configure Plugin

Edit `oxide/config/Wardian.json`:

```json
{
  "API Key": "wdn_test_key_here",
  "API URL": "https://api.wardian.gg/v1/moderate",
  "Server ID": "rust-test-001",
  "Enable Moderation": true,
  "Log All Messages": true,
  "Auto-Execute Actions": true,
  "Mute Duration (seconds)": 60,
  "Kick Reason": "Kicked by AI Moderator",
  "Ban Reason": "Banned by AI Moderator"
}
```

### 4. Test Cases

**Test 1: Clean Message**
```
Player: "Hello everyone!"
Expected: No action, logged if Log All Messages = true
```

**Test 2: Toxic Message**
```
Player: "you're trash noob kys"
Expected: AI flags → warn/mute/kick/ban action executed
```

**Test 3: Admin Commands**
```
Admin: /wardian status
Expected: Shows current configuration

Admin: /wardian toggle
Expected: Disables/enables moderation
```

**Test 4: Usage Limit (402)**
```
Simulate: Exceed monthly limit
Expected: Console warning, no moderation until reset
```

### 5. Monitor Logs

```bash
# Watch Oxide logs
tail -f oxide/logs/oxide_YYYY-MM-DD.txt

# Look for:
[Wardian] Plugin loaded
[Wardian] API Key configured
[FLAGGED] PlayerName: message | Action: warn | Severity: medium
```

## Publishing to uMod.org

### 1. Create uMod Account

- Go to [umod.org/register](https://umod.org/register)
- Verify email
- Complete profile

### 2. Prepare Plugin Package

```bash
# Create release directory
mkdir -p wardian-rust-release

# Copy files
cp Wardian.cs wardian-rust-release/
cp README.md wardian-rust-release/
cp DEPLOYMENT.md wardian-rust-release/

# Create zip
cd wardian-rust-release
zip -r Wardian-1.0.0.zip *
```

### 3. Submit Plugin

1. Go to [umod.org/plugins/submit](https://umod.org/plugins/submit)
2. Fill out submission form:

```
Title: Wardian AI Moderation
Version: 1.0.0
Game: Rust
Category: Admin
Tags: moderation, ai, chat, admin, anti-toxicity
Description: AI-powered chat moderation for Rust servers. Automatically detects and acts on toxic behavior, spam, harassment, and more.

Upload File: Wardian-1.0.0.zip
```

3. **Plugin Description (Markdown)**:

```markdown
# Wardian AI Moderation

Tired of manually moderating toxic players? Wardian uses advanced AI to automatically detect and handle:

- Toxic behavior and harassment
- Spam and advertising
- Hate speech and slurs
- Griefing threats
- And more...

## Features

- Real-time AI chat analysis
- Automatic moderation actions (warn/mute/kick/ban)
- Admin commands and controls
- Configurable settings
- Dashboard analytics
- Multi-server support

## Quick Start

1. Install plugin via uMod
2. Get free API key at [dashboard.wardian.gg](https://dashboard.wardian.gg)
3. Configure in `oxide/config/Wardian.json`
4. Restart server

## Free Trial

- 5,000 messages/month free
- No credit card required
- Upgrade anytime for more capacity

## Links

- Dashboard: https://dashboard.wardian.gg
- Documentation: https://docs.wardian.gg
- Support: support@wardian.gg
```

4. Submit for review

### 4. uMod Review Process

- **Automated checks**: Code scanned for malware/violations
- **Manual review**: Staff reviews plugin (1-3 days)
- **Approval/Rejection**: Email notification
- **Publication**: Plugin goes live on uMod.org

## Alternative Distribution: GitHub Releases

### 1. Create GitHub Repository

```bash
# Create repo
gh repo create wardian-rust-plugin --public

# Push code
git init
git add .
git commit -m "Initial release v1.0.0"
git branch -M main
git remote add origin https://github.com/wardian/wardian-rust-plugin.git
git push -u origin main
```

### 2. Create Release

```bash
# Tag version
git tag -a v1.0.0 -m "Release v1.0.0 - Initial public release"
git push origin v1.0.0

# Create GitHub release
gh release create v1.0.0 \
  --title "Wardian for Rust v1.0.0" \
  --notes "Initial release of Wardian AI moderation for Rust servers" \
  Wardian.cs
```

### 3. Add Release Assets

Upload to GitHub release:
- `Wardian.cs` (plugin file)
- `README.md` (documentation)
- `LICENSE` (if applicable)

## Marketing and Promotion

### 1. Forum Posts

**Rust Server Owners Forum** ([reddit.com/r/playrustadmin](https://reddit.com/r/playrustadmin))

```markdown
[RELEASE] Wardian - AI-Powered Chat Moderation for Rust

Tired of toxic players ruining your server? I built an AI moderation plugin that automatically detects and handles:

- Toxic chat and harassment
- Spam and advertising
- Hate speech
- Griefing threats

**Features:**
- Real-time AI analysis
- Auto warn/mute/kick/ban
- Admin dashboard with analytics
- Free trial (5k messages/month)

**Download:** https://umod.org/plugins/wardian
**Dashboard:** https://dashboard.wardian.gg

Let me know if you have questions!
```

### 2. Discord Servers

Join and promote in:
- Rust Server Owners Discord
- uMod Official Discord
- Oxide Developers Discord

### 3. YouTube Tutorials

Create setup video:
1. Install Oxide
2. Install Wardian plugin
3. Configure API key
4. Demo moderation in action
5. Show dashboard analytics

## Monitoring Post-Launch

### Track Metrics

- **Downloads**: uMod.org stats
- **Active Servers**: Dashboard shows connected servers
- **API Usage**: Monitor via dashboard
- **Support Requests**: Track common issues

### Gather Feedback

- uMod.org reviews and comments
- Reddit posts and discussions
- Discord messages
- Email support tickets

### Iterate

Based on feedback:
- Fix bugs (hotfix releases)
- Add requested features
- Improve documentation
- Optimize performance

## Version Updates

### Release Process

1. **Make changes** to Wardian.cs
2. **Update version** in [Info] attribute:
   ```csharp
   [Info("Wardian", "Wardian AI", "1.0.1")]
   ```
3. **Test thoroughly** on local server
4. **Update README.md** with changelog
5. **Create git tag**: `git tag v1.0.1`
6. **Upload to uMod** as new version
7. **Announce** on forums/Discord

### Changelog Format

```markdown
## v1.0.1 (2025-01-15)
### Fixed
- Fixed mute duration not respecting config setting
- Improved error handling for network timeouts

### Added
- Support for Team chat moderation
- Better admin notification messages

### Changed
- Reduced API call timeout to 5 seconds
```

## Support Strategy

### Documentation

- **README.md**: Installation and configuration
- **FAQ**: Common issues and solutions
- **API Docs**: Integration guide

### Community Support

- uMod.org comments: Respond within 24 hours
- Discord: Create #wardian-rust channel
- Email: support@wardian.gg

### Premium Support

For Growth/Pro tier customers:
- Priority email support
- Custom configuration assistance
- Server setup help

## Success Metrics (90 Days)

- **Target Downloads**: 500+ on uMod.org
- **Active Servers**: 50+ using Wardian
- **Retention**: 80%+ month-over-month
- **Reviews**: 4.5+ stars average
- **Conversions**: 10% free → paid

## Next Steps After Launch

1. **Monitor** downloads and active servers
2. **Respond** to user feedback quickly
3. **Fix** any critical bugs within 24 hours
4. **Plan** v1.1 features based on requests
5. **Expand** to GMod (next game on roadmap)

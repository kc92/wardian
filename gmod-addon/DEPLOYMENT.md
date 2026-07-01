# GMod Addon Deployment Guide

Guide for deploying Wardian to GMod servers and publishing to Steam Workshop.

## Pre-Deployment Checklist

- [ ] Addon tested on local GMod server
- [ ] API integration verified (200 responses)
- [ ] All moderation actions tested (warn/mute/kick/ban)
- [ ] Admin commands tested
- [ ] ULX integration tested (if applicable)
- [ ] Mute persistence verified
- [ ] Multi-gamemode testing (DarkRP, TTT, Sandbox)
- [ ] Usage limit handling tested (402 responses)

## Testing on Local Server

### 1. Setup Test Environment

```bash
# Install GMod dedicated server (via SteamCMD)
steamcmd +login anonymous +app_update 4020 validate +quit

# Optional: Install DarkRP for roleplay testing
cd garrysmod/addons/
git clone https://github.com/FPtje/DarkRP.git darkrp
```

### 2. Install Addon

```bash
# Create addon directory
mkdir -p garrysmod/addons/wardian/lua/autorun/server

# Copy files
cp -r gmod-addon/* garrysmod/addons/wardian/

# Verify structure
ls garrysmod/addons/wardian/
# Should see: addon.json, lua/
```

### 3. Configure

Start server once to generate config:
```bash
./srcds_run -game garrysmod +map gm_flatgrass +maxplayers 16
```

Stop server, edit `garrysmod/data/wardian_config.txt`:
```json
{
    "api_key": "wdn_test_key_here",
    "server_id": "gmod-test-001",
    "enabled": true,
    "log_all_messages": true
}
```

Restart server.

### 4. Test Cases

**Test 1: Clean Chat**
```
Player: "Welcome to the server!"
Expected: No action, logged if log_all_messages = true
```

**Test 2: Toxic Message**
```
Player: "you're trash noob go die"
Expected: Mute/warn/kick action executed
```

**Test 3: Mute Persistence**
```
1. Mute a player
2. Restart server
3. Check garrysmod/data/wardian_muted.txt
Expected: Mute persists across restarts
```

**Test 4: Admin Commands**
```
Admin (console): wardian_status
Expected: Shows configuration

Admin (chat): !wardian toggle
Expected: Disables/enables moderation
```

**Test 5: ULX Integration** (if ULX installed)
```
Admin: !menu
Admin: Wardian → Status
Expected: Shows status in ULX menu
```

**Test 6: DarkRP Roleplay** (if DarkRP installed)
```
Player: "NLR you can't come back yet"
Expected: AI understands DarkRP context
```

### 5. Monitor Logs

```bash
# Watch server console
tail -f screenlog.0

# Look for:
[Wardian] Addon loaded successfully!
[Wardian] FLAGGED: PlayerName | Message: ... | Action: mute
```

## Publishing to Steam Workshop

### 1. Prepare Workshop Files

```bash
# Create workshop directory
mkdir -p wardian-workshop
cd wardian-workshop

# Copy addon files
cp -r ../gmod-addon/* .

# Create workshop icon (512x512 JPG)
# Use icon.jpg with Wardian logo
```

### 2. Create Workshop Description

File: `workshop_description.txt`

```
[h1]Wardian AI Moderation[/h1]

Tired of toxic players ruining your server? Wardian uses advanced AI to automatically detect and handle toxic behavior, spam, hate speech, and more.

[h2]Features[/h2]
[list]
[*] Real-time AI chat analysis
[*] Automatic moderation (warn/mute/kick/ban)
[*] Works with ALL game modes (DarkRP, TTT, Sandbox, etc.)
[*] ULX integration
[*] Admin dashboard with analytics
[*] Free trial (5,000 messages/month)
[/list]

[h2]Quick Setup[/h2]
[olist]
[*] Subscribe to this addon
[*] Get free API key at [url=https://dashboard.wardian.gg]dashboard.wardian.gg[/url]
[*] In server console: [code]wardian_setkey wdn_your_key_here[/code]
[*] Done! AI is now moderating your chat
[/olist]

[h2]What Gets Detected?[/h2]
[list]
[*] Toxicity and harassment
[*] Hate speech and slurs
[*] Spam and advertising
[*] Sexual content
[*] Threats and doxxing
[*] FailRP and metagaming (DarkRP)
[/list]

[h2]Pricing[/h2]
[list]
[*] [b]Starter:[/b] 5,000 messages/mo - $19/mo
[*] [b]Growth:[/b] 30,000 messages/mo - $99/mo
[*] [b]Pro:[/b] 100,000 messages/mo - $200/mo
[/list]

Free trial available - no credit card required!

[h2]Game Mode Support[/h2]
[list]
[*] DarkRP (roleplay rule enforcement)
[*] TTT (anti-metagaming)
[*] Sandbox (griefing detection)
[*] Murder, Prophunt, and all other modes
[/list]

[h2]Links[/h2]
[list]
[*] [url=https://dashboard.wardian.gg]Dashboard[/url]
[*] [url=https://docs.wardian.gg]Documentation[/url]
[*] [url=https://discord.gg/wardian]Discord Support[/url]
[/list]

[h2]Admin Commands[/h2]
[code]
wardian_status           - Show status
wardian_toggle           - Enable/disable
wardian_unmute <player>  - Unmute player
!wardian                 - Chat command (admin only)
[/code]

[h2]ULX Integration[/h2]
If you have ULX installed:
[code]
ulx wardianstatus
ulx wardiantoggle
[/code]
Or use the ULX menu: Admin → Wardian

[h2]Performance[/h2]
[list]
[*] CPU Impact: <1%
[*] Memory: ~2MB
[*] Network: ~1KB per message
[*] Tested on 100+ player servers
[/list]

[h2]Support[/h2]
Email: support@wardian.gg
Discord: [url=https://discord.gg/wardian]discord.gg/wardian[/url]

Enjoy automated moderation! 🎉
```

### 3. Upload to Workshop

Using GMad and GMPublish tools:

```bash
# Create GMA file
gmad create -folder "." -out "wardian.gma"

# Upload to Workshop (first time)
gmpublish create -addon "wardian.gma" -icon "icon.jpg" -changes "Initial release"

# Update existing Workshop item
gmpublish update -id 3052387463 -addon "wardian.gma" -changes "Bug fixes and improvements"
```

**Or use GUI tool:**
1. Open GMod
2. Main Menu → Addons → Create
3. Title: "Wardian AI Moderation"
4. Description: Paste from workshop_description.txt
5. Icon: Upload icon.jpg
6. Tags: Admin, Fun, Roleplay
7. Upload

### 4. Workshop Item Configuration

**Title**: Wardian AI Moderation

**Tags** (select up to 2):
- Admin
- Fun

**Type**: ServerContent

**Visibility**: Public

**Change Notes** (for updates):
```
v1.0.0 - Initial release
- Real-time AI moderation
- ULX integration
- Persistent mutes
- Admin commands
```

## Marketing and Promotion

### 1. Forum Posts

**Facepunch Forums** ([facepunch.com](https://forum.facepunch.com/gmodaddon/))

```
[RELEASE] Wardian - AI-Powered Chat Moderation for GMod

Tired of toxic players? Wardian uses AI to automatically moderate chat on your GMod server.

Features:
- Real-time toxicity detection
- Auto warn/mute/kick/ban
- Works with DarkRP, TTT, Sandbox, all modes
- ULX integration
- Dashboard analytics
- FREE trial (5k messages/month)

Steam Workshop: https://steamcommunity.com/sharedfiles/filedetails/?id=XXXXXXX
Dashboard: https://dashboard.wardian.gg

Perfect for DarkRP servers that need strict RP enforcement!
```

### 2. Reddit Posts

**r/gmod** - After gaining some traction
**r/playrustadmin** - Cross-promotion with Rust plugin

```markdown
[Tool] Wardian - AI Moderation for GMod Servers

I built an AI moderation addon for GMod that handles toxic players automatically.

**What it does:**
- Detects toxicity, spam, hate speech in real-time
- Auto mutes/kicks/bans based on severity
- Understands DarkRP context (FailRP, metagaming, etc.)
- Free trial: 5,000 messages/month

**Setup:**
1. Subscribe on Workshop
2. Get API key (free): dashboard.wardian.gg
3. Run: `wardian_setkey wdn_your_key`
4. Done!

Workshop: [link]
Feedback welcome!
```

### 3. Discord Servers

Join and promote in:
- GMod Server Owners Discord
- DarkRP Community Discord
- ULX Support Discord
- Garry's Mod Official Discord

### 4. YouTube Tutorial

Create 5-minute setup video:
1. Subscribe to Workshop addon
2. Get API key from dashboard
3. Configure with wardian_setkey
4. Demo toxic message getting caught
5. Show dashboard analytics

## Monitoring Post-Launch

### Metrics to Track

- **Workshop Subscribers**: Target 1,000 in Month 1
- **Active Servers**: Dashboard shows connected servers
- **API Usage**: Monitor via dashboard
- **Workshop Ratings**: Maintain 4.5+ stars
- **Comments**: Respond within 24 hours

### Gather Feedback

- Workshop comments and discussions
- Forum threads
- Discord messages
- Email support tickets

### Common Feedback Items

Based on similar addons:
- "Can it detect <specific thing>?" → Yes, AI adapts
- "Does it work with <gamemode>?" → Yes, all modes
- "Is it compatible with <addon>?" → Usually yes

## Version Updates

### Release Process

1. **Make changes** to lua/autorun/server/wardian.lua
2. **Update version** in print statement:
   ```lua
   print("Wardian AI Moderation v1.0.1")
   ```
3. **Test thoroughly** on local server
4. **Update README.md** and CHANGELOG.md
5. **Create new GMA** file
6. **Update Workshop** item
7. **Post changelog** in Workshop discussions

### Changelog Format

```markdown
## v1.0.1 (2025-01-15)
### Fixed
- Fixed mute persistence across server restarts
- Improved ULX menu integration

### Added
- Support for team chat moderation
- Better admin notification messages

### Changed
- Reduced API timeout to 5 seconds for faster responses
```

## Steam Workshop Best Practices

### Icon Design
- 512x512 JPG or PNG
- Wardian logo on clean background
- High contrast for visibility
- Professional appearance

### Tags
- Choose relevant tags (max 2)
- "Admin" + "Fun" recommended
- Tags affect discoverability

### Description Formatting
- Use BBCode for formatting
- Include screenshots/GIFs
- Link to dashboard and docs
- List commands clearly
- Show pricing transparency

### Screenshots
1. Dashboard analytics view
2. In-game moderation in action
3. ULX menu integration
4. Configuration example

### Update Frequency
- Push updates for bug fixes ASAP
- Feature updates every 2-4 weeks
- Keep changelog updated
- Respond to comments weekly

## Support Strategy

### Workshop Comments
- Respond within 24 hours
- Be helpful and professional
- Create FAQ in discussions

### Discord
- Create #wardian-gmod channel
- Provide community support
- Gather feature requests

### Email Support
- support@wardian.gg
- Response time: <24 hours for free tier, <4 hours for paid

### Premium Support
For Growth/Pro tier customers:
- Priority email support
- Custom configuration help
- Direct Discord support

## Success Metrics (90 Days)

- **Workshop Subscribers**: 1,000+
- **Active Servers**: 30+ using Wardian
- **Retention**: 80%+ month-over-month
- **Workshop Rating**: 4.5+ stars
- **Conversions**: 10% free → paid

## Next Steps After Launch

1. **Monitor** Workshop stats daily
2. **Respond** to comments within 24h
3. **Fix** critical bugs within 24h
4. **Plan** v1.1 features based on feedback
5. **Expand** to FiveM (next on roadmap)

## Revenue Projections

**Year 1 Target**:
- 300 servers @ $39/month average
- Annual Revenue: $140,400
- Development Cost: $15,000 (3 weeks)
- ROI: 836%

**Month 1**: 30 servers (10% conversion from 300 workshop subs)
**Month 3**: 100 servers
**Month 6**: 200 servers
**Month 12**: 300+ servers

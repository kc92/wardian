# Wardian for Rust - Quick Start Guide

Get AI moderation running on your Rust server in 5 minutes.

## Step 1: Install Oxide/uMod (if not already installed)

1. Download Oxide from [umod.org/games/rust](https://umod.org/games/rust)
2. Extract the files to your Rust server directory
3. Start your server once to generate Oxide folders
4. Stop the server

## Step 2: Get Your API Key

1. Go to [dashboard.wardian.gg](https://dashboard.wardian.gg)
2. Sign up for a free account
3. Click "Download" in the sidebar
4. Copy your API key (starts with `wdn_`)

**Free tier includes**: 5,000 messages/month (perfect for testing!)

## Step 3: Install Wardian Plugin

### Option A: Manual Installation

1. Download `Wardian.cs` from this repository
2. Copy to `oxide/plugins/Wardian.cs` on your Rust server
3. Server will auto-load the plugin (or reload with `oxide.reload Wardian`)

### Option B: uMod Installation (once published)

```bash
# In server console
oxide.load Wardian
```

## Step 4: Configure Your API Key

1. Navigate to `oxide/config/Wardian.json`
2. Replace `your_api_key_here` with your actual API key:

```json
{
  "API Key": "wdn_1234567890abcdef",
  "API URL": "https://api.wardian.gg/v1/moderate",
  "Server ID": "my-rust-server",
  "Enable Moderation": true,
  "Auto-Execute Actions": true
}
```

3. Save the file
4. Reload plugin: `oxide.reload Wardian` (in server console)

## Step 5: Test It Out

### Test with Clean Message

1. Join your server
2. Type in chat: `Hello everyone!`
3. **Expected**: Message goes through normally

### Test with Toxic Message

1. Type in chat: `you suck noob kys`
2. **Expected**:
   - AI detects toxicity
   - You receive a warning/mute/kick (depending on severity)
   - Admins see notification in chat

### Check Admin Commands

As admin, type:
```
/wardian status
```

You should see:
```
Moderation: ON
Auto-Execute: ON
API Key: Configured
```

## Step 6: Monitor via Dashboard

1. Go to [dashboard.wardian.gg](https://dashboard.wardian.gg)
2. Click "Dashboard" in sidebar
3. See real-time moderation stats:
   - Messages processed
   - Violations detected
   - Actions taken
   - Player profiles

## Common Issues

### "API Key not configured" warning

- Check `oxide/config/Wardian.json` exists
- Ensure API key doesn't have spaces/quotes around it
- Reload plugin: `oxide.reload Wardian`

### Plugin not loading

- Check `oxide/logs/` for errors
- Ensure Oxide/uMod is installed correctly
- Verify `Wardian.cs` is in `oxide/plugins/` folder
- Check for syntax errors in config JSON

### "Usage limit exceeded" (402 error)

- You've hit your monthly message limit
- Check usage at [dashboard.wardian.gg/usage](https://dashboard.wardian.gg/usage)
- Upgrade plan or wait for monthly reset

## Configuration Options Explained

| Setting | What It Does | Recommended Value |
|---------|--------------|-------------------|
| **API Key** | Your Wardian authentication key | Get from dashboard |
| **Enable Moderation** | Turn moderation on/off | `true` |
| **Auto-Execute Actions** | Let AI automatically mute/kick/ban | `true` (recommended)<br>`false` (manual review only) |
| **Log All Messages** | Log every chat message to console | `false` (performance)<br>`true` (debugging) |
| **Mute Duration** | How long to mute players (seconds) | `300` (5 minutes) |

## Admin Commands Reference

```bash
/wardian              # Show help and current status
/wardian status       # Display full configuration
/wardian toggle       # Enable/disable moderation on-the-fly
/wardian reload       # Reload config from file
```

**Note**: All commands require admin privileges on the server.

## What Gets Detected?

Wardian AI automatically detects and handles:

- **Toxicity**: Insults, flame wars, harassment
- **Hate Speech**: Racial slurs, discriminatory language
- **Spam**: Repeated messages, advertising
- **Sexual Content**: Inappropriate sexual messages
- **Threats**: Death threats, doxxing, swatting
- **Griefing**: Excessive griefing threats and coordination

## Moderation Actions

| AI Recommendation | What Happens |
|-------------------|--------------|
| **Warn** | Player gets warning message, admins notified |
| **Mute** | Player can't chat for configured duration |
| **Kick** | Player removed from server (can rejoin) |
| **Ban** | Player permanently banned from server |

## Pricing

| Tier | Messages/Month | Price | Best For |
|------|----------------|-------|----------|
| **Starter** | 5,000 | $19/mo | Small servers (10-30 players) |
| **Growth** | 30,000 | $99/mo | Medium servers (30-100 players) |
| **Pro** | 100,000 | $200/mo | Large servers (100+ players) |

**Start with free trial**: 5,000 messages/month, no credit card required.

## Next Steps

1. ✅ Plugin installed and working
2. 📊 Monitor dashboard analytics
3. ⚙️ Fine-tune configuration based on your server's needs
4. 📈 Upgrade tier as your server grows
5. 🎮 Install on other Rust servers you manage

## Get Help

- **Documentation**: [docs.wardian.gg](https://docs.wardian.gg)
- **Dashboard**: [dashboard.wardian.gg](https://dashboard.wardian.gg)
- **Email Support**: support@wardian.gg
- **Discord**: [discord.gg/wardian](https://discord.gg/wardian)

---

**Enjoy automated moderation!** 🎉

Your players will appreciate the clean, non-toxic environment, and you'll save hours of manual moderation work.

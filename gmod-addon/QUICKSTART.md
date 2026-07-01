# Wardian for GMod - Quick Start Guide

Get AI moderation running on your GMod server in 5 minutes.

## Step 1: Install the Addon

### Option A: Steam Workshop (Easiest)

1. Subscribe to Wardian: [Steam Workshop Link](https://steamcommunity.com/sharedfiles/filedetails/?id=XXXXXXX)
2. Restart your GMod server
3. Done! The addon auto-loads

### Option B: Manual Install

1. Download the `wardian` folder
2. Place in `garrysmod/addons/wardian/`
3. Restart server

## Step 2: Get Your API Key

1. Go to [dashboard.wardian.gg](https://dashboard.wardian.gg)
2. Sign up (free - no credit card needed)
3. Click "Download" in sidebar
4. Copy your API key (starts with `wdn_`)

**Free tier**: 5,000 messages/month (perfect for testing!)

## Step 3: Configure

Join your server as **superadmin**, open console (`~`), and type:

```
wardian_setkey wdn_your_api_key_here
```

Press Enter. You should see:
```
[Wardian] API key updated successfully!
```

## Step 4: Verify It's Working

Type in console:
```
wardian_status
```

You should see:
```
=== Wardian AI Moderation Status ===
Enabled: true
Auto-Execute: true
API Key: Configured
Server ID: gmod-server-1
====================================
```

## Step 5: Test It Out

### Test 1: Clean Message
Type in chat:
```
Hello everyone!
```
**Expected**: Message goes through normally ✅

### Test 2: Toxic Message
Type in chat:
```
you suck noob kys
```
**Expected**:
- AI detects toxicity
- You get muted/warned/kicked (depending on severity)
- Admins see notification:
  ```
  [Wardian] Muted YourName for 300s: Toxic behavior detected
  ```

## Dashboard Monitoring

1. Go to [dashboard.wardian.gg](https://dashboard.wardian.gg)
2. Click "Dashboard"
3. See real-time stats:
   - Messages processed today
   - Violations detected
   - Actions taken (warn/mute/kick/ban)
   - Player profiles with violation history

## Admin Commands Cheat Sheet

**Console:**
```
wardian_status                 # Show current status
wardian_toggle                 # Turn moderation on/off
wardian_setkey <key>           # Set API key
wardian_unmute <playername>    # Unmute a player
```

**Chat (admins only):**
```
!wardian                       # Show status
!wardian toggle                # Toggle moderation
```

**ULX Menu (if ULX installed):**
- Admin → Wardian → Status
- Admin → Wardian → Toggle

## Configuration Options

Edit `garrysmod/data/wardian_config.txt`:

```json
{
    "enabled": true,              // Turn moderation on/off
    "auto_execute": true,         // Auto mute/kick/ban (vs manual review)
    "log_all_messages": false,    // Log every chat message (debugging)
    "mute_duration": 300,         // Mute for 5 minutes
    "notify_admins": true         // Alert admins of actions
}
```

**When to disable auto_execute:**
- If you want to manually review AI recommendations
- For testing/tuning before going live
- If you prefer warnings-only approach

## Game Mode Tips

### DarkRP Servers
- AI understands roleplay context
- Detects FailRP, metagaming, NLR breaks
- Stricter chat enforcement for immersion

### TTT Servers
- Prevents metagaming and ghosting
- Detects RDM threats
- Less strict during pre-round banter

### Sandbox/Build Servers
- Focuses on griefing threats
- Prop spam coordination detection
- General toxicity handling

## Common Issues

### "API Key not configured" warning

**Fix:**
```
wardian_setkey wdn_your_key_here
```

### "Usage limit exceeded"

**What it means**: You've used all 5,000 free messages this month

**Fix:**
- Check usage at [dashboard.wardian.gg/usage](https://dashboard.wardian.gg/usage)
- Upgrade plan at [dashboard.wardian.gg/subscription](https://dashboard.wardian.gg/subscription)

**Pricing:**
- Starter (5k): $19/mo
- Growth (30k): $99/mo
- Pro (100k): $200/mo

### Addon not loading

**Check it's installed:**
```
lua_run PrintTable(file.Find("addons/*", "GAME"))
```
Look for `wardian` in the list.

**Check for errors:**
```
lua_openscript_cl lua/autorun/server/wardian.lua
```

### Mutes not working

- Check `garrysmod/data/wardian_muted.txt` exists
- Ensure server has write permissions to `data/` folder
- Restart server if mutes aren't persisting

## Next Steps

1. ✅ Addon installed and working
2. 📊 Monitor dashboard analytics
3. ⚙️ Tune configuration based on your community
4. 📈 Upgrade tier as server grows
5. 🎮 Install on other GMod servers

## Get Help

- **Docs**: [docs.wardian.gg](https://docs.wardian.gg)
- **Dashboard**: [dashboard.wardian.gg](https://dashboard.wardian.gg)
- **Discord**: [discord.gg/wardian](https://discord.gg/wardian)
- **Email**: support@wardian.gg
- **Workshop**: Leave a comment

---

**Enjoy cleaner chat!** 🎉

Your community will appreciate the non-toxic environment, and you'll save hours of manual moderation work.

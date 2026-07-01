# Wardian for Project Zomboid - Quick Start

Get AI moderation running on your Project Zomboid server in 5 minutes.

## Step 1: Get Your API Key

1. Go to [dashboard.wardian.gg](https://dashboard.wardian.gg)
2. Sign up for free (no credit card needed)
3. Click "Download" in sidebar
4. Copy your API key (starts with `wdn_`)

**Free tier**: 5,000 messages/month (perfect for small servers!)

## Step 2: Install the Mod

### Manual Installation

1. Download the Wardian mod folder
2. Copy to your server's mods directory:
   ```
   ProjectZomboid/mods/WardianMod/
   ```

3. Edit `ServerOptions.ini` (in `ProjectZomboid/Server/` folder):
   ```ini
   Mods=WardianMod
   ```

### Workshop Installation (When Available)

1. Subscribe on Steam Workshop
2. Add to `ServerOptions.ini`:
   ```ini
   WorkshopItems=XXXXXXXXX
   ```

## Step 3: Configure API Key

1. Open `mods/WardianMod/media/lua/server/Wardian.lua`

2. Find the config section (around line 15):
   ```lua
   Wardian = {
       config = {
           apiKey = "your_api_key_here",  # ← Change this!
           serverId = "zomboid-server-1",  # ← And this!
   ```

3. Replace with your actual API key:
   ```lua
   apiKey = "wdn_1234567890abcdef",
   serverId = "my-awesome-server",
   ```

4. Save the file

## Step 4: Restart Server

```bash
# Linux/Mac
./start-server.sh

# Windows
start-server.bat
```

## Step 5: Verify It's Working

Check server console for:
```
[Wardian] ===========================================
[Wardian] Wardian AI Moderation v1.0.0
[Wardian] ===========================================
[Wardian] API Key configured ✓
[Wardian] Moderation: ENABLED
[Wardian] Auto-Execute: ENABLED
[Wardian] ===========================================
```

✅ You're all set!

## Step 6: Test It Out

### Test 1: Clean Message
Join server and type in chat:
```
Hello survivors!
```
**Expected**: Message goes through normally

### Test 2: Toxic Message
Type in chat:
```
you suck noob kys
```
**Expected**:
- AI detects toxicity
- You get muted/warned/kicked
- Admins see notification

### Test 3: Admin Commands
As admin, type:
```
/wardian status
```

You should see:
```
=== Wardian AI Moderation ===
Status: ENABLED
Auto-Execute: ENABLED
API Key: Configured
==============================
```

## Admin Commands Reference

```
/wardian status                 # Show current status
/wardian toggle                 # Turn moderation on/off
/wardian unmute <username>      # Unmute a player manually
```

**Note**: Only server admins can use these commands.

## Configuration Options

Edit in `Wardian.lua`:

```lua
enabled = true,              -- Turn moderation on/off
autoExecute = true,          -- Auto mute/kick/ban (vs manual review)
logAllMessages = false,      -- Log every message (debugging)
notifyAdmins = true,         -- Alert admins of actions
muteDuration = 300,          -- Mute for 5 minutes (300 seconds)
```

**When to disable autoExecute:**
- Testing before going live
- Want to manually review AI decisions
- Prefer warnings-only approach

## Dashboard Monitoring

1. Go to [dashboard.wardian.gg](https://dashboard.wardian.gg)
2. Click "Dashboard"
3. See real-time stats:
   - Messages processed
   - Violations detected
   - Actions taken
   - Player profiles

## Common Issues

### "API Key not configured" warning

**Fix:**
1. Edit `mods/WardianMod/media/lua/server/Wardian.lua`
2. Replace `your_api_key_here` with real key
3. Restart server

### Mod not loading

**Check ServerOptions.ini:**
```ini
Mods=WardianMod
```

**Check mod folder structure:**
```
ProjectZomboid/
└── mods/
    └── WardianMod/
        ├── mod.info
        └── media/
            └── lua/
                └── server/
                    └── Wardian.lua
```

### Commands not working

- Ensure you have admin access level on the server
- Set admin via server admin panel or `servertest.ini`
- Use exact command syntax: `/wardian status`

### "Usage limit exceeded" error

**What it means**: Used all 5,000 free messages this month

**Fix:**
- Check usage: dashboard.wardian.gg/usage
- Upgrade plan: dashboard.wardian.gg/subscription

**Pricing:**
- Starter (5k): $19/mo
- Growth (30k): $99/mo
- Pro (100k): $200/mo

## Next Steps

1. ✅ Mod installed and working
2. 📊 Monitor dashboard analytics
3. ⚙️ Tune settings for your community
4. 📈 Upgrade tier as server grows
5. 🎮 Enjoy a cleaner, safer chat environment!

## Get Help

- **Docs**: [docs.wardian.gg](https://docs.wardian.gg)
- **Dashboard**: [dashboard.wardian.gg](https://dashboard.wardian.gg)
- **Discord**: [discord.gg/wardian](https://discord.gg/wardian)
- **Email**: support@wardian.gg

---

**Enjoy the apocalypse with less toxicity!** 🧟‍♂️🎉

Wardian keeps your Project Zomboid community clean so you can focus on surviving the zombie hordes.

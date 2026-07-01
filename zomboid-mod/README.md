# Wardian for Project Zomboid

AI-powered chat moderation for Project Zomboid multiplayer servers. Automatically detects and handles toxic behavior, spam, and harassment in the zombie apocalypse.

## Features

- Real-time AI chat moderation
- Automatic action execution (warn/mute/kick/ban)
- Admin commands for server management
- Admin bypass (moderators not moderated)
- Mute system with auto-unmute
- Dashboard analytics integration
- Works with vanilla and modded servers

## Requirements

- Project Zomboid dedicated server (Build 41+)
- Wardian account and API key ([dashboard.wardian.gg](https://dashboard.wardian.gg))
- Java 11+ (included with PZ server)

## Installation

### Method 1: Steam Workshop (When Available)

1. Subscribe to Wardian on Steam Workshop
2. Restart your server
3. Configure API key (see Configuration section)

### Method 2: Manual Installation

1. Download the Wardian mod
2. Extract to your Project Zomboid server directory:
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

3. Edit `ServerOptions.ini` and add to mods line:
   ```ini
   Mods=WardianMod
   WorkshopItems=
   ```

4. Restart server

## Configuration

### Quick Setup (5 Minutes)

1. **Get API Key**
   - Go to [dashboard.wardian.gg](https://dashboard.wardian.gg)
   - Sign up (free tier: 5,000 messages/month)
   - Copy your API key

2. **Configure Mod**
   - Edit `mods/WardianMod/media/lua/server/Wardian.lua`
   - Find the `config` section (line ~15)
   - Replace `your_api_key_here` with your actual API key:

   ```lua
   Wardian = {
       config = {
           apiKey = "wdn_your_api_key_here",
           serverId = "my-zomboid-server",
           enabled = true,
           autoExecute = true,
       },
       -- ...
   }
   ```

3. **Restart Server**
   ```bash
   ./start-server.sh  # Linux
   start-server.bat   # Windows
   ```

4. **Verify Installation**
   - Check server console for:
     ```
     [Wardian] Wardian AI Moderation v1.0.0
     [Wardian] API Key configured ✓
     [Wardian] Moderation: ENABLED
     ```

### Advanced Configuration

Edit `media/lua/server/Wardian.lua`:

```lua
Wardian = {
    config = {
        -- Required
        apiKey = "wdn_your_api_key_here",
        apiUrl = "https://api.wardian.gg/v1/moderate",
        serverId = "zomboid-server-1",

        -- Moderation Settings
        enabled = true,              -- Enable/disable moderation
        autoExecute = true,          -- Auto-execute AI recommendations
        logAllMessages = false,      -- Log every chat message (debugging)
        notifyAdmins = true,         -- Notify admins of actions

        -- Durations (in seconds)
        muteDuration = 300,          -- 5 minutes
        tempBanDuration = 3600,      -- 1 hour

        -- Messages
        kickReason = "[Wardian] Kicked for: ",
        banReason = "[Wardian] Banned for: ",
    }
}
```

## Admin Commands

### In-Game Commands

Use the custom command system:

```
/wardian status                  - Show current status and config
/wardian toggle                  - Enable/disable moderation
/wardian unmute <username>       - Manually unmute a player
```

**Note:** Only players with admin access level can use these commands.

## How It Works

1. **Player sends chat message** (say, shout, faction, radio)
2. **Mod checks if player is muted** (if yes, block message)
3. **Message sent to Wardian AI** for analysis
4. **AI detects violations** and recommends action
5. **Mod executes action** based on severity:
   - **Low**: Warning message
   - **Medium**: Mute for 5 minutes
   - **High**: Kick from server
   - **Critical**: Permanent ban
6. **Admins notified** in-game

## Moderation Actions

| Action | Effect | Admin Notification |
|--------|--------|-------------------|
| **Warn** | Player receives warning in chat | ✅ Yes |
| **Mute** | Player can't chat for 5 minutes | ✅ Yes |
| **Kick** | Player removed from server (can rejoin) | ✅ Yes |
| **Ban** | Permanent ban from server | ✅ Yes |

### Admin Bypass

Players with admin access level (set via server admin panel) automatically bypass moderation.

To change this, edit `Wardian.lua` and comment out:

```lua
-- if isPlayerAdmin(player) then
--     return
-- end
```

## What Gets Detected?

Wardian AI detects:
- **Toxicity**: Insults, harassment, flame wars
- **Hate Speech**: Slurs, discriminatory language
- **Spam**: Repeated messages, advertising
- **Sexual Content**: Inappropriate messages
- **Threats**: Death threats, doxxing
- **Griefing**: Coordination to grief/troll

## Chat Types Moderated

- ✅ Say (local chat)
- ✅ Shout (yelling)
- ✅ Faction chat
- ✅ Radio chat
- ✅ General chat
- ✅ Admin chat (optional)

## Dashboard Integration

View analytics at [dashboard.wardian.gg](https://dashboard.wardian.gg):
- Real-time message stats
- Violation trends
- Player profiles
- Manual review queue

## Pricing

| Tier | Messages/Month | Price | Best For |
|------|----------------|-------|----------|
| **Starter** | 5,000 | $19/mo | Small servers (10-30 players) |
| **Growth** | 30,000 | $99/mo | Medium servers (30-100 players) |
| **Pro** | 100,000 | $200/mo | Large servers (100+ players) |

**Free trial**: 5,000 messages/month, no credit card required.

## Troubleshooting

### Mod not loading

**Check mod is enabled:**
- Open `ServerOptions.ini`
- Look for `Mods=WardianMod`
- Ensure no typos

**Check server console:**
```
tail -f Zomboid/console.txt
# Look for [Wardian] messages
```

### API key errors

```
[Wardian] WARNING: API Key not configured!
```
- Edit `media/lua/server/Wardian.lua`
- Set `apiKey = "wdn_your_key_here"`
- Restart server

```
Error 401: Unauthorized
```
- Check API key is correct
- Ensure key starts with `wdn_`
- Verify key is active at dashboard.wardian.gg

### Usage limit exceeded

```
[Wardian] USAGE LIMIT EXCEEDED
```
- You've reached monthly message limit
- Check usage at dashboard.wardian.gg/usage
- Upgrade plan at dashboard.wardian.gg/subscription

### Mutes not persisting

- Mutes are stored in memory (lost on server restart)
- For persistent mutes, use Project Zomboid's built-in ban system
- Or restart server less frequently

### Commands not working

- Ensure you have admin access level
- Use exact command syntax: `/wardian status`
- Check server console for errors

## Technical Details

### How HTTP Requests Work

Project Zomboid's Lua doesn't have native HTTP support, so the mod uses Java reflection to access Java's `HttpURLConnection` class. This allows making HTTP requests to the Wardian API.

### Compatibility

**Works with:**
- ✅ Vanilla Project Zomboid servers
- ✅ Modded servers
- ✅ Build 41 (current stable)
- ✅ All server hosting providers

**Tested with popular mods:**
- ✅ Superb Survivors
- ✅ Expanded Helicopter Events
- ✅ Advanced Trajectory
- ✅ Vehicle mods

### Performance

- **Memory**: ~5MB
- **CPU**: <1% impact
- **Network**: ~1KB per moderated message
- **Latency**: <500ms API response

Tested on servers with:
- 50+ concurrent players
- 200+ messages/hour
- Multiple other mods running

## Support

- **Documentation**: [docs.wardian.gg](https://docs.wardian.gg)
- **Dashboard**: [dashboard.wardian.gg](https://dashboard.wardian.gg)
- **Discord**: [discord.gg/wardian](https://discord.gg/wardian)
- **Email**: support@wardian.gg
- **Steam Workshop**: Leave a comment

## Version History

### v1.0.0 (2025-01-02)
- Initial release
- Real-time chat moderation
- Warn/mute/kick/ban actions
- Admin commands
- Dashboard integration

## Roadmap

### v1.1 (Planned)
- Persistent mute storage (file-based)
- Whitelist system for trusted players
- Custom severity thresholds
- Multi-language support

### v1.2 (Planned)
- Integration with Discord webhooks
- Scheduled moderation (stricter at night)
- Player reputation system
- Radio channel-specific rules

## License

Proprietary - Wardian AI Moderation Platform
© 2025 Wardian. All rights reserved.

Get your API key at [dashboard.wardian.gg](https://dashboard.wardian.gg)

---

## FAQ

### Does this work on dedicated servers?
Yes, this is specifically designed for dedicated servers.

### Does it work on peer-to-peer/non-dedicated?
No, it requires a dedicated server with mod support.

### Can I modify the code?
You can modify for your own server, but cannot redistribute.

### Does it slow down my server?
No, negligible performance impact (<1% CPU).

### How do I update the mod?
Redownload and replace the files, restart server.

### Can I use this with other admin mods?
Yes, it's compatible with most admin tools.

### What if the API goes down?
The mod fails open - messages go through if API is unreachable.

### How do I report bugs?
Email support@wardian.gg or post on our Discord.

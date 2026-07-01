# Wardian for Garry's Mod

AI-powered chat moderation for GMod servers with support for DarkRP, TTT, Sandbox, and all game modes.

## Features

- Real-time AI chat moderation
- Automatic toxic player handling (warn/mute/kick/ban)
- DarkRP roleplay rule enforcement
- Admin commands and controls
- ULX integration (optional)
- Persistent mute system
- Dashboard analytics

## Requirements

- Garry's Mod dedicated server
- Wardian account and API key ([dashboard.wardian.gg](https://dashboard.wardian.gg))
- Optional: ULX Admin Mod (for enhanced admin commands)

## Installation

### Method 1: Steam Workshop (Recommended)

1. Subscribe to Wardian on Steam Workshop: [Workshop Link](https://steamcommunity.com/sharedfiles/filedetails/?id=XXXXXXX)
2. Restart your server
3. Configure your API key (see Configuration section)

### Method 2: Manual Installation

1. Download the addon files
2. Extract to `garrysmod/addons/wardian/`
3. Your folder structure should look like:
   ```
   garrysmod/
   └── addons/
       └── wardian/
           ├── addon.json
           └── lua/
               └── autorun/
                   └── server/
                       └── wardian.lua
   ```
4. Restart your server

## Configuration

### Quick Setup (5 Minutes)

1. **Get API Key**
   - Go to [dashboard.wardian.gg](https://dashboard.wardian.gg)
   - Sign up (free tier: 5,000 messages/month)
   - Copy your API key

2. **Configure Server**
   - Join your server as superadmin
   - Open console (`~` key)
   - Type: `wardian_setkey wdn_your_api_key_here`
   - Press Enter

3. **Verify Installation**
   - Type: `wardian_status`
   - You should see:
     ```
     === Wardian AI Moderation Status ===
     Enabled: true
     Auto-Execute: true
     API Key: Configured
     ====================================
     ```

### Advanced Configuration

Edit `garrysmod/data/wardian_config.txt` (created after first run):

```json
{
    "api_key": "wdn_your_api_key_here",
    "api_url": "https://api.wardian.gg/v1/moderate",
    "server_id": "gmod-darkrp-1",
    "enabled": true,
    "auto_execute": true,
    "log_all_messages": false,
    "mute_duration": 300,
    "kick_reason": "Kicked by AI Moderator",
    "ban_reason": "Banned by AI Moderator",
    "notify_admins": true
}
```

## Admin Commands

### Console Commands

```
wardian_status           - Show current status and configuration
wardian_toggle           - Enable/disable moderation
wardian_setkey <key>     - Set your API key
wardian_unmute <player>  - Manually unmute a player
```

### Chat Commands (Admin Only)

```
!wardian                 - Show status
!wardian toggle          - Toggle moderation on/off
```

### ULX Commands (if ULX installed)

```
ulx wardianstatus        - Show status
ulx wardiantoggle        - Toggle moderation
```

**Or use the ULX menu**: Admin → Wardian → Status/Toggle

## How It Works

1. **Player sends chat message** (global or team chat)
2. **Addon checks if player is muted** (if yes, block message)
3. **Message sent to Wardian AI** for analysis
4. **AI detects violations** (toxicity, spam, hate speech, etc.)
5. **Auto-execute actions** based on severity:
   - **Low severity**: Warning message
   - **Medium severity**: Mute for 5 minutes
   - **High severity**: Kick from server
   - **Critical severity**: Permanent ban
6. **Admins notified** of all moderation actions

## Moderation Actions

| Action | Effect | Admin Notification |
|--------|--------|-------------------|
| **Warn** | Player receives warning message | Yes |
| **Mute** | Player can't chat for 5 minutes (configurable) | Yes |
| **Kick** | Player removed from server (can rejoin) | Yes |
| **Ban** | Permanent ban from server | Yes |

## Game Mode Support

### DarkRP
- Detects FailRP and metagaming
- Enforces roleplay chat standards
- Handles RDM threats and toxicity

### TTT (Trouble in Terrorist Town)
- Prevents metagaming and ghosting
- Detects RDM threats
- Handles toxic behavior during rounds

### Sandbox / Build Servers
- Prevents griefing coordination
- Handles prop spam threats
- General toxicity moderation

### Murder / Prophunt / Other Modes
- Universal toxic behavior detection
- Game-mode agnostic moderation
- Works with all GMod game modes

## What Gets Detected?

Wardian AI automatically detects:

- **Toxicity**: Insults, flame wars, harassment
- **Hate Speech**: Slurs, discriminatory language
- **Spam**: Repeated messages, advertising
- **Roleplay Violations** (DarkRP): FailRP, metagaming, NLR breaks
- **Sexual Content**: Inappropriate messages
- **Threats**: Death threats, doxxing, swatting
- **Griefing**: Prop spam threats, RDM coordination

## Usage Limits

| Tier | Messages/Month | Price | Best For |
|------|----------------|-------|----------|
| **Starter** | 5,000 | $19/mo | Small servers (10-30 players) |
| **Growth** | 30,000 | $99/mo | Medium servers (30-100 players) |
| **Pro** | 100,000 | $200/mo | Large servers (100+ players) |

**Free trial**: 5,000 messages/month, no credit card required.

When you reach your limit:
- Addon logs warning to console
- Moderation stops until limit resets or you upgrade
- Upgrade at [dashboard.wardian.gg/subscription](https://dashboard.wardian.gg/subscription)

## Dashboard Features

Access your dashboard at [dashboard.wardian.gg](https://dashboard.wardian.gg):

- **Real-time Stats**: Messages processed, violations detected
- **Player Profiles**: History of warnings/mutes/kicks/bans
- **Analytics**: Charts showing moderation trends
- **Manual Review**: Approve/reject AI decisions
- **Usage Tracking**: Monitor monthly message usage

## Troubleshooting

### Addon not working

**Check addon is loaded:**
```
lua_run PrintTable(file.Find("addons/*", "GAME"))
```
You should see `wardian` in the list.

**Check for errors:**
```
lua_run_cl print("Wardian loaded!")
```

### API key errors

```
Error 401: Unauthorized
```
- Your API key is invalid or not set
- Check with `wardian_status`
- Set key with `wardian_setkey wdn_your_key_here`

### Usage limit exceeded

```
Error 402: Usage limit exceeded
```
- You've reached your monthly message limit
- Check usage at [dashboard.wardian.gg/usage](https://dashboard.wardian.gg/usage)
- Upgrade plan at [dashboard.wardian.gg/subscription](https://dashboard.wardian.gg/subscription)

### Mutes not persisting

- Mutes are saved to `garrysmod/data/wardian_muted.txt`
- Check file permissions
- Ensure server has write access to `data/` folder

### Conflicts with other addons

**Compatible with:**
- ULX Admin Mod
- DarkRP
- ServerGuard
- FAdmin
- Most popular addons

**Known conflicts:**
- None currently reported

If you find a conflict, report at: support@wardian.gg

## Performance

- **CPU Impact**: <1% on average server
- **Memory**: ~2MB
- **Network**: ~1KB per moderated message
- **Latency**: API responses in <500ms

Tested on servers with:
- 100+ concurrent players
- 1000+ messages/hour
- Multiple game modes

## Support

- **Documentation**: [docs.wardian.gg](https://docs.wardian.gg)
- **Dashboard**: [dashboard.wardian.gg](https://dashboard.wardian.gg)
- **Discord**: [discord.gg/wardian](https://discord.gg/wardian)
- **Email**: support@wardian.gg
- **Steam Workshop**: Leave a comment or discussion thread

## Version History

### v1.0.0 (2025-01-02)
- Initial release
- Real-time chat moderation
- ULX integration
- Persistent mute system
- Admin commands

## License

Proprietary - Wardian AI Moderation Platform
© 2025 Wardian. All rights reserved.

Get your API key at [dashboard.wardian.gg](https://dashboard.wardian.gg)

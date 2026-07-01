# Wardian for FiveM

AI-powered chat moderation for FiveM roleplay servers. Works with ESX, QBCore, and standalone servers.

## Features

- Real-time AI chat moderation
- Roleplay context awareness (IC vs OOC)
- ESX and QBCore framework integration
- Automatic player management (warn/mute/kick/ban)
- Admin commands and permissions
- Discord webhook notifications
- Dashboard analytics
- Channel-specific moderation

## Requirements

- FiveM server (latest artifact recommended)
- Wardian account and API key ([dashboard.wardian.gg](https://dashboard.wardian.gg))
- Optional: ESX or QBCore framework

## Installation

1. **Download the resource**
   ```bash
   cd resources/
   git clone https://github.com/wardian/wardian-fivem.git wardian
   # Or download and extract manually
   ```

2. **Add to server.cfg**
   ```cfg
   ensure wardian
   ```

3. **Configure** (see Configuration section below)

4. **Restart server**

## Configuration

Edit `wardian/config.lua`:

### Basic Setup

```lua
-- Get your API key from https://dashboard.wardian.gg
Config.ApiKey = 'wdn_your_api_key_here'

-- Unique identifier for your server
Config.ServerId = 'my-fivem-server-1'

-- Enable/disable moderation
Config.Enabled = true

-- Auto-execute AI recommendations
Config.AutoExecute = true
```

### Framework Integration

```lua
-- Which framework? Options: 'esx', 'qbcore', 'standalone'
Config.Framework = 'esx'

-- ESX settings
Config.ESX = {
    enabled = true,
    sharedObject = 'esx:getSharedObject'
}

-- QBCore settings
Config.QBCore = {
    enabled = false,
    sharedObject = 'qb-core'
}
```

### Roleplay Features

```lua
-- Detect IC (in-character) vs OOC (out-of-character)
Config.DetectRoleplayContext = true

-- OOC chat prefixes
Config.OOCPrefixes = {
    '/ooc',
    '//',
    '((',
    'OOC:',
}
```

### Channel Moderation

```lua
Config.ModerateChannels = {
    ['all'] = true,      -- Global chat
    ['ooc'] = true,      -- Out-of-character
    ['me'] = false,      -- Roleplay actions (usually safe)
    ['do'] = false,      -- Roleplay descriptions (usually safe)
    ['ad'] = false,      -- Advertisements
}
```

### Discord Webhooks

```lua
Config.DiscordWebhook = {
    enabled = true,
    url = 'https://discord.com/api/webhooks/...',
    botName = 'Wardian Moderation',
    color = 16744192, -- Orange
}
```

## Admin Commands

### In-Game Commands

```
/wardian                  - Show status and configuration
/wardian toggle           - Enable/disable moderation
/wardian unmute <id>      - Manually unmute a player
```

### Console Commands

```
wardian                   - Show status
wardian toggle            - Toggle moderation
wardian unmute <id>       - Unmute player
```

## Permissions

Add to your server.cfg or permissions system:

```cfg
# Grant admin permission to use Wardian commands
add_ace group.admin wardian.admin allow

# Grant bypass permission (staff won't be moderated)
add_ace group.admin wardian.bypass allow
add_ace group.mod wardian.bypass allow
```

## How It Works

1. **Player sends chat message** (global, OOC, etc.)
2. **Resource checks if player is muted** (if yes, block message)
3. **AI analyzes message** for violations
4. **Auto-execute actions** based on severity:
   - **Low**: Warning message
   - **Medium**: Mute for 5 minutes
   - **High**: Kick from server
   - **Critical**: Permanent ban
5. **Admins notified** in-game and via Discord

## Moderation Actions

| Action | Effect | Duration |
|--------|--------|----------|
| **Warn** | Player receives warning message | N/A |
| **Mute** | Player can't use chat | 5 minutes (configurable) |
| **Kick** | Player removed from server (can rejoin) | N/A |
| **Ban** | Permanent ban from server | Permanent (configurable) |

## Roleplay-Specific Features

### In-Character vs Out-of-Character

Wardian understands roleplay context:

```
Player: "I'm going to rob the bank!" (IC)
→ Allowed (roleplay)

Player: "kys noob" (IC or OOC)
→ Flagged (toxic)

Player: "// Anyone want to do a heist?" (OOC)
→ Moderated with OOC context
```

### Failrp/Metagaming Detection

```
Player: "I saw on your stream you're at the bank"
→ Flagged (metagaming)

Player: "OOC: Stop breaking character"
→ May flag if toxic tone
```

## What Gets Detected?

- **Toxicity**: Insults, harassment, flame wars
- **Hate Speech**: Slurs, discrimination
- **Spam**: Repeated messages, advertising
- **Sexual Content**: ERP in public chat
- **Metagaming**: Using OOC info IC
- **Failrp**: Breaking character/server rules
- **Threats**: Death threats, doxxing

## Framework Integration

### ESX Example

```lua
-- Wardian automatically integrates with ESX
-- Use ESX player data for enhanced tracking
Config.Framework = 'esx'
Config.ESX.enabled = true
```

### QBCore Example

```lua
-- Wardian automatically integrates with QBCore
Config.Framework = 'qbcore'
Config.QBCore.enabled = true
```

### Standalone

```lua
-- Works without any framework
Config.Framework = 'standalone'
```

## Dashboard Features

Access at [dashboard.wardian.gg](https://dashboard.wardian.gg):

- **Real-time Analytics**: Messages, violations, actions
- **Player Profiles**: Violation history, patterns
- **Manual Review**: Approve/reject AI decisions
- **Usage Tracking**: Monthly message usage

## Pricing

| Tier | Messages/Month | Price | Best For |
|------|----------------|-------|----------|
| **Starter** | 5,000 | $19/mo | Small RP servers (10-30 players) |
| **Growth** | 30,000 | $99/mo | Medium RP servers (30-100 players) |
| **Pro** | 100,000 | $200/mo | Large RP servers (100+ players) |

**Free trial**: 5,000 messages/month, no credit card required.

## Troubleshooting

### Resource not starting

**Check resource name:**
```
Ensure resources/wardian/ (not resources/wardian-fivem/)
```

**Check server.cfg:**
```cfg
ensure wardian
# NOT start wardian (use 'ensure' for auto-restart)
```

### API errors

```
Error 401: Unauthorized
```
- Check API key in `config.lua`
- Ensure key starts with `wdn_`
- Verify key is active at dashboard.wardian.gg

```
Error 402: Usage limit exceeded
```
- Monthly message limit reached
- Check usage at dashboard.wardian.gg/usage
- Upgrade plan at dashboard.wardian.gg/subscription

### Mutes not working

- Check player has valid identifier (license)
- Verify `/wardian` shows correct status
- Check console for errors

### Discord webhooks not working

- Verify webhook URL is correct
- Test webhook with Discord Webhook tester
- Check `Config.DiscordWebhook.enabled = true`

## Performance

- **CPU Impact**: <2% on average server
- **Memory**: ~5MB
- **Network**: ~1KB per moderated message
- **Latency**: API responses in <500ms

Tested on servers with:
- 150+ concurrent players
- 2000+ messages/hour
- ESX and QBCore frameworks

## Compatibility

### Compatible Frameworks
- ✅ ESX
- ✅ QBCore
- ✅ vRP (standalone mode)
- ✅ Standalone servers

### Compatible Resources
- ✅ pma-voice
- ✅ saltychat
- ✅ ox_lib
- ✅ qb-management
- ✅ Most popular resources

### Known Conflicts
- None currently reported

## Support

- **Documentation**: [docs.wardian.gg](https://docs.wardian.gg)
- **Dashboard**: [dashboard.wardian.gg](https://dashboard.wardian.gg)
- **Discord**: [discord.gg/wardian](https://discord.gg/wardian)
- **Email**: support@wardian.gg

## Version History

### v1.0.0 (2025-01-02)
- Initial release
- ESX and QBCore integration
- Roleplay context detection
- Discord webhooks
- Multi-channel moderation
- Admin commands

## License

Proprietary - Wardian AI Moderation Platform
© 2025 Wardian. All rights reserved.

Get your API key at [dashboard.wardian.gg](https://dashboard.wardian.gg)

# Wardian for Rust

AI-powered chat moderation for Rust servers using Oxide/uMod.

## Features

- Real-time chat moderation using Wardian AI
- Automatic action execution (warn, mute, kick, ban)
- Admin commands for management
- Configurable settings
- Usage limit handling
- Multi-channel support (Global, Server chat)

## Requirements

- Rust dedicated server
- Oxide/uMod installed ([umod.org](https://umod.org))
- Wardian account and API key ([dashboard.wardian.gg](https://dashboard.wardian.gg))

## Installation

1. **Install Oxide/uMod**
   - Download from [umod.org](https://umod.org/games/rust)
   - Extract to your Rust server directory
   - Restart server to generate Oxide folders

2. **Install Wardian Plugin**
   ```bash
   # Copy Wardian.cs to your server's oxide/plugins folder
   cp Wardian.cs /path/to/rust-server/oxide/plugins/
   ```

3. **Configure API Key**
   - Start your server (this generates the config file)
   - Stop server
   - Edit `oxide/config/Wardian.json`
   - Replace `your_api_key_here` with your actual API key from [dashboard.wardian.gg](https://dashboard.wardian.gg)

4. **Restart Server**
   ```bash
   # Restart your Rust server
   # The plugin will load automatically
   ```

## Configuration

Edit `oxide/config/Wardian.json`:

```json
{
  "API Key": "wdn_your_api_key_here",
  "API URL": "https://api.wardian.gg/v1/moderate",
  "Server ID": "rust-server-1",
  "Enable Moderation": true,
  "Log All Messages": false,
  "Auto-Execute Actions": true,
  "Mute Duration (seconds)": 300,
  "Kick Reason": "Kicked by AI Moderator",
  "Ban Reason": "Banned by AI Moderator"
}
```

### Configuration Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| API Key | string | `your_api_key_here` | Your Wardian API key |
| API URL | string | `https://api.wardian.gg/v1/moderate` | Wardian API endpoint |
| Server ID | string | `rust-server-1` | Unique identifier for your server |
| Enable Moderation | bool | `true` | Enable/disable moderation |
| Log All Messages | bool | `false` | Log all chat messages to console |
| Auto-Execute Actions | bool | `true` | Automatically execute AI recommendations |
| Mute Duration (seconds) | int | `300` | How long to mute players (5 minutes) |
| Kick Reason | string | `Kicked by AI Moderator` | Default kick message |
| Ban Reason | string | `Banned by AI Moderator` | Default ban message |

## Admin Commands

All commands require admin privileges.

```
/wardian - Show help and status
/wardian status - Display current configuration
/wardian toggle - Enable/disable moderation
/wardian reload - Reload configuration from file
```

## How It Works

1. **Player sends chat message** in Global or Server chat
2. **Plugin captures message** and sends to Wardian API with player info
3. **AI analyzes message** for toxicity, spam, harassment, etc.
4. **API returns recommendation** (warn/mute/kick/ban/none)
5. **Plugin executes action** automatically (if Auto-Execute enabled)
6. **Admins notified** of all moderation actions

## Moderation Actions

| Action | Effect |
|--------|--------|
| **Warn** | Sends warning message to player + notifies admins |
| **Mute** | Prevents player from chatting for configured duration |
| **Kick** | Removes player from server (can rejoin) |
| **Ban** | Permanently bans player from server |
| **Delete** | Message not broadcast (automatic in Rust) |

## Usage Limits

Wardian enforces monthly message limits based on your subscription tier:

- **Starter**: 5,000 messages/month
- **Growth**: 30,000 messages/month
- **Pro**: 100,000 messages/month

When you reach your limit:
- Plugin logs a warning to console
- Messages are NOT moderated until limit resets or you upgrade
- Upgrade at [dashboard.wardian.gg/subscription](https://dashboard.wardian.gg/subscription)

## Troubleshooting

### Plugin not loading
- Check `oxide/logs/` for errors
- Ensure you're running latest Oxide/uMod version
- Verify Wardian.cs is in `oxide/plugins/` folder

### API Key errors
```
Error 401: Unauthorized
```
- Check your API key in `oxide/config/Wardian.json`
- Ensure key starts with `wdn_`
- Verify key is active at [dashboard.wardian.gg](https://dashboard.wardian.gg)

### Usage limit exceeded
```
Error 402: Usage limit exceeded
```
- You've reached your monthly message limit
- Check usage at [dashboard.wardian.gg/usage](https://dashboard.wardian.gg/usage)
- Upgrade plan at [dashboard.wardian.gg/subscription](https://dashboard.wardian.gg/subscription)

### Mute not working
- Rust doesn't have native mute functionality
- Plugin uses permission system: `wardian.muted`
- Players with this permission are tracked as muted
- Third-party chat plugins may interfere

## Support

- **Documentation**: [docs.wardian.gg](https://docs.wardian.gg)
- **Dashboard**: [dashboard.wardian.gg](https://dashboard.wardian.gg)
- **Discord**: [discord.gg/wardian](https://discord.gg/wardian)
- **Email**: support@wardian.gg

## Version History

- **1.0.0** (2025-01-02) - Initial release
  - Real-time chat moderation
  - Auto-execute actions
  - Admin commands
  - Usage limit handling

## License

Proprietary - Wardian AI Moderation Platform
© 2025 Wardian. All rights reserved.

# Wardian Discord Bot

AI-powered moderation bot for Discord servers. Automatically detects and handles toxic behavior, spam, hate speech, and more.

## Features

- Real-time AI chat moderation
- Automatic action execution (warn/mute/kick/ban/delete)
- DM notifications to users
- Admin channel notifications
- Auto-create and manage mute role
- Configurable settings via environment variables
- Dashboard analytics integration
- Cross-game compatible (works with any Discord community)

## Requirements

- Node.js 18 or higher
- Discord Bot Token
- Wardian API Key ([dashboard.wardian.gg](https://dashboard.wardian.gg))

## Installation

### 1. Create Discord Bot

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application"
3. Name it "Wardian" (or your preferred name)
4. Go to "Bot" tab
5. Click "Add Bot"
6. Enable these **Privileged Gateway Intents**:
   - ✅ Message Content Intent
   - ✅ Server Members Intent
7. Click "Reset Token" and copy the token

### 2. Invite Bot to Server

1. Go to "OAuth2" → "URL Generator"
2. Select scopes:
   - ✅ bot
   - ✅ applications.commands
3. Select bot permissions:
   - ✅ Manage Roles
   - ✅ Kick Members
   - ✅ Ban Members
   - ✅ Manage Messages
   - ✅ Send Messages
   - ✅ Read Message History
   - ✅ Manage Channels (for mute role)
4. Copy the generated URL and open it
5. Select your server and authorize

### 3. Install Bot

```bash
# Clone or download this repository
git clone https://github.com/wardian/wardian-discord-bot.git
cd wardian-discord-bot

# Install dependencies
npm install

# Copy environment template
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use any text editor
```

### 4. Configure Environment

Edit `.env`:

```env
# Discord credentials
DISCORD_TOKEN=your_discord_bot_token_here
DISCORD_CLIENT_ID=your_discord_client_id_here

# Wardian API
WARDIAN_API_KEY=wdn_your_api_key_here
WARDIAN_API_URL=https://api.wardian.gg/v1/moderate
WARDIAN_SERVER_ID=my-discord-server

# Settings
AUTO_EXECUTE=true
MUTE_DURATION=300
MUTE_ROLE_NAME=Muted
```

**Get your Wardian API key:**
1. Go to [dashboard.wardian.gg](https://dashboard.wardian.gg)
2. Sign up (free trial: 5,000 messages/month)
3. Click "Download" → Copy API key

### 5. Start Bot

```bash
# Production
npm start

# Development (auto-restart on changes)
npm run dev
```

You should see:
```
===========================================
Wardian Discord Bot v1.0.0
===========================================
Logged in as: Wardian#1234
Serving 1 servers
[Wardian] API Key configured ✓
[Wardian] Auto-Execute: true
===========================================
```

## Configuration Options

| Variable | Description | Default |
|----------|-------------|---------|
| `DISCORD_TOKEN` | Your Discord bot token | Required |
| `DISCORD_CLIENT_ID` | Your Discord application ID | Required |
| `WARDIAN_API_KEY` | Your Wardian API key | Required |
| `WARDIAN_SERVER_ID` | Unique ID for this Discord server | `discord-server-1` |
| `AUTO_EXECUTE` | Automatically execute AI recommendations | `true` |
| `LOG_ALL_MESSAGES` | Log every message to console (debugging) | `false` |
| `NOTIFY_ADMINS` | Send moderation logs to admin channels | `true` |
| `MUTE_DURATION` | Mute duration in seconds | `300` (5 min) |
| `MUTE_ROLE_NAME` | Name of the mute role | `Muted` |

## How It Works

1. **User sends message** in any channel
2. **Bot intercepts message** and sends to Wardian AI
3. **AI analyzes message** for violations
4. **Bot executes action** based on severity:
   - **Low**: Warning DM + notification
   - **Medium**: Mute + delete message
   - **High**: Kick from server
   - **Critical**: Permanent ban
5. **Admins notified** in mod channels

## Moderation Actions

| Action | Effect | Notification |
|--------|--------|--------------|
| **Warn** | DM warning to user | ✅ Admin channel |
| **Mute** | Assign mute role for 5 minutes | ✅ Admin channel + DM |
| **Kick** | Remove from server (can rejoin) | ✅ Admin channel + DM |
| **Ban** | Permanent ban + delete last 24h messages | ✅ Admin channel + DM |
| **Delete** | Remove message silently | ❌ Silent |

### Mute Role

The bot automatically:
- Creates "Muted" role if it doesn't exist
- Updates all channel permissions to deny:
  - Send Messages
  - Add Reactions
  - Speak (voice channels)
- Removes role after configured duration

## What Gets Detected?

Wardian AI detects:
- **Toxicity**: Insults, harassment, flame wars
- **Hate Speech**: Slurs, discriminatory language
- **Spam**: Repeated messages, advertising, scams
- **Sexual Content**: NSFW content in SFW channels
- **Threats**: Death threats, doxxing, swatting
- **Scams**: Phishing links, fake giveaways

## Admin Bypass

Users with Administrator permission bypass moderation automatically. To change this, edit `src/index.js`:

```javascript
// Comment out this block to moderate everyone:
if (message.member.permissions.has(PermissionFlagsBits.Administrator)) {
    return;
}
```

## Admin Notifications

The bot sends moderation logs to channels with these keywords in the name:
- `mod` (e.g., #mod-log, #moderation)
- `admin` (e.g., #admin-chat)
- `log` (e.g., #bot-logs)

Create a channel named `#mod-log` to receive notifications.

## Dashboard Integration

View analytics at [dashboard.wardian.gg](https://dashboard.wardian.gg):
- Real-time message stats
- Violation trends
- Player profiles
- Manual review queue

## Pricing

| Tier | Messages/Month | Price | Best For |
|------|----------------|-------|----------|
| **Starter** | 5,000 | $19/mo | Small servers (100-500 members) |
| **Growth** | 30,000 | $99/mo | Medium servers (500-5k members) |
| **Pro** | 100,000 | $200/mo | Large servers (5k+ members) |

**Free trial**: 5,000 messages/month, no credit card required.

## Deployment

### Run with PM2 (Production)

```bash
# Install PM2
npm install -g pm2

# Start bot with PM2
pm2 start src/index.js --name wardian-bot

# Auto-start on server reboot
pm2 startup
pm2 save

# View logs
pm2 logs wardian-bot

# Restart bot
pm2 restart wardian-bot
```

### Run with Docker

```dockerfile
FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm install --production

COPY . .

CMD ["node", "src/index.js"]
```

```bash
# Build
docker build -t wardian-bot .

# Run
docker run -d --name wardian-bot --env-file .env wardian-bot

# Logs
docker logs -f wardian-bot
```

### Deploy to Heroku

1. Create Heroku app: `heroku create wardian-bot`
2. Set environment variables:
   ```bash
   heroku config:set DISCORD_TOKEN=your_token
   heroku config:set WARDIAN_API_KEY=wdn_your_key
   ```
3. Deploy: `git push heroku main`

### Deploy to Railway

1. Create Railway project
2. Connect GitHub repo
3. Set environment variables in Railway dashboard
4. Deploy automatically on push

## Troubleshooting

### Bot not responding

**Check bot is online:**
- Look for green dot next to bot name in Discord
- Check console for startup messages

**Check permissions:**
- Bot needs "Send Messages" permission in channels
- Bot needs "Manage Roles" for muting

**Check intents:**
- Message Content Intent must be enabled
- Server Members Intent must be enabled

### "Missing Permissions" error

Bot needs these permissions:
- Manage Roles (for muting)
- Kick Members
- Ban Members
- Manage Messages (to delete)
- Send Messages
- Read Message History

Re-invite bot with correct permissions.

### Mute not working

**Check role hierarchy:**
- Bot's role must be ABOVE the Mute role
- Drag bot's role higher in Server Settings → Roles

**Check channel permissions:**
- Mute role should deny Send Messages in all channels

### API Errors

```
Error 401: Unauthorized
```
- Check `WARDIAN_API_KEY` in .env
- Ensure key starts with `wdn_`
- Verify key is active at dashboard.wardian.gg

```
Error 402: Usage limit exceeded
```
- Monthly message limit reached
- Check usage at dashboard.wardian.gg/usage
- Upgrade plan at dashboard.wardian.gg/subscription

## Multiple Servers

To run the bot on multiple Discord servers:

### Option 1: Single Bot, Multiple Servers
- Use one bot token
- Bot works on all invited servers
- Share API key and usage limits

### Option 2: Multiple Bots (Recommended for large deployments)
- Create separate bot for each server
- Each has its own `WARDIAN_SERVER_ID`
- Better tracking and isolation

## Performance

- **Memory**: ~50MB
- **CPU**: <1% idle, <5% under load
- **Latency**: <500ms API response
- **Max Messages**: 1000+ per minute

Tested on servers with:
- 10,000+ members
- 100+ concurrent users
- 500+ messages/hour

## Support

- **Documentation**: [docs.wardian.gg](https://docs.wardian.gg)
- **Dashboard**: [dashboard.wardian.gg](https://dashboard.wardian.gg)
- **Discord**: [discord.gg/wardian](https://discord.gg/wardian)
- **Email**: support@wardian.gg

## Version History

### v1.0.0 (2025-01-02)
- Initial release
- Real-time chat moderation
- Warn/mute/kick/ban actions
- Auto mute role management
- Admin notifications
- Dashboard integration

## License

Proprietary - Wardian AI Moderation Platform
© 2025 Wardian. All rights reserved.

Get your API key at [dashboard.wardian.gg](https://dashboard.wardian.gg)

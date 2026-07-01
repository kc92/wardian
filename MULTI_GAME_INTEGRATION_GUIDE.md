# Multi-Game Integration Technical Guide
**Version:** 1.0.0
**Purpose:** Code examples and integration patterns for expanding Wardian to multiple games

---

## 🎯 Core Integration Pattern

All game integrations follow the same pattern:
```
1. Hook into chat event
2. Extract player info (UUID, name, message)
3. Send to Wardian API (/v1/moderate)
4. Receive moderation decision
5. Execute action (warn, mute, kick, ban)
6. Log to dashboard
```

**Backend API stays the same** - only the game plugin changes!

---

## 1. 🦀 Rust (Oxide/uMod Plugin - C#)

### Plugin Structure
```csharp
using Oxide.Core;
using Oxide.Core.Plugins;
using System.Net.Http;
using Newtonsoft.Json;

namespace Oxide.Plugins
{
    [Info("Wardian", "YourName", "1.0.0")]
    [Description("AI-powered chat moderation for Rust")]
    public class Wardian : RustPlugin
    {
        private const string API_URL = "https://api.wardian.gg/v1/moderate";
        private string apiKey;
        private HttpClient httpClient;

        void Init()
        {
            // Load API key from config
            apiKey = Config["ApiKey"] as string ?? "your_api_key_here";
            httpClient = new HttpClient();
            httpClient.DefaultRequestHeaders.Add("Authorization", $"Bearer {apiKey}");
        }

        void OnPlayerChat(BasePlayer player, string message, Chat.ChatChannel channel)
        {
            // Ignore server/admin messages
            if (player == null || player.IsAdmin) return;

            // Send to Wardian API
            ModerateMessage(player, message);
        }

        async void ModerateMessage(BasePlayer player, string message)
        {
            var requestData = new
            {
                message = message,
                player = new
                {
                    uuid = player.UserIDString,
                    name = player.displayName
                },
                timestamp = DateTime.UtcNow.ToString("o")
            };

            var content = new StringContent(
                JsonConvert.SerializeObject(requestData),
                System.Text.Encoding.UTF8,
                "application/json"
            );

            try
            {
                var response = await httpClient.PostAsync(API_URL, content);
                var responseBody = await response.Content.ReadAsStringAsync();
                var result = JsonConvert.DeserializeObject<ModerationResponse>(responseBody);

                // Execute moderation action
                ExecuteAction(player, result);
            }
            catch (Exception ex)
            {
                PrintError($"Wardian API error: {ex.Message}");
            }
        }

        void ExecuteAction(BasePlayer player, ModerationResponse result)
        {
            switch (result.final_action)
            {
                case "warn":
                    player.ChatMessage($"[Wardian] Warning: {result.ai_reasoning}");
                    break;

                case "mute":
                    // Rust doesn't have built-in mute, use ServerUsers
                    ServerUsers.Set(player.userID, ServerUsers.UserGroup.Muted,
                        player.displayName, result.ai_reasoning);
                    ServerUsers.Save();
                    player.ChatMessage("[Wardian] You have been muted.");
                    break;

                case "kick":
                    player.Kick($"[Wardian] {result.ai_reasoning}");
                    break;

                case "ban":
                    ServerUsers.Set(player.userID, ServerUsers.UserGroup.Banned,
                        player.displayName, result.ai_reasoning);
                    ServerUsers.Save();
                    Network.Net.sv.Kick(player.net.connection, result.ai_reasoning);
                    break;
            }
        }
    }

    public class ModerationResponse
    {
        public string final_action { get; set; }
        public string ai_reasoning { get; set; }
        public float ai_confidence { get; set; }
        public bool blocked { get; set; }
    }
}
```

### Installation for Server Operators
```bash
# 1. Install Oxide on Rust server
# 2. Drop Wardian.cs in oxide/plugins/
# 3. Edit oxide/config/Wardian.json:
{
  "ApiKey": "wdn_your_api_key_here"
}
# 4. Reload plugin: o.reload Wardian
```

**Development Effort:** ⏱️ **2 weeks**
- Week 1: Core plugin + API integration
- Week 2: Testing + Oxide-specific features (economy, groups)

---

## 2. 🎮 Garry's Mod (GLua Addon)

### Addon Structure
```lua
-- lua/autorun/server/wardian.lua

Wardian = Wardian or {}
Wardian.Config = {
    APIKey = "your_api_key_here",
    APIURL = "https://api.wardian.gg/v1/moderate",
    Enabled = true
}

-- Load config from data file
function Wardian:LoadConfig()
    if file.Exists("wardian_config.txt", "DATA") then
        local data = file.Read("wardian_config.txt", "DATA")
        self.Config = util.JSONToTable(data)
    end
end

-- Hook into player chat
hook.Add("PlayerSay", "WardianModeration", function(ply, text, teamChat)
    if not Wardian.Config.Enabled then return end
    if ply:IsAdmin() then return end -- Skip admins

    Wardian:ModerateMessage(ply, text)
    return "" -- Block message while checking (return text to allow)
end)

-- Send message to Wardian API
function Wardian:ModerateMessage(ply, message)
    local requestData = util.TableToJSON({
        message = message,
        player = {
            uuid = ply:SteamID64(),
            name = ply:Nick()
        },
        timestamp = os.time()
    })

    HTTP({
        url = self.Config.APIURL,
        method = "POST",
        headers = {
            ["Authorization"] = "Bearer " .. self.Config.APIKey,
            ["Content-Type"] = "application/json"
        },
        body = requestData,
        success = function(code, body)
            local response = util.JSONToTable(body)
            Wardian:ExecuteAction(ply, response, message)
        end,
        failed = function(error)
            print("[Wardian] API Error: " .. error)
            -- Fail open: allow message if API fails
            ply:Say(message, false)
        end
    })
end

-- Execute moderation action
function Wardian:ExecuteAction(ply, response, originalMessage)
    if not response.blocked then
        -- Allow message
        ply:Say(originalMessage, false)
        return
    end

    local action = response.final_action
    local reason = response.ai_reasoning

    if action == "warn" then
        ply:ChatPrint("[Wardian] Warning: " .. reason)
        ply:Say(originalMessage, false) -- Allow message with warning

    elseif action == "mute" then
        -- Set player in muted group (requires ULX or similar)
        if ULib then
            ULib.ucl.authed[ply:SteamID()].group = "muted"
            ply:ChatPrint("[Wardian] You have been muted: " .. reason)
        else
            ply:ChatPrint("[Wardian] Message blocked: " .. reason)
        end

    elseif action == "kick" then
        ply:Kick("[Wardian] " .. reason)

    elseif action == "ban" then
        -- Use ULX ban if available, otherwise RunConsoleCommand
        if ULib then
            ULib.ban(ply, 0, reason) -- 0 = permanent
        else
            RunConsoleCommand("banid", "0", ply:SteamID(), reason)
        end
    end
end

-- Admin command to configure
concommand.Add("wardian_setup", function(ply, cmd, args)
    if not ply:IsAdmin() then return end

    if #args < 1 then
        ply:ChatPrint("Usage: wardian_setup <api_key>")
        return
    end

    Wardian.Config.APIKey = args[1]
    file.Write("wardian_config.txt", util.TableToJSON(Wardian.Config))
    ply:ChatPrint("[Wardian] API key configured successfully!")
end)

-- Initialize
Wardian:LoadConfig()
print("[Wardian] AI Moderation loaded. Version 1.0.0")
```

### Installation for Server Operators
```bash
# 1. Drop entire wardian/ folder in garrysmod/addons/
# 2. In server console or in-game as admin:
wardian_setup wdn_your_api_key_here
# 3. Done! Auto-loads on server restart
```

**Development Effort:** ⏱️ **2 weeks**
- Week 1: Core addon + API integration
- Week 2: ULX/DarkRP integration + Steam Workshop

---

## 3. 🚗 FiveM (GTA V Roleplay - JavaScript)

### Resource Structure
```javascript
// fxmanifest.lua
fx_version 'cerulean'
game 'gta5'

author 'Wardian Team'
description 'AI-powered chat moderation for FiveM'
version '1.0.0'

server_scripts {
    'server.js'
}

client_scripts {
    'client.js'
}

// server.js
const axios = require('axios');

const config = {
    apiKey: GetConvar('wardian_api_key', 'your_api_key_here'),
    apiUrl: 'https://api.wardian.gg/v1/moderate',
    enabled: GetConvarInt('wardian_enabled', 1) === 1
};

// Hook into chat messages
on('chatMessage', async (source, name, message) => {
    if (!config.enabled) return;

    // Check if player is admin (exempt from moderation)
    if (IsPlayerAceAllowed(source, 'wardian.bypass')) return;

    // Cancel message immediately (we'll send it back if approved)
    CancelEvent();

    // Send to Wardian API
    try {
        const response = await axios.post(config.apiUrl, {
            message: message,
            player: {
                uuid: GetPlayerIdentifier(source, 0), // Steam/FiveM ID
                name: name
            },
            timestamp: new Date().toISOString()
        }, {
            headers: {
                'Authorization': `Bearer ${config.apiKey}`,
                'Content-Type': 'application/json'
            },
            timeout: 3000
        });

        const result = response.data;

        // Execute moderation action
        executeAction(source, name, message, result);

    } catch (error) {
        console.error('[Wardian] API Error:', error.message);
        // Fail open: allow message if API fails
        emitNet('chat:addMessage', -1, {
            args: [`[${name}]`, message]
        });
    }
});

function executeAction(source, playerName, message, result) {
    if (!result.blocked) {
        // Allow message
        emitNet('chat:addMessage', -1, {
            args: [`[${playerName}]`, message]
        });
        return;
    }

    const action = result.final_action;
    const reason = result.ai_reasoning;

    switch (action) {
        case 'warn':
            // Send warning to player
            emitNet('chat:addMessage', source, {
                color: [255, 0, 0],
                multiline: true,
                args: ['[Wardian Warning]', reason]
            });
            // Still send the message
            emitNet('chat:addMessage', -1, {
                args: [`[${playerName}]`, message]
            });
            break;

        case 'mute':
            // Mute player (store in database or state bag)
            Player(source).state.muted = true;
            setTimeout(() => {
                Player(source).state.muted = false;
            }, 600000); // 10 minute mute

            emitNet('chat:addMessage', source, {
                color: [255, 0, 0],
                args: ['[Wardian]', 'You have been muted: ' + reason]
            });
            break;

        case 'kick':
            DropPlayer(source, `[Wardian] ${reason}`);
            break;

        case 'ban':
            // Integrate with your ban system (ESX, QBCore, txAdmin, etc.)
            // Example for txAdmin:
            ExecuteCommand(`txaBan ${source} permanent "${reason}"`);
            break;
    }
}

// Admin command to configure
RegisterCommand('wardian', (source, args) => {
    if (!IsPlayerAceAllowed(source, 'command.wardian')) {
        return;
    }

    if (args[0] === 'setup' && args[1]) {
        config.apiKey = args[1];
        SetConvar('wardian_api_key', args[1]);
        emitNet('chat:addMessage', source, {
            color: [0, 255, 0],
            args: ['[Wardian]', 'API key configured successfully!']
        });
    } else {
        emitNet('chat:addMessage', source, {
            args: ['[Wardian]', 'Usage: /wardian setup <api_key>']
        });
    }
}, true);

console.log('[Wardian] AI Moderation loaded. Version 1.0.0');
```

### Installation for Server Operators
```bash
# 1. Drop wardian/ folder in resources/
# 2. Add to server.cfg:
ensure wardian
setr wardian_api_key "wdn_your_api_key_here"
setr wardian_enabled 1

# 3. Restart server
```

**Development Effort:** ⏱️ **3 weeks**
- Week 1: Core resource + API integration
- Week 2: ESX/QBCore integration for bans
- Week 3: Roleplay-specific context (OOC vs IC chat)

---

## 4. 💬 Discord Bot (JavaScript)

### Bot Structure
```javascript
// index.js
const { Client, GatewayIntentBits } = require('discord.js');
const axios = require('axios');
require('dotenv').config();

const client = new Client({
    intents: [
        GatewayIntentBits.Guilds,
        GatewayIntentBits.GuildMessages,
        GatewayIntentBits.MessageContent
    ]
});

const config = {
    apiKey: process.env.WARDIAN_API_KEY,
    apiUrl: 'https://api.wardian.gg/v1/moderate',
    botToken: process.env.DISCORD_BOT_TOKEN
};

client.on('ready', () => {
    console.log(`[Wardian] Logged in as ${client.user.tag}`);
});

client.on('messageCreate', async (message) => {
    // Ignore bots, DMs, and admins
    if (message.author.bot) return;
    if (!message.guild) return;
    if (message.member.permissions.has('Administrator')) return;

    try {
        const response = await axios.post(config.apiUrl, {
            message: message.content,
            player: {
                uuid: message.author.id,
                name: message.author.username
            },
            timestamp: new Date().toISOString()
        }, {
            headers: {
                'Authorization': `Bearer ${config.apiKey}`,
                'Content-Type': 'application/json'
            },
            timeout: 3000
        });

        const result = response.data;

        // Execute moderation action
        if (result.blocked) {
            await message.delete();
            await executeAction(message, result);
        }

    } catch (error) {
        console.error('[Wardian] API Error:', error.message);
        // Fail open: don't delete message if API fails
    }
});

async function executeAction(message, result) {
    const action = result.final_action;
    const reason = result.ai_reasoning;
    const member = message.member;

    switch (action) {
        case 'warn':
            await message.channel.send(
                `⚠️ ${member}, your message was flagged: ${reason}`
            );
            break;

        case 'mute':
            const mutedRole = message.guild.roles.cache.find(r => r.name === 'Muted');
            if (mutedRole) {
                await member.roles.add(mutedRole);
                await message.channel.send(
                    `🔇 ${member} has been muted: ${reason}`
                );

                // Auto-unmute after 10 minutes
                setTimeout(async () => {
                    await member.roles.remove(mutedRole);
                }, 600000);
            }
            break;

        case 'kick':
            await member.kick(`[Wardian] ${reason}`);
            await message.channel.send(
                `👢 ${member.user.tag} has been kicked: ${reason}`
            );
            break;

        case 'ban':
            await member.ban({ reason: `[Wardian] ${reason}` });
            await message.channel.send(
                `🔨 ${member.user.tag} has been banned: ${reason}`
            );
            break;
    }
}

// Slash command to configure
client.on('interactionCreate', async (interaction) => {
    if (!interaction.isChatInputCommand()) return;

    if (interaction.commandName === 'wardian-setup') {
        if (!interaction.memberPermissions.has('Administrator')) {
            return interaction.reply({
                content: 'You need Administrator permission to use this command.',
                ephemeral: true
            });
        }

        await interaction.reply({
            content: `✅ Wardian is active! Visit https://dashboard.wardian.gg to manage settings.`,
            ephemeral: true
        });
    }
});

client.login(config.botToken);
```

### Installation for Server Operators
```bash
# 1. Invite bot to Discord server:
https://discord.com/oauth2/authorize?client_id=YOUR_BOT_ID&permissions=8&scope=bot

# 2. Configure at dashboard.wardian.gg/integrations/discord
# 3. Done! Bot auto-moderates
```

**Development Effort:** ⏱️ **2 weeks**
- Week 1: Core bot + API integration
- Week 2: Dashboard for per-server config, bot listing

---

## 5. 🦖 ARK: Survival Evolved (C++ ARKAPI Plugin)

### Plugin Structure (Simplified)
```cpp
// WardianPlugin.cpp
#include <API/ARK/Ark.h>
#include <curl/curl.h>
#include <json.hpp>

using json = nlohmann::json;

class WardianPlugin : public IBasePlugin
{
public:
    void Init() override
    {
        // Load API key from config
        apiKey = GetConfig()->GetString("ApiKey", "your_api_key_here");

        // Hook into chat event
        ArkApi::GetHooks().AddHook("UShooterCheatManager.ServerChat",
            &WardianPlugin::OnPlayerChat);
    }

    static void OnPlayerChat(AShooterPlayerController* player,
                             FString* message, EChatSendMode::Type mode)
    {
        if (!player || mode == EChatSendMode::GlobalChat) return;

        std::string playerName = player->GetPlayerCharacter()->
            PlayerNameField().ToString();
        std::string playerUUID = player->GetUniqueID().ToString();
        std::string msgText = message->ToString();

        // Send to Wardian API
        ModerateMessage(player, playerName, playerUUID, msgText);
    }

    static void ModerateMessage(AShooterPlayerController* player,
                                const std::string& name,
                                const std::string& uuid,
                                const std::string& message)
    {
        // HTTP POST to Wardian API
        json requestData = {
            {"message", message},
            {"player", {
                {"uuid", uuid},
                {"name", name}
            }},
            {"timestamp", GetCurrentTimestamp()}
        };

        // Use libcurl to send request
        std::string response = SendHTTPRequest(apiUrl, apiKey,
                                               requestData.dump());

        if (!response.empty()) {
            json result = json::parse(response);
            ExecuteAction(player, result);
        }
    }

    static void ExecuteAction(AShooterPlayerController* player,
                             const json& result)
    {
        std::string action = result["final_action"];
        std::string reason = result["ai_reasoning"];

        if (action == "warn") {
            ArkApi::GetApiUtils().SendChatMessage(player,
                L"[Wardian]", *FString(reason.c_str()));
        }
        else if (action == "kick") {
            player->Kick(*FString(reason.c_str()));
        }
        else if (action == "ban") {
            ArkApi::GetApiUtils().BanPlayer(player,
                *FString(reason.c_str()), 0); // 0 = permanent
        }
    }

private:
    static std::string apiKey;
    static std::string apiUrl;
};
```

**Development Effort:** ⏱️ **4-5 weeks**
- Week 1-2: Learn ARKAPI framework
- Week 3: Core plugin + HTTP integration
- Week 4: Testing + tribe context awareness
- Week 5: Polish + documentation

---

## 6. 🛠️ Backend API (Unchanged!)

The beauty of this multi-game approach is that **the backend doesn't change**. Every game plugin uses the same API:

```http
POST /v1/moderate HTTP/1.1
Host: api.wardian.gg
Authorization: Bearer wdn_xxxxx
Content-Type: application/json

{
  "message": "ur trash kid get rekt",
  "player": {
    "uuid": "76561198012345678",
    "name": "ToxicPlayer123"
  },
  "timestamp": "2025-11-02T12:34:56Z"
}
```

```json
Response:
{
  "blocked": true,
  "final_action": "warn",
  "ai_category": "toxicity",
  "ai_severity": 6,
  "ai_confidence": 0.89,
  "ai_reasoning": "Toxic language and unsportsmanlike conduct"
}
```

---

## 📊 Complexity Comparison

| Game | Language | Lines of Code | API Maturity | Difficulty |
|------|----------|--------------|--------------|-----------|
| **Rust** | C# | ~300 | ⭐⭐⭐⭐⭐ | 🟢 Easy |
| **GMod** | Lua | ~200 | ⭐⭐⭐⭐⭐ | 🟢 Easy |
| **FiveM** | JS | ~250 | ⭐⭐⭐⭐ | 🟡 Medium |
| **Discord** | JS | ~150 | ⭐⭐⭐⭐⭐ | 🟢 Easy |
| **ARK** | C++ | ~500 | ⭐⭐⭐ | 🔴 Hard |

---

## 🚀 Recommended Development Order

1. **Rust** - Easiest expansion, highest ROI
2. **GMod** - Very easy, large market
3. **Discord** - Maximum reach
4. **FiveM** - Premium market
5. **ARK** - Complex but worthwhile

---

## 📦 Distribution Strategy

### Rust (Oxide/uMod)
- Upload to uMod.org plugin repository
- Partner with Rust hosting providers (Rusticated, RustHosting)

### GMod
- Steam Workshop for easy installation
- Partner with GMod hosting providers (NFO, Xenon)

### FiveM
- FiveM forums release thread
- cfx.re community showcase
- Partner with QBCore/ESX developers

### Discord
- Submit to top.gg, discord.bots.gg
- Create landing page: discord.wardian.gg
- Partner with Discord server list sites

---

## 💡 Next Steps

1. **Choose First Expansion**: Rust recommended
2. **Build MVP Plugin**: 2-week sprint
3. **Beta Test**: Recruit 10 servers
4. **Launch**: Marketing + support
5. **Iterate**: Add game-specific features
6. **Repeat**: Next game every 6-8 weeks

---

**Questions? Let's discuss which game to tackle first!** 🎮

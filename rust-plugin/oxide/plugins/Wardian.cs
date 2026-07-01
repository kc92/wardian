using Newtonsoft.Json;
using Oxide.Core;
using Oxide.Core.Libraries.Covalence;
using Oxide.Core.Plugins;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEngine;

namespace Oxide.Plugins
{
    [Info("Wardian", "Wardian AI", "1.0.0")]
    [Description("AI-powered chat moderation for Rust servers")]
    public class Wardian : RustPlugin
    {
        #region Configuration

        private Configuration config;

        public class Configuration
        {
            [JsonProperty("API Key")]
            public string ApiKey { get; set; } = "your_api_key_here";

            [JsonProperty("API URL")]
            public string ApiUrl { get; set; } = "https://api.wardian.gg/v1/moderate";

            [JsonProperty("Server ID")]
            public string ServerId { get; set; } = "rust-server-1";

            [JsonProperty("Enable Moderation")]
            public bool EnableModeration { get; set; } = true;

            [JsonProperty("Log All Messages")]
            public bool LogAllMessages { get; set; } = false;

            [JsonProperty("Auto-Execute Actions")]
            public bool AutoExecute { get; set; } = true;

            [JsonProperty("Mute Duration (seconds)")]
            public int MuteDuration { get; set; } = 300;

            [JsonProperty("Kick Reason")]
            public string KickReason { get; set; } = "Kicked by AI Moderator";

            [JsonProperty("Ban Reason")]
            public string BanReason { get; set; } = "Banned by AI Moderator";
        }

        protected override void LoadConfig()
        {
            base.LoadConfig();
            try
            {
                config = Config.ReadObject<Configuration>();
                if (config == null)
                {
                    throw new JsonException();
                }
            }
            catch
            {
                PrintWarning("Configuration file is invalid. Loading default configuration.");
                LoadDefaultConfig();
            }
        }

        protected override void LoadDefaultConfig()
        {
            config = new Configuration();
        }

        protected override void SaveConfig()
        {
            Config.WriteObject(config);
        }

        #endregion

        #region Oxide Hooks

        private void Init()
        {
            if (string.IsNullOrEmpty(config.ApiKey) || config.ApiKey == "your_api_key_here")
            {
                PrintWarning("===========================================");
                PrintWarning("WARDIAN: API Key not configured!");
                PrintWarning("Please set your API key in oxide/config/Wardian.json");
                PrintWarning("Get your API key at: https://dashboard.wardian.gg");
                PrintWarning("===========================================");
            }
            else
            {
                PrintWarning("Wardian AI Moderation loaded successfully.");
            }
        }

        private void OnPlayerChat(BasePlayer player, string message, Chat.ChatChannel channel)
        {
            if (!config.EnableModeration) return;
            if (string.IsNullOrEmpty(config.ApiKey) || config.ApiKey == "your_api_key_here") return;

            // Don't moderate global or team chat if you want to limit scope
            if (channel != Chat.ChatChannel.Global && channel != Chat.ChatChannel.Server)
            {
                return;
            }

            // Log message if enabled
            if (config.LogAllMessages)
            {
                Puts($"[{player.UserIDString}] {player.displayName}: {message}");
            }

            // Call Wardian API
            ModerateMessage(player, message, channel.ToString());
        }

        #endregion

        #region API Integration

        private void ModerateMessage(BasePlayer player, string message, string channel)
        {
            var payload = new Dictionary<string, object>
            {
                { "message", message },
                { "player", new Dictionary<string, object>
                    {
                        { "uuid", player.UserIDString },
                        { "name", player.displayName },
                        { "ip", player.net.connection.ipaddress }
                    }
                },
                { "server_id", config.ServerId },
                { "context", new Dictionary<string, object>
                    {
                        { "channel", channel },
                        { "game", "rust" },
                        { "timestamp", DateTimeOffset.UtcNow.ToUnixTimeSeconds() }
                    }
                }
            };

            string jsonPayload = JsonConvert.SerializeObject(payload);

            var headers = new Dictionary<string, string>
            {
                { "Content-Type", "application/json" },
                { "Authorization", $"Bearer {config.ApiKey}" }
            };

            webrequest.Enqueue(
                config.ApiUrl,
                jsonPayload,
                (code, response) => HandleApiResponse(player, message, code, response),
                this,
                RequestMethod.POST,
                headers
            );
        }

        private void HandleApiResponse(BasePlayer player, string message, int code, string response)
        {
            if (player == null) return; // Player disconnected

            if (code == 402)
            {
                // Usage limit exceeded
                try
                {
                    var errorData = JsonConvert.DeserializeObject<Dictionary<string, object>>(response);
                    if (errorData.ContainsKey("detail"))
                    {
                        var detail = JsonConvert.DeserializeObject<Dictionary<string, object>>(errorData["detail"].ToString());
                        string errorMessage = detail.ContainsKey("message") ? detail["message"].ToString() : "Monthly usage limit exceeded";

                        PrintWarning("===========================================");
                        PrintWarning("WARDIAN: USAGE LIMIT EXCEEDED");
                        PrintWarning(errorMessage);
                        PrintWarning("Please upgrade your plan at: https://dashboard.wardian.gg/subscription");
                        PrintWarning("===========================================");
                    }
                }
                catch (Exception ex)
                {
                    PrintError($"Usage limit exceeded (error parsing details): {ex.Message}");
                }
                return;
            }

            if (code != 200)
            {
                PrintError($"Wardian API request failed with status code {code}: {response}");
                return;
            }

            try
            {
                var apiResponse = JsonConvert.DeserializeObject<ApiResponse>(response);

                // Log the moderation result
                string actionStr = apiResponse.Action ?? "none";
                if (apiResponse.Flagged)
                {
                    Puts($"[FLAGGED] {player.displayName}: {message} | Action: {actionStr} | Severity: {apiResponse.Severity} | Reason: {apiResponse.Reason}");
                }

                // Execute action if auto-execute is enabled
                if (config.AutoExecute && apiResponse.Flagged)
                {
                    ExecuteAction(player, apiResponse);
                }
            }
            catch (Exception ex)
            {
                PrintError($"Error parsing Wardian API response: {ex.Message}");
            }
        }

        private void ExecuteAction(BasePlayer player, ApiResponse response)
        {
            string action = response.Action?.ToLower() ?? "none";

            switch (action)
            {
                case "warn":
                    WarnPlayer(player, response.Reason);
                    break;

                case "mute":
                    MutePlayer(player, response.Reason);
                    break;

                case "kick":
                    KickPlayer(player, response.Reason);
                    break;

                case "ban":
                    BanPlayer(player, response.Reason);
                    break;

                case "delete":
                    // Message already not sent to chat in Rust
                    Puts($"Message deleted from {player.displayName}");
                    break;

                default:
                    // No action or unknown action
                    break;
            }
        }

        #endregion

        #region Moderation Actions

        private void WarnPlayer(BasePlayer player, string reason)
        {
            string message = $"⚠️ Warning: {reason}";
            player.ChatMessage(message);

            // Broadcast to admins
            foreach (var admin in BasePlayer.activePlayerList.Where(p => p.IsAdmin))
            {
                admin.ChatMessage($"[Wardian] Warned {player.displayName}: {reason}");
            }
        }

        private void MutePlayer(BasePlayer player, string reason)
        {
            // Rust doesn't have built-in mute, so we track it ourselves
            permission.GrantUserPermission(player.UserIDString, "wardian.muted", this);

            player.ChatMessage($"🔇 You have been muted for {config.MuteDuration} seconds. Reason: {reason}");

            // Broadcast to admins
            foreach (var admin in BasePlayer.activePlayerList.Where(p => p.IsAdmin))
            {
                admin.ChatMessage($"[Wardian] Muted {player.displayName} for {config.MuteDuration}s: {reason}");
            }

            // Schedule unmute
            timer.Once(config.MuteDuration, () =>
            {
                if (player != null && player.IsConnected)
                {
                    permission.RevokeUserPermission(player.UserIDString, "wardian.muted");
                    player.ChatMessage("🔊 You have been unmuted.");
                }
            });
        }

        private void KickPlayer(BasePlayer player, string reason)
        {
            string kickMsg = $"{config.KickReason}: {reason}";

            // Broadcast to admins before kicking
            foreach (var admin in BasePlayer.activePlayerList.Where(p => p.IsAdmin))
            {
                admin.ChatMessage($"[Wardian] Kicked {player.displayName}: {reason}");
            }

            player.Kick(kickMsg);
        }

        private void BanPlayer(BasePlayer player, string reason)
        {
            string banMsg = $"{config.BanReason}: {reason}";

            // Broadcast to admins before banning
            foreach (var admin in BasePlayer.activePlayerList.Where(p => p.IsAdmin))
            {
                admin.ChatMessage($"[Wardian] Banned {player.displayName}: {reason}");
            }

            ServerUsers.Set(
                player.userID,
                ServerUsers.UserGroup.Banned,
                player.displayName,
                banMsg
            );

            player.Kick(banMsg);
        }

        #endregion

        #region Helper Classes

        private class ApiResponse
        {
            [JsonProperty("flagged")]
            public bool Flagged { get; set; }

            [JsonProperty("action")]
            public string Action { get; set; }

            [JsonProperty("reason")]
            public string Reason { get; set; }

            [JsonProperty("severity")]
            public string Severity { get; set; }

            [JsonProperty("categories")]
            public List<string> Categories { get; set; }

            [JsonProperty("confidence")]
            public double Confidence { get; set; }
        }

        #endregion

        #region Chat Command (Admin Only)

        [ChatCommand("wardian")]
        private void WardianCommand(BasePlayer player, string command, string[] args)
        {
            if (!player.IsAdmin)
            {
                player.ChatMessage("You do not have permission to use this command.");
                return;
            }

            if (args.Length == 0)
            {
                player.ChatMessage("=== Wardian AI Moderation ===");
                player.ChatMessage($"Status: {(config.EnableModeration ? "Enabled" : "Disabled")}");
                player.ChatMessage($"Auto-Execute: {(config.AutoExecute ? "Enabled" : "Disabled")}");
                player.ChatMessage($"Server ID: {config.ServerId}");
                player.ChatMessage("Commands:");
                player.ChatMessage("/wardian status - Show status");
                player.ChatMessage("/wardian toggle - Toggle moderation");
                player.ChatMessage("/wardian reload - Reload config");
                return;
            }

            switch (args[0].ToLower())
            {
                case "status":
                    player.ChatMessage($"Moderation: {(config.EnableModeration ? "ON" : "OFF")}");
                    player.ChatMessage($"Auto-Execute: {(config.AutoExecute ? "ON" : "OFF")}");
                    player.ChatMessage($"API Key: {(string.IsNullOrEmpty(config.ApiKey) || config.ApiKey == "your_api_key_here" ? "NOT SET" : "Configured")}");
                    break;

                case "toggle":
                    config.EnableModeration = !config.EnableModeration;
                    SaveConfig();
                    player.ChatMessage($"Wardian moderation {(config.EnableModeration ? "enabled" : "disabled")}.");
                    break;

                case "reload":
                    LoadConfig();
                    player.ChatMessage("Wardian configuration reloaded.");
                    break;

                default:
                    player.ChatMessage($"Unknown command: {args[0]}");
                    break;
            }
        }

        #endregion
    }
}

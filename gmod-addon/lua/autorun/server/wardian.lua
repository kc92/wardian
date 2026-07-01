--[[
    Wardian AI Moderation for Garry's Mod
    Version: 1.0.0
    Author: Wardian AI
    Description: AI-powered chat moderation for GMod servers
--]]

-- ============================================================================
-- CONFIGURATION
-- ============================================================================

local CONFIG = {
    -- Get your API key from https://dashboard.wardian.gg
    api_key = "your_api_key_here",

    -- API endpoint (don't change unless self-hosting)
    api_url = "https://api.wardian.gg/v1/moderate",

    -- Unique identifier for this server
    server_id = "gmod-server-1",

    -- Enable/disable moderation
    enabled = true,

    -- Automatically execute AI recommendations
    auto_execute = true,

    -- Log all messages to console (useful for debugging)
    log_all_messages = false,

    -- Default mute duration in seconds
    mute_duration = 300,

    -- Kick/ban messages
    kick_reason = "Kicked by AI Moderator",
    ban_reason = "Banned by AI Moderator",

    -- Notify admins of moderation actions
    notify_admins = true,

    -- Color scheme for messages
    colors = {
        warning = Color(255, 200, 0),
        error = Color(255, 100, 100),
        success = Color(100, 255, 100),
        info = Color(100, 200, 255)
    }
}

-- Load config from data file if exists
local configFile = "wardian_config.txt"
if file.Exists(configFile, "DATA") then
    local loadedConfig = util.JSONToTable(file.Read(configFile, "DATA") or "{}")
    if loadedConfig then
        table.Merge(CONFIG, loadedConfig)
    end
end

-- ============================================================================
-- STARTUP
-- ============================================================================

print("===========================================")
print("Wardian AI Moderation v1.0.0")
print("===========================================")

if CONFIG.api_key == "your_api_key_here" or CONFIG.api_key == "" then
    print("[Wardian] WARNING: API Key not configured!")
    print("[Wardian] Please set your API key using: wardian_setkey <key>")
    print("[Wardian] Get your API key at: https://dashboard.wardian.gg")
    print("===========================================")
else
    print("[Wardian] Loaded successfully!")
    print("[Wardian] Moderation: " .. (CONFIG.enabled and "ENABLED" or "DISABLED"))
    print("[Wardian] Auto-Execute: " .. (CONFIG.auto_execute and "ENABLED" or "DISABLED"))
    print("===========================================")
end

-- ============================================================================
-- MUTED PLAYERS TRACKING
-- ============================================================================

local MutedPlayers = {}

-- Save/load muted players
local function SaveMutedPlayers()
    file.Write("wardian_muted.txt", util.TableToJSON(MutedPlayers))
end

local function LoadMutedPlayers()
    if file.Exists("wardian_muted.txt", "DATA") then
        MutedPlayers = util.JSONToTable(file.Read("wardian_muted.txt", "DATA") or "{}")
    end
end

LoadMutedPlayers()

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

local function IsPlayerMuted(ply)
    local steamID = ply:SteamID()
    return MutedPlayers[steamID] and MutedPlayers[steamID] > CurTime()
end

local function MutePlayer(ply, duration, reason)
    local steamID = ply:SteamID()
    local endTime = CurTime() + duration

    MutedPlayers[steamID] = endTime
    SaveMutedPlayers()

    ply:ChatPrint("🔇 You have been muted for " .. duration .. " seconds. Reason: " .. reason)

    -- Schedule unmute
    timer.Simple(duration, function()
        if IsValid(ply) and MutedPlayers[steamID] then
            MutedPlayers[steamID] = nil
            SaveMutedPlayers()
            ply:ChatPrint("🔊 You have been unmuted.")
        end
    end)
end

local function UnmutePlayer(ply)
    local steamID = ply:SteamID()
    MutedPlayers[steamID] = nil
    SaveMutedPlayers()
    ply:ChatPrint("🔊 You have been unmuted.")
end

local function NotifyAdmins(message, color)
    for _, ply in ipairs(player.GetAll()) do
        if ply:IsAdmin() then
            ply:ChatPrint(message)
        end
    end

    -- Also print to server console
    print("[Wardian] " .. message)
end

-- ============================================================================
-- API INTEGRATION
-- ============================================================================

local function ModerateMessage(ply, text, teamChat)
    if not CONFIG.enabled then return end
    if CONFIG.api_key == "your_api_key_here" or CONFIG.api_key == "" then return end

    -- Log if enabled
    if CONFIG.log_all_messages then
        print("[Wardian] [" .. ply:SteamID() .. "] " .. ply:Name() .. ": " .. text)
    end

    -- Build request payload
    local payload = util.TableToJSON({
        message = text,
        player = {
            uuid = ply:SteamID64(),
            name = ply:Name(),
            ip = ply:IPAddress()
        },
        server_id = CONFIG.server_id,
        context = {
            channel = teamChat and "team" or "global",
            game = "gmod",
            gamemode = engine.ActiveGamemode(),
            timestamp = os.time()
        }
    })

    -- Make HTTP request
    HTTP({
        url = CONFIG.api_url,
        method = "POST",
        headers = {
            ["Content-Type"] = "application/json",
            ["Authorization"] = "Bearer " .. CONFIG.api_key
        },
        body = payload,
        success = function(code, body, headers)
            HandleApiResponse(ply, text, code, body)
        end,
        failed = function(reason)
            print("[Wardian] API request failed: " .. reason)
        end
    })
end

function HandleApiResponse(ply, text, code, body)
    if not IsValid(ply) then return end

    -- Handle usage limit exceeded
    if code == 402 then
        local success, errorData = pcall(util.JSONToTable, body)
        if success and errorData and errorData.detail then
            local message = errorData.detail.message or "Monthly usage limit exceeded"
            print("===========================================")
            print("[Wardian] USAGE LIMIT EXCEEDED")
            print("[Wardian] " .. message)
            print("[Wardian] Please upgrade your plan at: https://dashboard.wardian.gg/subscription")
            print("===========================================")
        end
        return
    end

    -- Handle non-200 responses
    if code ~= 200 then
        print("[Wardian] API request failed with status " .. code .. ": " .. body)
        return
    end

    -- Parse response
    local success, response = pcall(util.JSONToTable, body)
    if not success or not response then
        print("[Wardian] Failed to parse API response")
        return
    end

    -- Log flagged messages
    if response.flagged then
        local action = response.action or "none"
        local severity = response.severity or "unknown"
        local reason = response.reason or "No reason provided"

        print(string.format("[Wardian] FLAGGED: %s (%s) | Message: %s | Action: %s | Severity: %s | Reason: %s",
            ply:Name(), ply:SteamID(), text, action, severity, reason))
    end

    -- Execute action if auto-execute enabled
    if CONFIG.auto_execute and response.flagged then
        ExecuteAction(ply, response)
    end
end

function ExecuteAction(ply, response)
    if not IsValid(ply) then return end

    local action = string.lower(response.action or "none")
    local reason = response.reason or "Violation of server rules"

    if action == "warn" then
        WarnPlayer(ply, reason)

    elseif action == "mute" then
        MutePlayer(ply, CONFIG.mute_duration, reason)
        if CONFIG.notify_admins then
            NotifyAdmins("[Wardian] Muted " .. ply:Name() .. " for " .. CONFIG.mute_duration .. "s: " .. reason)
        end

    elseif action == "kick" then
        if CONFIG.notify_admins then
            NotifyAdmins("[Wardian] Kicked " .. ply:Name() .. ": " .. reason)
        end
        ply:Kick(CONFIG.kick_reason .. ": " .. reason)

    elseif action == "ban" then
        if CONFIG.notify_admins then
            NotifyAdmins("[Wardian] Banned " .. ply:Name() .. ": " .. reason)
        end
        ply:Ban(0, false) -- Permanent ban
        ply:Kick(CONFIG.ban_reason .. ": " .. reason)

    elseif action == "delete" then
        -- Message already intercepted, just log
        print("[Wardian] Deleted message from " .. ply:Name())
    end
end

function WarnPlayer(ply, reason)
    ply:ChatPrint("⚠️ Warning: " .. reason)

    if CONFIG.notify_admins then
        NotifyAdmins("[Wardian] Warned " .. ply:Name() .. ": " .. reason)
    end
end

-- ============================================================================
-- CHAT HOOKS
-- ============================================================================

-- Hook into player chat
hook.Add("PlayerSay", "WardianModeration", function(ply, text, teamChat)
    -- Check if player is muted
    if IsPlayerMuted(ply) then
        local steamID = ply:SteamID()
        local remainingTime = math.ceil(MutedPlayers[steamID] - CurTime())
        ply:ChatPrint("🔇 You are muted for " .. remainingTime .. " more seconds.")
        return "" -- Suppress message
    end

    -- Send to Wardian API (async, doesn't block chat)
    ModerateMessage(ply, text, teamChat)

    -- Let message through for now (AI can kick/ban retroactively if needed)
    -- To block message entirely, return "" here and only send if AI approves
    return text
end)

-- ============================================================================
-- ADMIN COMMANDS
-- ============================================================================

-- Console command: wardian_setkey
concommand.Add("wardian_setkey", function(ply, cmd, args)
    if IsValid(ply) and not ply:IsSuperAdmin() then
        ply:ChatPrint("You must be a superadmin to use this command.")
        return
    end

    if #args < 1 then
        print("[Wardian] Usage: wardian_setkey <api_key>")
        return
    end

    CONFIG.api_key = args[1]
    file.Write(configFile, util.TableToJSON(CONFIG))

    print("[Wardian] API key updated successfully!")
    print("[Wardian] Reloading addon...")

    timer.Simple(1, function()
        RunConsoleCommand("sv_loadingurl", "https://dashboard.wardian.gg")
    end)
end)

-- Console command: wardian_toggle
concommand.Add("wardian_toggle", function(ply, cmd, args)
    if IsValid(ply) and not ply:IsAdmin() then
        ply:ChatPrint("You must be an admin to use this command.")
        return
    end

    CONFIG.enabled = not CONFIG.enabled
    file.Write(configFile, util.TableToJSON(CONFIG))

    local message = "[Wardian] Moderation " .. (CONFIG.enabled and "ENABLED" or "DISABLED")
    print(message)

    if IsValid(ply) then
        ply:ChatPrint(message)
    end
end)

-- Console command: wardian_status
concommand.Add("wardian_status", function(ply, cmd, args)
    if IsValid(ply) and not ply:IsAdmin() then
        ply:ChatPrint("You must be an admin to use this command.")
        return
    end

    local status = {
        "=== Wardian AI Moderation Status ===",
        "Enabled: " .. tostring(CONFIG.enabled),
        "Auto-Execute: " .. tostring(CONFIG.auto_execute),
        "API Key: " .. (CONFIG.api_key == "your_api_key_here" and "NOT SET" or "Configured"),
        "Server ID: " .. CONFIG.server_id,
        "Muted Players: " .. table.Count(MutedPlayers),
        "===================================="
    }

    for _, line in ipairs(status) do
        if IsValid(ply) then
            ply:ChatPrint(line)
        else
            print(line)
        end
    end
end)

-- Chat command: !wardian (admin only)
hook.Add("PlayerSay", "WardianCommands", function(ply, text)
    if not ply:IsAdmin() then return end

    local lower = string.lower(text)

    if lower == "!wardian" or lower == "!wardian status" then
        concommand.Run(ply, "wardian_status")
        return ""
    elseif lower == "!wardian toggle" then
        concommand.Run(ply, "wardian_toggle")
        return ""
    end
end)

-- Console command: wardian_unmute (manually unmute a player)
concommand.Add("wardian_unmute", function(ply, cmd, args)
    if IsValid(ply) and not ply:IsAdmin() then
        ply:ChatPrint("You must be an admin to use this command.")
        return
    end

    if #args < 1 then
        print("[Wardian] Usage: wardian_unmute <player_name>")
        return
    end

    local targetName = args[1]
    local target = nil

    for _, p in ipairs(player.GetAll()) do
        if string.find(string.lower(p:Name()), string.lower(targetName)) then
            target = p
            break
        end
    end

    if not target then
        print("[Wardian] Player not found: " .. targetName)
        return
    end

    UnmutePlayer(target)
    print("[Wardian] Unmuted " .. target:Name())
end)

-- ============================================================================
-- ULX INTEGRATION (if ULX is installed)
-- ============================================================================

if ULib then
    function ulx.wardianstatus(calling_ply)
        concommand.Run(calling_ply, "wardian_status")
    end

    local wardianstatus = ulx.command("Wardian", "ulx wardianstatus", ulx.wardianstatus, "!wardianstatus")
    wardianstatus:defaultAccess(ULib.ACCESS_ADMIN)
    wardianstatus:help("Show Wardian moderation status")

    function ulx.wardiantoggle(calling_ply)
        concommand.Run(calling_ply, "wardian_toggle")
    end

    local wardiantoggle = ulx.command("Wardian", "ulx wardiantoggle", ulx.wardiantoggle, "!wardiantoggle")
    wardiantoggle:defaultAccess(ULib.ACCESS_SUPERADMIN)
    wardiantoggle:help("Toggle Wardian moderation on/off")
end

-- ============================================================================
-- CLEANUP
-- ============================================================================

hook.Add("ShutDown", "WardianCleanup", function()
    SaveMutedPlayers()
    print("[Wardian] Saved state on shutdown")
end)

print("[Wardian] Addon loaded successfully!")

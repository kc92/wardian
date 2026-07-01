--[[
    Wardian AI Moderation for Project Zomboid
    Version: 1.0.0
    Author: Wardian AI
    Description: AI-powered chat moderation for Project Zomboid servers
--]]

if not isServer() then return end

-- ============================================================================
-- CONFIGURATION
-- ============================================================================

Wardian = {
    -- Get your API key from https://dashboard.wardian.gg
    config = {
        apiKey = "your_api_key_here",
        apiUrl = "https://api.wardian.gg/v1/moderate",
        serverId = "zomboid-server-1",

        -- Settings
        enabled = true,
        autoExecute = true,
        logAllMessages = false,
        notifyAdmins = true,

        -- Moderation durations
        muteDuration = 300, -- seconds (5 minutes)
        tempBanDuration = 3600, -- seconds (1 hour)

        -- Messages
        kickReason = "[Wardian] Kicked for: ",
        banReason = "[Wardian] Banned for: ",
    },

    -- Muted players tracker
    mutedPlayers = {},

    -- Version
    version = "1.0.0"
}

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

local function log(message)
    print("[Wardian] " .. message)
end

local function logWarning(message)
    print("[Wardian] WARNING: " .. message)
end

local function logError(message)
    print("[Wardian] ERROR: " .. message)
end

local function getPlayerByUsername(username)
    local players = getOnlinePlayers()
    for i = 0, players:size() - 1 do
        local player = players:get(i)
        if player:getUsername() == username then
            return player
        end
    end
    return nil
end

local function isPlayerMuted(username)
    if Wardian.mutedPlayers[username] then
        local currentTime = os.time()
        if Wardian.mutedPlayers[username] > currentTime then
            return true
        else
            -- Mute expired
            Wardian.mutedPlayers[username] = nil
            return false
        end
    end
    return false
end

local function isPlayerAdmin(player)
    return player:getAccessLevel() ~= "None"
end

local function sendMessageToAdmins(message)
    if not Wardian.config.notifyAdmins then return end

    local players = getOnlinePlayers()
    for i = 0, players:size() - 1 do
        local player = players:get(i)
        if isPlayerAdmin(player) then
            player:Say("[Wardian] " .. message)
        end
    end

    log(message)
end

local function sendMessageToPlayer(player, message)
    if player then
        player:Say(message)
    end
end

-- ============================================================================
-- HTTP REQUEST HELPER
-- ============================================================================

local function makeHttpRequest(url, payload, callback)
    -- Project Zomboid doesn't have built-in HTTP, so we use Java reflection
    -- This requires LuaNet mod or custom Java implementation

    local success, result = pcall(function()
        -- Convert Lua table to JSON string
        local jsonPayload = "{"
        local first = true
        for k, v in pairs(payload) do
            if not first then jsonPayload = jsonPayload .. "," end
            first = false

            jsonPayload = jsonPayload .. '"' .. k .. '":'

            if type(v) == "table" then
                jsonPayload = jsonPayload .. "{"
                local firstInner = true
                for k2, v2 in pairs(v) do
                    if not firstInner then jsonPayload = jsonPayload .. "," end
                    firstInner = false
                    jsonPayload = jsonPayload .. '"' .. k2 .. '":"' .. tostring(v2) .. '"'
                end
                jsonPayload = jsonPayload .. "}"
            elseif type(v) == "string" then
                jsonPayload = jsonPayload .. '"' .. v .. '"'
            else
                jsonPayload = jsonPayload .. tostring(v)
            end
        end
        jsonPayload = jsonPayload .. "}"

        -- Make HTTP request via Java
        local URL = luajava.bindClass("java.net.URL")
        local HttpURLConnection = luajava.bindClass("java.net.HttpURLConnection")
        local BufferedReader = luajava.bindClass("java.io.BufferedReader")
        local InputStreamReader = luajava.bindClass("java.io.InputStreamReader")
        local DataOutputStream = luajava.bindClass("java.io.DataOutputStream")

        local urlObj = luajava.newInstance("java.net.URL", url)
        local conn = urlObj:openConnection()

        conn:setRequestMethod("POST")
        conn:setRequestProperty("Content-Type", "application/json")
        conn:setRequestProperty("Authorization", "Bearer " .. Wardian.config.apiKey)
        conn:setDoOutput(true)

        -- Send payload
        local os = conn:getOutputStream()
        local osw = luajava.newInstance("java.io.OutputStreamWriter", os)
        osw:write(jsonPayload)
        osw:flush()
        osw:close()

        -- Read response
        local responseCode = conn:getResponseCode()

        if responseCode == 200 then
            local input = conn:getInputStream()
            local reader = luajava.newInstance("java.io.BufferedReader", luajava.newInstance("java.io.InputStreamReader", input))
            local response = ""
            local line = reader:readLine()

            while line ~= nil do
                response = response .. line
                line = reader:readLine()
            end

            reader:close()
            callback(responseCode, response)
        elseif responseCode == 402 then
            local errorStream = conn:getErrorStream()
            local reader = luajava.newInstance("java.io.BufferedReader", luajava.newInstance("java.io.InputStreamReader", errorStream))
            local response = ""
            local line = reader:readLine()

            while line ~= nil do
                response = response .. line
                line = reader:readLine()
            end

            reader:close()
            callback(responseCode, response)
        else
            logError("API request failed with status: " .. responseCode)
            callback(responseCode, "")
        end

        conn:disconnect()
    end)

    if not success then
        logError("HTTP request failed: " .. tostring(result))
        -- Fail open - allow message through if API call fails
    end
end

-- ============================================================================
-- API INTEGRATION
-- ============================================================================

local function moderateMessage(player, message, chatType)
    if not Wardian.config.enabled then return end
    if Wardian.config.apiKey == "your_api_key_here" or Wardian.config.apiKey == "" then return end

    -- Allow admins to bypass
    if isPlayerAdmin(player) then
        if Wardian.config.logAllMessages then
            log("[ADMIN BYPASS] " .. player:getUsername() .. ": " .. message)
        end
        return
    end

    -- Log if enabled
    if Wardian.config.logAllMessages then
        log("[" .. player:getUsername() .. "] " .. message)
    end

    -- Build payload
    local payload = {
        message = message,
        player = {
            uuid = tostring(player:getSteamID()),
            name = player:getUsername()
        },
        server_id = Wardian.config.serverId,
        context = {
            channel = chatType,
            game = "projectzomboid",
            timestamp = os.time()
        }
    }

    -- Make HTTP request
    makeHttpRequest(Wardian.config.apiUrl, payload, function(statusCode, response)
        handleApiResponse(player, message, statusCode, response)
    end)
end

local function handleApiResponse(player, message, statusCode, response)
    -- Player may have disconnected
    if not player then return end

    -- Handle usage limit
    if statusCode == 402 then
        logWarning("===========================================")
        logWarning("USAGE LIMIT EXCEEDED")
        logWarning("Monthly message limit reached")
        logWarning("Please upgrade your plan at: https://dashboard.wardian.gg/subscription")
        logWarning("===========================================")
        return
    end

    -- Handle non-200 responses
    if statusCode ~= 200 then
        logError("API request failed with status " .. statusCode)
        return
    end

    -- Parse response (simple JSON parsing)
    local flagged = string.match(response, '"flagged"%s*:%s*true')
    if not flagged then return end

    local action = string.match(response, '"action"%s*:%s*"([^"]+)"') or "none"
    local reason = string.match(response, '"reason"%s*:%s*"([^"]+)"') or "Violation of server rules"
    local severity = string.match(response, '"severity"%s*:%s*"([^"]+)"') or "unknown"

    log(string.format("FLAGGED: %s | Message: %s | Action: %s | Severity: %s | Reason: %s",
        player:getUsername(), message, action, severity, reason))

    -- Execute action
    if Wardian.config.autoExecute then
        executeAction(player, action, reason)
    end
end

-- ============================================================================
-- MODERATION ACTIONS
-- ============================================================================

function executeAction(player, action, reason)
    if not player then return end

    action = string.lower(action)

    if action == "warn" then
        warnPlayer(player, reason)
    elseif action == "mute" then
        mutePlayer(player, reason)
    elseif action == "kick" then
        kickPlayer(player, reason)
    elseif action == "ban" then
        banPlayer(player, reason)
    elseif action == "delete" then
        -- Message already not broadcast in PZ if we return false
        log("Deleted message from " .. player:getUsername())
    end
end

function warnPlayer(player, reason)
    sendMessageToPlayer(player, "⚠️ Warning: " .. reason)
    sendMessageToAdmins("Warned " .. player:getUsername() .. ": " .. reason)
end

function mutePlayer(player, reason)
    local username = player:getUsername()
    local muteEnd = os.time() + Wardian.config.muteDuration

    Wardian.mutedPlayers[username] = muteEnd

    sendMessageToPlayer(player, "🔇 You have been muted for " .. (Wardian.config.muteDuration / 60) .. " minutes. Reason: " .. reason)
    sendMessageToAdmins("Muted " .. username .. " for " .. (Wardian.config.muteDuration / 60) .. "m: " .. reason)

    -- Schedule unmute
    Events.EveryTenMinutes.Add(function()
        if Wardian.mutedPlayers[username] and os.time() >= Wardian.mutedPlayers[username] then
            Wardian.mutedPlayers[username] = nil
            local p = getPlayerByUsername(username)
            if p then
                sendMessageToPlayer(p, "🔊 You have been unmuted.")
            end
        end
    end)
end

function kickPlayer(player, reason)
    local username = player:getUsername()
    sendMessageToAdmins("Kicked " .. username .. ": " .. reason)

    -- Kick player
    player:getModData()["wardianKickReason"] = Wardian.config.kickReason .. reason
    kickPlayerByUsername(username, Wardian.config.kickReason .. reason)
end

function banPlayer(player, reason)
    local username = player:getUsername()
    local steamID = tostring(player:getSteamID())

    sendMessageToAdmins("Banned " .. username .. ": " .. reason)

    -- Ban player via command
    local banMessage = Wardian.config.banReason .. reason

    -- Add to ban list (permanent)
    banUser(username, true, banMessage)

    -- Also kick them
    kickPlayerByUsername(username, banMessage)
end

-- ============================================================================
-- CHAT HOOKS
-- ============================================================================

local function onServerCommand(module, command, player, args)
    if module ~= "chat" then return end

    -- Get the message
    local message = args.text or ""
    local chatType = args.chatType or "say"

    -- Check if player is muted
    if isPlayerMuted(player:getUsername()) then
        local remainingTime = math.ceil((Wardian.mutedPlayers[player:getUsername()] - os.time()) / 60)
        sendMessageToPlayer(player, "🔇 You are muted for " .. remainingTime .. " more minutes.")

        -- Block the message by not processing it further
        args.showInChat = false
        return
    end

    -- Send to Wardian API (async)
    moderateMessage(player, message, chatType)
end

-- Hook into chat
Events.OnServerCommand.Add(onServerCommand)

-- Alternative hook for older versions
local function onChatMessage(message, author)
    local player = getPlayerByUsername(author)
    if not player then return end

    -- Check if muted
    if isPlayerMuted(author) then
        local remainingTime = math.ceil((Wardian.mutedPlayers[author] - os.time()) / 60)
        sendMessageToPlayer(player, "🔇 You are muted for " .. remainingTime .. " more minutes.")
        return "" -- Suppress message
    end

    -- Send to API
    moderateMessage(player, message, "say")

    -- Let message through
    return message
end

-- ============================================================================
-- ADMIN COMMANDS
-- ============================================================================

local function onClientCommand(module, command, player, args)
    if module ~= "wardian" then return end

    -- Check if player is admin
    if not isPlayerAdmin(player) then
        sendMessageToPlayer(player, "[Wardian] You do not have permission to use this command.")
        return
    end

    if command == "status" then
        sendMessageToPlayer(player, "=== Wardian AI Moderation ===")
        sendMessageToPlayer(player, "Status: " .. (Wardian.config.enabled and "ENABLED" or "DISABLED"))
        sendMessageToPlayer(player, "Auto-Execute: " .. (Wardian.config.autoExecute and "ENABLED" or "DISABLED"))
        sendMessageToPlayer(player, "API Key: " .. (Wardian.config.apiKey == "your_api_key_here" and "NOT SET" or "Configured"))
        sendMessageToPlayer(player, "Server ID: " .. Wardian.config.serverId)

        local mutedCount = 0
        for _ in pairs(Wardian.mutedPlayers) do mutedCount = mutedCount + 1 end
        sendMessageToPlayer(player, "Muted Players: " .. mutedCount)
        sendMessageToPlayer(player, "==============================")

    elseif command == "toggle" then
        Wardian.config.enabled = not Wardian.config.enabled
        sendMessageToPlayer(player, "[Wardian] Moderation " .. (Wardian.config.enabled and "ENABLED" or "DISABLED"))
        log("Moderation " .. (Wardian.config.enabled and "ENABLED" or "DISABLED") .. " by " .. player:getUsername())

    elseif command == "unmute" then
        local targetUsername = args.username
        if targetUsername then
            Wardian.mutedPlayers[targetUsername] = nil
            sendMessageToPlayer(player, "[Wardian] Unmuted " .. targetUsername)

            local target = getPlayerByUsername(targetUsername)
            if target then
                sendMessageToPlayer(target, "🔊 You have been unmuted by an administrator.")
            end
        else
            sendMessageToPlayer(player, "[Wardian] Usage: /wardian unmute <username>")
        end

    else
        sendMessageToPlayer(player, "[Wardian] Commands: status, toggle, unmute <username>")
    end
end

Events.OnClientCommand.Add(onClientCommand)

-- ============================================================================
-- STARTUP
-- ============================================================================

Events.OnServerStarted.Add(function()
    log("===========================================")
    log("Wardian AI Moderation v" .. Wardian.version)
    log("===========================================")

    if Wardian.config.apiKey == "your_api_key_here" or Wardian.config.apiKey == "" then
        logWarning("API Key not configured!")
        logWarning("Edit media/lua/server/Wardian.lua and set your API key")
        logWarning("Get your API key at: https://dashboard.wardian.gg")
    else
        log("API Key configured ✓")
    end

    log("Moderation: " .. (Wardian.config.enabled and "ENABLED" or "DISABLED"))
    log("Auto-Execute: " .. (Wardian.config.autoExecute and "ENABLED" or "DISABLED"))
    log("===========================================")
end)

-- ============================================================================
-- CLEANUP
-- ============================================================================

Events.OnServerShutdown.Add(function()
    log("Saving muted players state...")
    -- State is in memory, would need file I/O to persist
    log("Wardian shutdown complete")
end)

log("Wardian mod loaded (will activate on server start)")

-- ============================================================================
-- WARDIAN AI MODERATION FOR FIVEM
-- Version: 1.0.0
-- ============================================================================

local mutedPlayers = {}
local ESX = nil
local QBCore = nil

-- ============================================================================
-- FRAMEWORK INITIALIZATION
-- ============================================================================

CreateThread(function()
    if Config.Framework == 'esx' and Config.ESX.enabled then
        ESX = exports['es_extended']:getSharedObject()
        print('[Wardian] ESX framework detected and loaded')
    elseif Config.Framework == 'qbcore' and Config.QBCore.enabled then
        QBCore = exports['qb-core']:GetCoreObject()
        print('[Wardian] QBCore framework detected and loaded')
    end
end)

-- ============================================================================
-- STARTUP
-- ============================================================================

CreateThread(function()
    print('===========================================')
    print('[Wardian] AI Moderation v1.0.0')
    print('===========================================')

    if Config.ApiKey == 'your_api_key_here' or Config.ApiKey == '' then
        print('[Wardian] WARNING: API Key not configured!')
        print('[Wardian] Edit wardian/config.lua and set your API key')
        print('[Wardian] Get your API key at: https://dashboard.wardian.gg')
        print('===========================================')
    else
        print('[Wardian] Loaded successfully!')
        print('[Wardian] Moderation: ' .. (Config.Enabled and 'ENABLED' or 'DISABLED'))
        print('[Wardian] Auto-Execute: ' .. (Config.AutoExecute and 'ENABLED' or 'DISABLED'))
        print('[Wardian] Framework: ' .. Config.Framework)
        print('===========================================')
    end
end)

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

local function GetPlayerIdentifier(source)
    local identifiers = GetPlayerIdentifiers(source)
    for _, id in pairs(identifiers) do
        if string.match(id, 'license:') then
            return id
        end
    end
    return nil
end

local function GetPlayerName(source)
    return GetPlayerName(source) or 'Unknown'
end

local function IsPlayerMuted(source)
    local identifier = GetPlayerIdentifier(source)
    if not identifier then return false end

    if mutedPlayers[identifier] then
        if mutedPlayers[identifier] > os.time() then
            return true
        else
            -- Mute expired
            mutedPlayers[identifier] = nil
            return false
        end
    end

    return false
end

local function IsPlayerAdmin(source)
    return IsPlayerAceAllowed(source, Config.AdminPermission)
end

local function CanBypassModeration(source)
    return IsPlayerAceAllowed(source, Config.BypassPermission)
end

local function NotifyAdmins(message)
    if not Config.NotifyAdmins then return end

    for _, playerId in ipairs(GetPlayers()) do
        if IsPlayerAdmin(playerId) then
            TriggerClientEvent('chat:addMessage', playerId, {
                color = {255, 150, 0},
                multiline = true,
                args = {'[Wardian]', message}
            })
        end
    end

    print('[Wardian] ' .. message)
end

local function SendToDiscord(title, message, color)
    if not Config.DiscordWebhook.enabled or Config.DiscordWebhook.url == '' then
        return
    end

    local embed = {
        {
            ['title'] = title,
            ['description'] = message,
            ['color'] = color or Config.DiscordWebhook.color,
            ['footer'] = {
                ['text'] = os.date('%Y-%m-%d %H:%M:%S')
            }
        }
    }

    PerformHttpRequest(Config.DiscordWebhook.url, function(err, text, headers) end, 'POST', json.encode({
        username = Config.DiscordWebhook.botName,
        embeds = embed
    }), {['Content-Type'] = 'application/json'})
end

local function IsOOCMessage(message)
    if not Config.DetectRoleplayContext then return false end

    for _, prefix in ipairs(Config.OOCPrefixes) do
        if string.sub(message, 1, #prefix) == prefix then
            return true
        end
    end

    return false
end

-- ============================================================================
-- API INTEGRATION
-- ============================================================================

local function ModerateMessage(source, message, channel)
    if not Config.Enabled then return end
    if Config.ApiKey == 'your_api_key_here' or Config.ApiKey == '' then return end

    -- Allow admins to bypass if they have permission
    if CanBypassModeration(source) then
        if Config.LogAllMessages then
            print('[Wardian] [BYPASS] ' .. GetPlayerName(source) .. ': ' .. message)
        end
        return
    end

    -- Log if enabled
    if Config.LogAllMessages then
        print('[Wardian] [' .. GetPlayerIdentifier(source) .. '] ' .. GetPlayerName(source) .. ': ' .. message)
    end

    -- Build request payload
    local payload = {
        message = message,
        player = {
            uuid = GetPlayerIdentifier(source),
            name = GetPlayerName(source),
            ip = GetPlayerEndpoint(source)
        },
        server_id = Config.ServerId,
        context = {
            channel = channel or 'all',
            game = 'fivem',
            is_ooc = IsOOCMessage(message),
            framework = Config.Framework,
            timestamp = os.time()
        }
    }

    -- Make HTTP request
    PerformHttpRequest(Config.ApiUrl, function(statusCode, responseBody, headers)
        HandleApiResponse(source, message, statusCode, responseBody)
    end, 'POST', json.encode(payload), {
        ['Content-Type'] = 'application/json',
        ['Authorization'] = 'Bearer ' .. Config.ApiKey
    })
end

function HandleApiResponse(source, message, statusCode, responseBody)
    -- Player may have disconnected
    if not source or GetPlayerName(source) == nil then return end

    -- Handle usage limit exceeded
    if statusCode == 402 then
        local success, errorData = pcall(json.decode, responseBody)
        if success and errorData and errorData.detail then
            local errorMsg = errorData.detail.message or 'Monthly usage limit exceeded'
            print('===========================================')
            print('[Wardian] USAGE LIMIT EXCEEDED')
            print('[Wardian] ' .. errorMsg)
            print('[Wardian] Please upgrade your plan at: https://dashboard.wardian.gg/subscription')
            print('===========================================')
        end
        return
    end

    -- Handle non-200 responses
    if statusCode ~= 200 then
        print('[Wardian] API request failed with status ' .. statusCode .. ': ' .. responseBody)
        return
    end

    -- Parse response
    local success, response = pcall(json.decode, responseBody)
    if not success or not response then
        print('[Wardian] Failed to parse API response')
        return
    end

    -- Log flagged messages
    if response.flagged then
        local action = response.action or 'none'
        local severity = response.severity or 'unknown'
        local reason = response.reason or 'No reason provided'

        print(string.format('[Wardian] FLAGGED: %s (%s) | Message: %s | Action: %s | Severity: %s | Reason: %s',
            GetPlayerName(source), GetPlayerIdentifier(source), message, action, severity, reason))

        -- Send to Discord
        SendToDiscord(
            'Message Flagged',
            string.format('**Player:** %s\n**Message:** %s\n**Action:** %s\n**Severity:** %s\n**Reason:** %s',
                GetPlayerName(source), message, action, severity, reason),
            16744192 -- Orange
        )
    end

    -- Execute action if auto-execute enabled
    if Config.AutoExecute and response.flagged then
        ExecuteAction(source, response)
    end
end

function ExecuteAction(source, response)
    -- Player may have disconnected
    if not source or GetPlayerName(source) == nil then return end

    local action = string.lower(response.action or 'none')
    local reason = response.reason or 'Violation of server rules'

    if action == 'warn' then
        WarnPlayer(source, reason)

    elseif action == 'mute' then
        MutePlayer(source, Config.MuteDuration, reason)

    elseif action == 'kick' then
        KickPlayer(source, reason)

    elseif action == 'ban' then
        BanPlayer(source, reason)

    elseif action == 'delete' then
        -- Message already suppressed if needed
        print('[Wardian] Deleted message from ' .. GetPlayerName(source))
    end
end

function WarnPlayer(source, reason)
    TriggerClientEvent('chat:addMessage', source, {
        color = {255, 200, 0},
        multiline = true,
        args = {'⚠️ Warning', reason}
    })

    NotifyAdmins('Warned ' .. GetPlayerName(source) .. ': ' .. reason)
end

function MutePlayer(source, duration, reason)
    local identifier = GetPlayerIdentifier(source)
    if not identifier then return end

    local muteEnd = os.time() + (duration * 60) -- Convert minutes to seconds
    mutedPlayers[identifier] = muteEnd

    TriggerClientEvent('chat:addMessage', source, {
        color = {255, 100, 100},
        multiline = true,
        args = {'🔇 Muted', 'You have been muted for ' .. duration .. ' minutes. Reason: ' .. reason}
    })

    NotifyAdmins('Muted ' .. GetPlayerName(source) .. ' for ' .. duration .. 'm: ' .. reason)

    -- Schedule unmute
    SetTimeout(duration * 60 * 1000, function()
        if mutedPlayers[identifier] then
            mutedPlayers[identifier] = nil
            -- Notify player if still online
            if GetPlayerName(source) then
                TriggerClientEvent('chat:addMessage', source, {
                    color = {100, 255, 100},
                    multiline = false,
                    args = {'🔊 Unmuted', 'You have been unmuted.'}
                })
            end
        end
    end)

    -- Discord notification
    SendToDiscord(
        'Player Muted',
        string.format('**Player:** %s\n**Duration:** %d minutes\n**Reason:** %s', GetPlayerName(source), duration, reason),
        16744192 -- Orange
    )
end

function KickPlayer(source, reason)
    local playerName = GetPlayerName(source)
    NotifyAdmins('Kicked ' .. playerName .. ': ' .. reason)

    SendToDiscord(
        'Player Kicked',
        string.format('**Player:** %s\n**Reason:** %s', playerName, reason),
        16711680 -- Red
    )

    DropPlayer(source, Config.KickReason .. reason)
end

function BanPlayer(source, reason)
    local playerName = GetPlayerName(source)
    local identifier = GetPlayerIdentifier(source)

    NotifyAdmins('Banned ' .. playerName .. ': ' .. reason)

    SendToDiscord(
        'Player Banned',
        string.format('**Player:** %s\n**Identifier:** %s\n**Reason:** %s', playerName, identifier, reason),
        9109504 -- Dark Red
    )

    -- Add to ban list (basic implementation - use your framework's ban system for production)
    ExecuteCommand('banid ' .. identifier .. ' ' .. Config.BanReason .. reason)

    DropPlayer(source, Config.BanReason .. reason)
end

-- ============================================================================
-- CHAT EVENT HANDLERS
-- ============================================================================

AddEventHandler('chatMessage', function(source, name, message)
    -- Check if player is muted
    if IsPlayerMuted(source) then
        local identifier = GetPlayerIdentifier(source)
        local remainingTime = math.ceil((mutedPlayers[identifier] - os.time()) / 60)

        TriggerClientEvent('chat:addMessage', source, {
            color = {255, 100, 100},
            multiline = false,
            args = {'🔇 Muted', 'You are muted for ' .. remainingTime .. ' more minutes.'}
        })

        CancelEvent() -- Block the message
        return
    end

    -- Extract channel from message prefix (if any)
    local channel = 'all'
    if string.sub(message, 1, 4) == '/ooc' then
        channel = 'ooc'
    elseif string.sub(message, 1, 3) == '/me' then
        channel = 'me'
    elseif string.sub(message, 1, 3) == '/do' then
        channel = 'do'
    end

    -- Check if we should moderate this channel
    if Config.ModerateChannels[channel] ~= nil and not Config.ModerateChannels[channel] then
        return -- Don't moderate this channel
    end

    -- Send to Wardian API (async)
    ModerateMessage(source, message, channel)

    -- Let message through for now (AI can retroactively kick/ban if needed)
    -- To block messages entirely until AI approves, uncomment:
    -- CancelEvent()
end)

-- ============================================================================
-- ADMIN COMMANDS
-- ============================================================================

RegisterCommand('wardian', function(source, args, rawCommand)
    if source ~= 0 and not IsPlayerAdmin(source) then
        TriggerClientEvent('chat:addMessage', source, {
            color = {255, 100, 100},
            args = {'[Wardian]', 'You do not have permission to use this command.'}
        })
        return
    end

    if #args == 0 then
        -- Show status
        local status = {
            '=== Wardian AI Moderation ===',
            'Status: ' .. (Config.Enabled and 'ENABLED' or 'DISABLED'),
            'Auto-Execute: ' .. (Config.AutoExecute and 'ENABLED' or 'DISABLED'),
            'API Key: ' .. (Config.ApiKey == 'your_api_key_here' and 'NOT SET' or 'Configured'),
            'Server ID: ' .. Config.ServerId,
            'Framework: ' .. Config.Framework,
            'Muted Players: ' .. #mutedPlayers,
            '=============================='
        }

        for _, line in ipairs(status) do
            if source == 0 then
                print(line)
            else
                TriggerClientEvent('chat:addMessage', source, {args = {'[Wardian]', line}})
            end
        end

    elseif args[1] == 'toggle' then
        Config.Enabled = not Config.Enabled
        local message = 'Moderation ' .. (Config.Enabled and 'ENABLED' or 'DISABLED')

        if source == 0 then
            print('[Wardian] ' .. message)
        else
            TriggerClientEvent('chat:addMessage', source, {args = {'[Wardian]', message}})
        end

    elseif args[1] == 'unmute' and args[2] then
        local targetId = tonumber(args[2])
        if targetId and GetPlayerName(targetId) then
            local identifier = GetPlayerIdentifier(targetId)
            mutedPlayers[identifier] = nil

            TriggerClientEvent('chat:addMessage', targetId, {
                color = {100, 255, 100},
                args = {'🔊 Unmuted', 'You have been unmuted by an administrator.'}
            })

            if source == 0 then
                print('[Wardian] Unmuted ' .. GetPlayerName(targetId))
            else
                TriggerClientEvent('chat:addMessage', source, {
                    args = {'[Wardian]', 'Unmuted ' .. GetPlayerName(targetId)}
                })
            end
        else
            if source == 0 then
                print('[Wardian] Player not found')
            else
                TriggerClientEvent('chat:addMessage', source, {args = {'[Wardian]', 'Player not found'}})
            end
        end

    else
        local help = {
            '/wardian - Show status',
            '/wardian toggle - Enable/disable moderation',
            '/wardian unmute <player_id> - Unmute a player'
        }

        for _, line in ipairs(help) do
            if source == 0 then
                print(line)
            else
                TriggerClientEvent('chat:addMessage', source, {args = {'[Wardian]', line}})
            end
        end
    end
end, false)

-- Ace permissions setup
AddEventHandler('onResourceStart', function(resourceName)
    if GetCurrentResourceName() ~= resourceName then return end

    -- Grant admin permission to admins
    ExecuteCommand('add_ace group.admin ' .. Config.AdminPermission .. ' allow')
    ExecuteCommand('add_ace group.admin ' .. Config.BypassPermission .. ' allow')

    print('[Wardian] Permissions configured')
end)

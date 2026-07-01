Config = {}

-- ============================================================================
-- WARDIAN CONFIGURATION
-- ============================================================================

-- Get your API key from https://dashboard.wardian.gg
Config.ApiKey = 'your_api_key_here'

-- API endpoint (don't change unless self-hosting)
Config.ApiUrl = 'https://api.wardian.gg/v1/moderate'

-- Unique identifier for this server
Config.ServerId = 'fivem-server-1'

-- Enable/disable moderation
Config.Enabled = true

-- Automatically execute AI recommendations
Config.AutoExecute = true

-- Log all messages to console (debugging)
Config.LogAllMessages = false

-- Notify admins of moderation actions
Config.NotifyAdmins = true

-- ============================================================================
-- MODERATION SETTINGS
-- ============================================================================

-- Default mute duration in minutes
Config.MuteDuration = 5

-- Kick reason prefix
Config.KickReason = '[Wardian] Kicked for: '

-- Ban duration in hours (0 = permanent)
Config.BanDuration = 0

-- Ban reason prefix
Config.BanReason = '[Wardian] Banned for: '

-- ============================================================================
-- FRAMEWORK INTEGRATION
-- ============================================================================

-- Which framework you're using (options: 'esx', 'qbcore', 'standalone')
Config.Framework = 'standalone'

-- ESX settings (if using ESX)
Config.ESX = {
    enabled = false,
    sharedObject = 'esx:getSharedObject'
}

-- QBCore settings (if using QBCore)
Config.QBCore = {
    enabled = false,
    sharedObject = 'qb-core'
}

-- ============================================================================
-- ROLEPLAY CONTEXT
-- ============================================================================

-- Detect in-character vs out-of-character chat
Config.DetectRoleplayContext = true

-- OOC prefixes that indicate out-of-character chat
Config.OOCPrefixes = {
    '/ooc',
    '//',
    '((',
    'OOC:',
}

-- ============================================================================
-- PERMISSIONS
-- ============================================================================

-- Ace permission for admin commands
Config.AdminPermission = 'wardian.admin'

-- Ace permission to bypass moderation (for staff)
Config.BypassPermission = 'wardian.bypass'

-- ============================================================================
-- CHAT CHANNELS TO MODERATE
-- ============================================================================

Config.ModerateChannels = {
    ['all'] = true,      -- Global/all chat
    ['ooc'] = true,      -- Out-of-character
    ['me'] = false,      -- Roleplay actions (/me)
    ['do'] = false,      -- Roleplay descriptions (/do)
    ['ad'] = false,      -- Advertisements
    ['news'] = false,    -- News/announcements
}

-- ============================================================================
-- DISCORD WEBHOOK (OPTIONAL)
-- ============================================================================

Config.DiscordWebhook = {
    enabled = false,
    url = '',
    botName = 'Wardian Moderation',
    color = 16744192, -- Orange
}

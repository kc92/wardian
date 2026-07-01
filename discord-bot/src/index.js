/**
 * Wardian Discord Bot
 * AI-powered moderation for Discord servers
 */

require('dotenv').config();
const { Client, GatewayIntentBits, EmbedBuilder, PermissionFlagsBits, ActivityType } = require('discord.js');
const axios = require('axios');

// ============================================================================
// CONFIGURATION
// ============================================================================

const config = {
    discord: {
        token: process.env.DISCORD_TOKEN,
        clientId: process.env.DISCORD_CLIENT_ID,
    },
    wardian: {
        apiKey: process.env.WARDIAN_API_KEY || 'your_api_key_here',
        apiUrl: process.env.WARDIAN_API_URL || 'https://api.wardian.gg/v1/moderate',
        serverId: process.env.WARDIAN_SERVER_ID || 'discord-server-1',
    },
    moderation: {
        autoExecute: process.env.AUTO_EXECUTE === 'true' || true,
        logAllMessages: process.env.LOG_ALL_MESSAGES === 'true' || false,
        notifyAdmins: process.env.NOTIFY_ADMINS === 'true' || true,
        muteDuration: parseInt(process.env.MUTE_DURATION) || 300, // seconds
        muteRoleName: process.env.MUTE_ROLE_NAME || 'Muted',
    },
    dashboardUrl: process.env.DASHBOARD_URL || 'https://dashboard.wardian.gg',
};

// ============================================================================
// DISCORD CLIENT
// ============================================================================

const client = new Client({
    intents: [
        GatewayIntentBits.Guilds,
        GatewayIntentBits.GuildMessages,
        GatewayIntentBits.MessageContent,
        GatewayIntentBits.GuildMembers,
        GatewayIntentBits.GuildModeration,
    ],
});

// ============================================================================
// STARTUP
// ============================================================================

client.once('ready', () => {
    console.log('===========================================');
    console.log(`Wardian Discord Bot v1.0.0`);
    console.log('===========================================');
    console.log(`Logged in as: ${client.user.tag}`);
    console.log(`Serving ${client.guilds.cache.size} servers`);

    if (config.wardian.apiKey === 'your_api_key_here' || !config.wardian.apiKey) {
        console.warn('[Wardian] WARNING: API Key not configured!');
        console.warn('[Wardian] Set WARDIAN_API_KEY in .env file');
        console.warn('[Wardian] Get your API key at: https://dashboard.wardian.gg');
    } else {
        console.log('[Wardian] API Key configured ✓');
    }

    console.log('[Wardian] Auto-Execute:', config.moderation.autoExecute);
    console.log('===========================================');

    // Set bot presence
    client.user.setPresence({
        activities: [{ name: 'for toxic messages', type: ActivityType.Watching }],
        status: 'online',
    });
});

// ============================================================================
// MESSAGE HANDLER
// ============================================================================

client.on('messageCreate', async (message) => {
    // Ignore bot messages
    if (message.author.bot) return;

    // Ignore DMs
    if (!message.guild) return;

    // Skip if API key not configured
    if (config.wardian.apiKey === 'your_api_key_here' || !config.wardian.apiKey) {
        return;
    }

    // Allow admins to bypass moderation (optional)
    if (message.member.permissions.has(PermissionFlagsBits.Administrator)) {
        if (config.moderation.logAllMessages) {
            console.log(`[ADMIN BYPASS] ${message.author.tag}: ${message.content}`);
        }
        return;
    }

    // Log if enabled
    if (config.moderation.logAllMessages) {
        console.log(`[${message.author.tag}] ${message.content}`);
    }

    // Send to Wardian API
    try {
        await moderateMessage(message);
    } catch (error) {
        console.error('[Wardian] Error moderating message:', error.message);
    }
});

// ============================================================================
// API INTEGRATION
// ============================================================================

async function moderateMessage(message) {
    const payload = {
        message: message.content,
        player: {
            uuid: message.author.id,
            name: message.author.tag,
            // Discord doesn't expose IP
        },
        server_id: config.wardian.serverId,
        context: {
            channel: message.channel.name,
            channel_id: message.channel.id,
            guild: message.guild.name,
            guild_id: message.guild.id,
            game: 'discord',
            timestamp: Math.floor(Date.now() / 1000),
        },
    };

    try {
        const response = await axios.post(config.wardian.apiUrl, payload, {
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${config.wardian.apiKey}`,
            },
            timeout: 5000,
        });

        handleApiResponse(message, response.data);
    } catch (error) {
        if (error.response) {
            // API returned an error
            if (error.response.status === 402) {
                handleUsageLimitExceeded(error.response.data);
            } else {
                console.error(`[Wardian] API error ${error.response.status}:`, error.response.data);
            }
        } else if (error.request) {
            console.error('[Wardian] No response from API (timeout or network error)');
        } else {
            console.error('[Wardian] Error:', error.message);
        }
    }
}

function handleApiResponse(message, apiResponse) {
    // Log flagged messages
    if (apiResponse.flagged) {
        const action = apiResponse.action || 'none';
        const severity = apiResponse.severity || 'unknown';
        const reason = apiResponse.reason || 'No reason provided';

        console.log(`[FLAGGED] ${message.author.tag} | Message: ${message.content} | Action: ${action} | Severity: ${severity} | Reason: ${reason}`);
    }

    // Execute action if auto-execute enabled
    if (config.moderation.autoExecute && apiResponse.flagged) {
        executeAction(message, apiResponse);
    }
}

function handleUsageLimitExceeded(errorData) {
    const detail = errorData.detail || {};
    const errorMessage = detail.message || 'Monthly usage limit exceeded';

    console.log('===========================================');
    console.log('[Wardian] USAGE LIMIT EXCEEDED');
    console.log(`[Wardian] ${errorMessage}`);
    console.log(`[Wardian] Please upgrade your plan at: ${config.dashboardUrl}/subscription`);
    console.log('===========================================');
}

// ============================================================================
// MODERATION ACTIONS
// ============================================================================

async function executeAction(message, response) {
    const action = (response.action || 'none').toLowerCase();
    const reason = response.reason || 'Violation of server rules';

    try {
        switch (action) {
            case 'warn':
                await warnUser(message, reason);
                break;

            case 'mute':
                await muteUser(message, reason);
                break;

            case 'kick':
                await kickUser(message, reason);
                break;

            case 'ban':
                await banUser(message, reason);
                break;

            case 'delete':
                await deleteMessage(message, reason);
                break;

            default:
                // No action or unknown action
                break;
        }
    } catch (error) {
        console.error(`[Wardian] Error executing ${action}:`, error.message);
    }
}

async function warnUser(message, reason) {
    // Send warning DM
    try {
        await message.author.send({
            embeds: [
                new EmbedBuilder()
                    .setColor(0xFFCC00)
                    .setTitle('⚠️ Warning')
                    .setDescription(reason)
                    .setFooter({ text: 'Wardian AI Moderation' })
                    .setTimestamp(),
            ],
        });
    } catch (error) {
        // User has DMs disabled, send in channel
        const warningMsg = await message.channel.send(
            `⚠️ ${message.author}, you have been warned: ${reason}`
        );
        setTimeout(() => warningMsg.delete().catch(() => {}), 5000);
    }

    // Notify admins
    if (config.moderation.notifyAdmins) {
        await notifyModerators(message.guild, {
            title: '⚠️ User Warned',
            description: `**User:** ${message.author.tag}\n**Reason:** ${reason}\n**Message:** ${message.content}`,
            color: 0xFFCC00,
        });
    }

    console.log(`[Wardian] Warned ${message.author.tag}: ${reason}`);
}

async function muteUser(message, reason) {
    // Find or create mute role
    let muteRole = message.guild.roles.cache.find(
        (role) => role.name === config.moderation.muteRoleName
    );

    if (!muteRole) {
        // Create mute role
        muteRole = await message.guild.roles.create({
            name: config.moderation.muteRoleName,
            color: 0x808080,
            permissions: [],
            reason: 'Wardian AI Moderation - Mute Role',
        });

        // Update channel permissions to deny sending messages
        message.guild.channels.cache.forEach(async (channel) => {
            await channel.permissionOverwrites.create(muteRole, {
                SendMessages: false,
                AddReactions: false,
                Speak: false,
            });
        });
    }

    // Add mute role
    await message.member.roles.add(muteRole, `Wardian AI: ${reason}`);

    // Send notification
    try {
        await message.author.send({
            embeds: [
                new EmbedBuilder()
                    .setColor(0xFF6600)
                    .setTitle('🔇 Muted')
                    .setDescription(
                        `You have been muted for ${config.moderation.muteDuration / 60} minutes.\n**Reason:** ${reason}`
                    )
                    .setFooter({ text: 'Wardian AI Moderation' })
                    .setTimestamp(),
            ],
        });
    } catch (error) {
        // DMs disabled
    }

    // Delete the offending message
    await message.delete().catch(() => {});

    // Notify admins
    if (config.moderation.notifyAdmins) {
        await notifyModerators(message.guild, {
            title: '🔇 User Muted',
            description: `**User:** ${message.author.tag}\n**Duration:** ${config.moderation.muteDuration / 60} minutes\n**Reason:** ${reason}\n**Message:** ${message.content}`,
            color: 0xFF6600,
        });
    }

    console.log(`[Wardian] Muted ${message.author.tag} for ${config.moderation.muteDuration}s: ${reason}`);

    // Schedule unmute
    setTimeout(async () => {
        try {
            await message.member.roles.remove(muteRole, 'Wardian AI: Mute expired');
            await message.author.send('🔊 You have been unmuted.').catch(() => {});
        } catch (error) {
            console.error('[Wardian] Error unmuting user:', error.message);
        }
    }, config.moderation.muteDuration * 1000);
}

async function kickUser(message, reason) {
    // Delete message first
    await message.delete().catch(() => {});

    // Notify admins before kicking
    if (config.moderation.notifyAdmins) {
        await notifyModerators(message.guild, {
            title: '👢 User Kicked',
            description: `**User:** ${message.author.tag}\n**Reason:** ${reason}\n**Message:** ${message.content}`,
            color: 0xFF3300,
        });
    }

    // Send DM before kicking
    try {
        await message.author.send({
            embeds: [
                new EmbedBuilder()
                    .setColor(0xFF3300)
                    .setTitle('👢 Kicked')
                    .setDescription(`You have been kicked from ${message.guild.name}.\n**Reason:** ${reason}`)
                    .setFooter({ text: 'Wardian AI Moderation' })
                    .setTimestamp(),
            ],
        });
    } catch (error) {
        // DMs disabled
    }

    // Kick
    await message.member.kick(`Wardian AI: ${reason}`);

    console.log(`[Wardian] Kicked ${message.author.tag}: ${reason}`);
}

async function banUser(message, reason) {
    // Delete message first
    await message.delete().catch(() => {});

    // Notify admins before banning
    if (config.moderation.notifyAdmins) {
        await notifyModerators(message.guild, {
            title: '🔨 User Banned',
            description: `**User:** ${message.author.tag}\n**Reason:** ${reason}\n**Message:** ${message.content}`,
            color: 0x990000,
        });
    }

    // Send DM before banning
    try {
        await message.author.send({
            embeds: [
                new EmbedBuilder()
                    .setColor(0x990000)
                    .setTitle('🔨 Banned')
                    .setDescription(`You have been banned from ${message.guild.name}.\n**Reason:** ${reason}`)
                    .setFooter({ text: 'Wardian AI Moderation' })
                    .setTimestamp(),
            ],
        });
    } catch (error) {
        // DMs disabled
    }

    // Ban
    await message.member.ban({
        deleteMessageSeconds: 86400, // Delete last 24h of messages
        reason: `Wardian AI: ${reason}`,
    });

    console.log(`[Wardian] Banned ${message.author.tag}: ${reason}`);
}

async function deleteMessage(message, reason) {
    await message.delete().catch(() => {});
    console.log(`[Wardian] Deleted message from ${message.author.tag}: ${reason}`);
}

// ============================================================================
// HELPER FUNCTIONS
// ============================================================================

async function notifyModerators(guild, embedData) {
    // Find channels with "mod" or "admin" in name
    const modChannels = guild.channels.cache.filter(
        (channel) =>
            channel.isTextBased() &&
            (channel.name.includes('mod') ||
                channel.name.includes('admin') ||
                channel.name.includes('log'))
    );

    const embed = new EmbedBuilder()
        .setColor(embedData.color)
        .setTitle(embedData.title)
        .setDescription(embedData.description)
        .setFooter({ text: 'Wardian AI Moderation' })
        .setTimestamp();

    // Send to first found mod channel
    if (modChannels.size > 0) {
        const channel = modChannels.first();
        await channel.send({ embeds: [embed] }).catch(() => {});
    }
}

// ============================================================================
// ERROR HANDLING
// ============================================================================

process.on('unhandledRejection', (error) => {
    console.error('[Wardian] Unhandled promise rejection:', error);
});

client.on('error', (error) => {
    console.error('[Wardian] Discord client error:', error);
});

// ============================================================================
// LOGIN
// ============================================================================

client.login(config.discord.token).catch((error) => {
    console.error('[Wardian] Failed to login to Discord:', error.message);
    process.exit(1);
});

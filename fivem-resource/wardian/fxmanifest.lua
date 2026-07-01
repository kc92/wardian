fx_version 'cerulean'
game 'gta5'

author 'Wardian AI'
description 'AI-powered chat moderation for FiveM servers'
version '1.0.0'

server_scripts {
    'config.lua',
    'server.lua'
}

dependencies {
    -- No hard dependencies, but works great with:
    -- 'es_extended' (ESX framework)
    -- 'qb-core' (QBCore framework)
    -- 'ox_lib' (Overextended library)
}

lua54 'yes'

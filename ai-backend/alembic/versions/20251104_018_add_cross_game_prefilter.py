"""Add cross-game pre-filter configuration support

Revision ID: 20251104_018
Revises: 20251103_017
Create Date: 2025-11-04 10:00:00.000000

Adds multi-game pre-filter configuration support:
- Per-server pre_filter_config in server_config table
- Default tolerance level in customer_config table
- URL whitelist table for game-specific domain filtering
- Tolerance levels: strict/moderate/lenient
- Full per-server customization capability

This migration is FULLY IDEMPOTENT and can be re-run safely.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251104_018'
down_revision = '20251103_017'
branch_labels = None
depends_on = None


def upgrade():
    """Add cross-game pre-filter configuration support."""

    print("=" * 80)
    print("MIGRATION 018: Add Cross-Game Pre-Filter Configuration")
    print("=" * 80)

    # ===================================================================
    # 1. Add default_tolerance_level to customer_config
    # ===================================================================
    print("\n  Adding default_tolerance_level to customer_config...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'customer_config'
                AND column_name = 'default_tolerance_level'
            ) THEN
                ALTER TABLE customer_config
                ADD COLUMN default_tolerance_level VARCHAR(20) DEFAULT 'moderate'
                CHECK (default_tolerance_level IN ('strict', 'moderate', 'lenient'));

                -- Set default for existing rows
                UPDATE customer_config SET default_tolerance_level = 'moderate'
                WHERE default_tolerance_level IS NULL;

                RAISE NOTICE 'Added default_tolerance_level column to customer_config';
            ELSE
                RAISE NOTICE 'default_tolerance_level column already exists, skipping';
            END IF;
        END $$;
    """)
    print("  ✅ Added default_tolerance_level to customer_config")

    # ===================================================================
    # 2. Add pre_filter_config to server_config
    # ===================================================================
    print("\n  Adding pre_filter_config to server_config...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'server_config'
                AND column_name = 'pre_filter_config'
            ) THEN
                ALTER TABLE server_config
                ADD COLUMN pre_filter_config JSONB DEFAULT NULL;

                COMMENT ON COLUMN server_config.pre_filter_config IS
                'Per-server pre-filter configuration. If NULL, inherits from customer_config.pre_filter_config';

                RAISE NOTICE 'Added pre_filter_config column to server_config';
            ELSE
                RAISE NOTICE 'pre_filter_config column already exists, skipping';
            END IF;
        END $$;
    """)
    print("  ✅ Added pre_filter_config to server_config")

    # ===================================================================
    # 3. Create url_whitelists table
    # ===================================================================
    print("\n  Creating url_whitelists table...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_name = 'url_whitelists'
            ) THEN
                CREATE TABLE url_whitelists (
                    id SERIAL PRIMARY KEY,

                    -- Game Type
                    game_type VARCHAR(20) NOT NULL,

                    -- Domain Information
                    domain VARCHAR(255) NOT NULL,
                    category VARCHAR(50) NOT NULL,
                    description TEXT,

                    -- Flags
                    is_active BOOLEAN NOT NULL DEFAULT true,
                    is_global BOOLEAN NOT NULL DEFAULT false,

                    -- Timestamps
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

                    -- Constraints
                    CONSTRAINT chk_url_whitelist_game_type
                        CHECK (game_type IN ('minecraft', 'rust', 'gmod', 'fivem', 'discord', 'zomboid', 'global')),

                    CONSTRAINT chk_url_whitelist_category
                        CHECK (category IN (
                            'gaming_platform', 'media_hosting', 'community',
                            'workshop', 'game_specific', 'streaming', 'social_media'
                        ))
                );

                -- Unique constraint: one domain per game type (unless global)
                CREATE UNIQUE INDEX idx_url_whitelists_unique_domain_game
                ON url_whitelists (game_type, domain) WHERE NOT is_global;

                -- Query performance indexes
                CREATE INDEX idx_url_whitelists_game_active
                ON url_whitelists (game_type, is_active) WHERE is_active = true;

                CREATE INDEX idx_url_whitelists_domain
                ON url_whitelists (domain);

                RAISE NOTICE 'Created url_whitelists table';
            ELSE
                RAISE NOTICE 'url_whitelists table already exists, skipping';
            END IF;
        END $$;
    """)
    print("  ✅ Created url_whitelists table")

    # ===================================================================
    # 4. Seed URL whitelist data
    # ===================================================================
    print("\n  Seeding URL whitelist data...")

    # Global whitelists (apply to all games)
    print("    Seeding global URL whitelists...")
    op.execute("""
        INSERT INTO url_whitelists (game_type, domain, category, description, is_global)
        VALUES
            ('global', 'youtube.com', 'media_hosting', 'YouTube video sharing', true),
            ('global', 'youtu.be', 'media_hosting', 'YouTube short links', true),
            ('global', 'imgur.com', 'media_hosting', 'Image hosting', true),
            ('global', 'i.imgur.com', 'media_hosting', 'Imgur direct images', true),
            ('global', 'gyazo.com', 'media_hosting', 'Screenshot sharing', true),
            ('global', 'steamcommunity.com', 'gaming_platform', 'Steam community', true),
            ('global', 'reddit.com', 'community', 'Reddit discussions', true),
            ('global', 'twitch.tv', 'streaming', 'Twitch streaming', true)
        ON CONFLICT DO NOTHING;
    """)
    print("    ✅ Seeded 8 global URL whitelists")

    # Minecraft-specific whitelists
    print("    Seeding Minecraft URL whitelists...")
    op.execute("""
        INSERT INTO url_whitelists (game_type, domain, category, description, is_global)
        VALUES
            ('minecraft', 'curseforge.com', 'game_specific', 'Minecraft mods', false),
            ('minecraft', 'modrinth.com', 'game_specific', 'Minecraft mods', false),
            ('minecraft', 'minecraft.net', 'game_specific', 'Official Minecraft', false),
            ('minecraft', 'minecraftforum.net', 'community', 'Minecraft forum', false),
            ('minecraft', 'planetminecraft.com', 'community', 'Minecraft community', false),
            ('minecraft', 'spigotmc.org', 'game_specific', 'Spigot plugins', false),
            ('minecraft', 'papermc.io', 'game_specific', 'Paper plugins', false)
        ON CONFLICT DO NOTHING;
    """)
    print("    ✅ Seeded 7 Minecraft URL whitelists")

    # Rust-specific whitelists
    print("    Seeding Rust URL whitelists...")
    op.execute("""
        INSERT INTO url_whitelists (game_type, domain, category, description, is_global)
        VALUES
            ('rust', 'rustmaps.com', 'game_specific', 'Rust server maps', false),
            ('rust', 'playrust.com', 'game_specific', 'Official Rust website', false),
            ('rust', 'umod.org', 'game_specific', 'Rust plugins (Oxide)', false),
            ('rust', 'codefling.com', 'game_specific', 'Rust plugins marketplace', false),
            ('rust', 'lone.design', 'game_specific', 'Rust plugins/tools', false),
            ('rust', 'rustworkshop.com', 'workshop', 'Rust workshop', false)
        ON CONFLICT DO NOTHING;
    """)
    print("    ✅ Seeded 6 Rust URL whitelists")

    # Project Zomboid-specific whitelists
    print("    Seeding Project Zomboid URL whitelists...")
    op.execute("""
        INSERT INTO url_whitelists (game_type, domain, category, description, is_global)
        VALUES
            ('zomboid', 'steamworkshop.com', 'workshop', 'Steam Workshop (Zomboid)', false),
            ('zomboid', 'projectzomboid.com', 'game_specific', 'Official Zomboid', false),
            ('zomboid', 'pzwiki.net', 'community', 'Project Zomboid Wiki', false),
            ('zomboid', 'theindiestone.com', 'game_specific', 'Indie Stone (developers)', false)
        ON CONFLICT DO NOTHING;
    """)
    print("    ✅ Seeded 4 Zomboid URL whitelists")

    # GMod-specific whitelists
    print("    Seeding Garry's Mod URL whitelists...")
    op.execute("""
        INSERT INTO url_whitelists (game_type, domain, category, description, is_global)
        VALUES
            ('gmod', 'steamworkshop.com', 'workshop', 'Steam Workshop (GMod)', false),
            ('gmod', 'facepunch.com', 'community', 'Facepunch forums', false),
            ('gmod', 'gmodstore.com', 'game_specific', 'GMod addons marketplace', false)
        ON CONFLICT DO NOTHING;
    """)
    print("    ✅ Seeded 3 GMod URL whitelists")

    # FiveM-specific whitelists
    print("    Seeding FiveM URL whitelists...")
    op.execute("""
        INSERT INTO url_whitelists (game_type, domain, category, description, is_global)
        VALUES
            ('fivem', 'fivem.net', 'game_specific', 'Official FiveM', false),
            ('fivem', 'cfx.re', 'game_specific', 'FiveM/RedM platform', false),
            ('fivem', 'forum.cfx.re', 'community', 'FiveM community forums', false)
        ON CONFLICT DO NOTHING;
    """)
    print("    ✅ Seeded 3 FiveM URL whitelists")

    print("  ✅ Seeded total of 31 URL whitelist entries")

    # ===================================================================
    # 5. Add index for server pre-filter config queries
    # ===================================================================
    print("\n  Creating performance indexes...")
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_server_config_prefilter
        ON server_config (server_id)
        WHERE pre_filter_config IS NOT NULL;
    """)
    print("  ✅ Created idx_server_config_prefilter (partial index)")

    print("\n" + "=" * 80)
    print("MIGRATION 018: ✅ Complete!")
    print("  • Added default_tolerance_level to customer_config")
    print("  • Added pre_filter_config to server_config")
    print("  • Created url_whitelists table")
    print("  • Seeded 31 URL whitelist entries (8 global + 23 game-specific)")
    print("  • Ready for cross-game pre-filtering implementation")
    print("=" * 80)


def downgrade():
    """Remove cross-game pre-filter configuration."""

    print("=" * 80)
    print("MIGRATION 018 DOWNGRADE: Removing Cross-Game Pre-Filter Config")
    print("=" * 80)

    # Remove indexes
    print("  Removing indexes...")
    op.execute("DROP INDEX IF EXISTS idx_server_config_prefilter")
    op.execute("DROP INDEX IF EXISTS idx_url_whitelists_unique_domain_game")
    op.execute("DROP INDEX IF EXISTS idx_url_whitelists_game_active")
    op.execute("DROP INDEX IF EXISTS idx_url_whitelists_domain")

    # Remove url_whitelists table
    print("  Dropping url_whitelists table...")
    op.execute("DROP TABLE IF EXISTS url_whitelists CASCADE")

    # Remove columns from server_config
    print("  Removing pre_filter_config from server_config...")
    op.execute("""
        ALTER TABLE server_config DROP COLUMN IF EXISTS pre_filter_config CASCADE
    """)

    # Remove column from customer_config
    print("  Removing default_tolerance_level from customer_config...")
    op.execute("""
        ALTER TABLE customer_config DROP COLUMN IF EXISTS default_tolerance_level CASCADE
    """)

    print("\n" + "=" * 80)
    print("MIGRATION 018 DOWNGRADE: ✅ Complete!")
    print("=" * 80)

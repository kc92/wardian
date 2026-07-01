"""Add servers table for multi-game/multi-server support

Revision ID: 20251102_013
Revises: 20251102_012
Create Date: 2025-11-02 14:00:00.000000

Adds comprehensive server management for multi-game expansion:
- servers table: Manage user's game servers across 6 platforms
- server_id foreign keys: Link logs, players, and config to specific servers
- game_type enum: minecraft, rust, gmod, fivem, discord, zomboid
- server status tracking: online/offline/unknown

This enables:
- Multi-server dashboard management
- Per-server filtering in analytics/logs
- Cross-game moderation tracking
- Server-specific configuration
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20251102_013'
down_revision = '20251102_012'
branch_labels = None
depends_on = None


def upgrade():
    """Add servers table and server_id foreign keys to existing tables."""

    print("=" * 80)
    print("MIGRATION 013: Add Servers Table for Multi-Game Support")
    print("=" * 80)

    # 1. Create game_type enum (idempotent - won't fail if already exists)
    print("  Creating game_type enum...")
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE game_type AS ENUM ('minecraft', 'rust', 'gmod', 'fivem', 'discord', 'zomboid');
        EXCEPTION
            WHEN duplicate_object THEN
                RAISE NOTICE 'game_type enum already exists, skipping';
        END $$;
    """)
    game_type_enum = postgresql.ENUM(
        'minecraft', 'rust', 'gmod', 'fivem', 'discord', 'zomboid',
        name='game_type',
        create_type=False  # Don't create - we already did it above
    )
    print("  ✅ Created game_type enum")

    # 2. Create server_status enum (idempotent - won't fail if already exists)
    print("  Creating server_status enum...")
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE server_status AS ENUM ('online', 'offline', 'unknown');
        EXCEPTION
            WHEN duplicate_object THEN
                RAISE NOTICE 'server_status enum already exists, skipping';
        END $$;
    """)
    server_status_enum = postgresql.ENUM(
        'online', 'offline', 'unknown',
        name='server_status',
        create_type=False  # Don't create - we already did it above
    )
    print("  ✅ Created server_status enum")

    # 3. Create servers table (idempotent)
    print("  Creating servers table...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_name = 'servers'
            ) THEN
                CREATE TABLE servers (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    name VARCHAR(255) NOT NULL,
                    game_type game_type NOT NULL,
                    server_identifier VARCHAR(255),
                    ip_address VARCHAR(255),
                    status server_status NOT NULL DEFAULT 'unknown',
                    last_ping TIMESTAMPTZ,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );

                COMMENT ON COLUMN servers.user_id IS 'User who owns this server';
                COMMENT ON COLUMN servers.name IS 'Display name (e.g., "My PvP Server")';
                COMMENT ON COLUMN servers.game_type IS 'Which game platform';
                COMMENT ON COLUMN servers.server_identifier IS 'Optional server ID from plugin/mod';
                COMMENT ON COLUMN servers.ip_address IS 'Server IP:port for display';
                COMMENT ON COLUMN servers.status IS 'Current server status';
                COMMENT ON COLUMN servers.last_ping IS 'Last time server contacted API';
            ELSE
                RAISE NOTICE 'servers table already exists, skipping';
            END IF;
        END $$;
    """)

    # Indexes for servers table (idempotent)
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_servers_user') THEN
                CREATE INDEX idx_servers_user ON servers(user_id, game_type);
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_servers_status') THEN
                CREATE INDEX idx_servers_status ON servers(status, last_ping);
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_servers_identifier') THEN
                CREATE INDEX idx_servers_identifier ON servers(server_identifier);
            END IF;
        END $$;
    """)
    print("  ✅ Created servers table with indexes")

    # 4. Add server_fk_id to moderation_logs (idempotent)
    # Note: server_id already exists as VARCHAR from initial schema - we add server_fk_id as the FK
    print("  Adding server_fk_id to moderation_logs...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'moderation_logs' AND column_name = 'server_fk_id'
            ) THEN
                ALTER TABLE moderation_logs ADD COLUMN server_fk_id INTEGER;
                COMMENT ON COLUMN moderation_logs.server_fk_id IS 'FK to servers table (new multi-server system)';
            END IF;

            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'fk_moderation_logs_server'
            ) THEN
                ALTER TABLE moderation_logs
                ADD CONSTRAINT fk_moderation_logs_server
                FOREIGN KEY (server_fk_id) REFERENCES servers(id) ON DELETE SET NULL;
            END IF;

            IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_logs_server') THEN
                CREATE INDEX idx_logs_server ON moderation_logs(server_fk_id, created_at);
            END IF;
        END $$;
    """)
    print("  ✅ Added server_fk_id to moderation_logs")

    # 5. Add server_fk_id to player_history (idempotent)
    print("  Adding server_fk_id to player_history...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'player_history' AND column_name = 'server_fk_id'
            ) THEN
                ALTER TABLE player_history ADD COLUMN server_fk_id INTEGER;
                COMMENT ON COLUMN player_history.server_fk_id IS 'FK to servers table (new multi-server system)';
            END IF;

            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'fk_player_history_server'
            ) THEN
                ALTER TABLE player_history
                ADD CONSTRAINT fk_player_history_server
                FOREIGN KEY (server_fk_id) REFERENCES servers(id) ON DELETE CASCADE;
            END IF;

            IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_player_history_server') THEN
                CREATE INDEX idx_player_history_server ON player_history(server_fk_id, player_uuid);
            END IF;
        END $$;
    """)
    print("  ✅ Added server_fk_id to player_history")

    # 6. Add server_fk_id to manual_reviews (idempotent)
    print("  Adding server_fk_id to manual_reviews...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'manual_reviews' AND column_name = 'server_fk_id'
            ) THEN
                ALTER TABLE manual_reviews ADD COLUMN server_fk_id INTEGER;
                COMMENT ON COLUMN manual_reviews.server_fk_id IS 'FK to servers table (new multi-server system)';
            END IF;

            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'fk_manual_reviews_server'
            ) THEN
                ALTER TABLE manual_reviews
                ADD CONSTRAINT fk_manual_reviews_server
                FOREIGN KEY (server_fk_id) REFERENCES servers(id) ON DELETE SET NULL;
            END IF;

            IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_reviews_server') THEN
                CREATE INDEX idx_reviews_server ON manual_reviews(server_fk_id, status);
            END IF;
        END $$;
    """)
    print("  ✅ Added server_fk_id to manual_reviews")

    # 7. Add server_id to bans (update existing column to be FK) (idempotent)
    print("  Updating bans.server_id to link to servers table...")
    # Note: bans.server_id already exists as String(255), need to add option for FK later
    # For now, we'll keep it as String for backwards compatibility and add a new column
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'bans' AND column_name = 'server_fk_id'
            ) THEN
                ALTER TABLE bans ADD COLUMN server_fk_id INTEGER;
                COMMENT ON COLUMN bans.server_fk_id IS 'FK to servers table';
            END IF;

            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'fk_bans_server'
            ) THEN
                ALTER TABLE bans
                ADD CONSTRAINT fk_bans_server
                FOREIGN KEY (server_fk_id) REFERENCES servers(id) ON DELETE SET NULL;
            END IF;

            IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_bans_server') THEN
                CREATE INDEX idx_bans_server ON bans(server_fk_id, is_active);
            END IF;
        END $$;
    """)
    print("  ✅ Added server_fk_id to bans")

    # 8. Add per-server configuration support (idempotent)
    print("  Creating server_config table...")
    op.execute("""
        DO $$ BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_name = 'server_config'
            ) THEN
                CREATE TABLE server_config (
                    id SERIAL PRIMARY KEY,
                    server_id INTEGER NOT NULL REFERENCES servers(id) ON DELETE CASCADE,
                    automation_level VARCHAR(50),
                    confidence_threshold NUMERIC(3, 2),
                    custom_blocked_words JSONB NOT NULL DEFAULT '[]',
                    notification_settings JSONB NOT NULL DEFAULT '{}',
                    enabled_actions JSONB NOT NULL DEFAULT '{"warn": true, "mute": true, "kick": true, "ban": true}',
                    server_rules TEXT,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    CONSTRAINT uq_server_config_server_id UNIQUE (server_id)
                );

                COMMENT ON COLUMN server_config.server_id IS 'Which server this config is for';
                COMMENT ON COLUMN server_config.automation_level IS 'Override automation level';
                COMMENT ON COLUMN server_config.confidence_threshold IS 'Override confidence threshold';
                COMMENT ON COLUMN server_config.server_rules IS 'Custom rules for this server';
            ELSE
                RAISE NOTICE 'server_config table already exists, skipping';
            END IF;

            IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_server_config_server') THEN
                CREATE INDEX idx_server_config_server ON server_config(server_id);
            END IF;
        END $$;
    """)
    print("  ✅ Created server_config table")

    print("=" * 80)
    print("  Multi-game server management successfully added")
    print("  New features enabled:")
    print("    - Manage servers across 6 game platforms")
    print("    - Per-server logs, analytics, and player tracking")
    print("    - Server-specific configuration overrides")
    print("    - Server status monitoring")
    print("  Supported games: Minecraft, Rust, GMod, FiveM, Discord, Zomboid")
    print("=" * 80)


def downgrade():
    """Remove servers table and server_id foreign keys."""

    # Drop server_config table
    op.drop_index('idx_server_config_server', table_name='server_config')
    op.drop_table('server_config')

    # Remove server_id from bans
    op.drop_index('idx_bans_server', table_name='bans')
    op.drop_constraint('fk_bans_server', 'bans', type_='foreignkey')
    op.drop_column('bans', 'server_fk_id')

    # Remove server_id from manual_reviews
    op.drop_index('idx_reviews_server', table_name='manual_reviews')
    op.drop_constraint('fk_manual_reviews_server', 'manual_reviews', type_='foreignkey')
    op.drop_column('manual_reviews', 'server_id')

    # Remove server_id from player_history
    op.drop_index('idx_player_history_server', table_name='player_history')
    op.drop_constraint('fk_player_history_server', 'player_history', type_='foreignkey')
    op.drop_column('player_history', 'server_id')

    # Remove server_id from moderation_logs
    op.drop_index('idx_logs_server', table_name='moderation_logs')
    op.drop_constraint('fk_moderation_logs_server', 'moderation_logs', type_='foreignkey')
    op.drop_column('moderation_logs', 'server_id')

    # Drop servers table
    op.drop_index('idx_servers_identifier', table_name='servers')
    op.drop_index('idx_servers_status', table_name='servers')
    op.drop_index('idx_servers_user', table_name='servers')
    op.drop_table('servers')

    # Drop enums
    server_status_enum = postgresql.ENUM('online', 'offline', 'unknown', name='server_status')
    server_status_enum.drop(op.get_bind(), checkfirst=True)

    game_type_enum = postgresql.ENUM('minecraft', 'rust', 'gmod', 'fivem', 'discord', 'zomboid', name='game_type')
    game_type_enum.drop(op.get_bind(), checkfirst=True)

#!/usr/bin/env python3
"""
Production Data Seeding Script for AI Moderator

This script generates realistic moderation logs for testing and demonstration purposes.

Features:
- 100+ realistic moderation logs
- 20+ unique players
- 7 days of historical data
- Mix of actions: none (60%), warn (25%), mute (10%), kick (4%), ban (1%)
- Varied message content: clean (60%), spam (20%), toxic (15%), profanity (5%)
- Timestamps spread across 7 days
- Connects to PostgreSQL and inserts data

Usage:
    python scripts/seed_production_data.py

Environment Variables:
    DATABASE_URL: PostgreSQL connection string (defaults to local development)
    CUSTOMER_ID: Customer ID to seed data for (defaults to 1)
    NUM_LOGS: Number of logs to generate (defaults to 100)

Examples:
    # Use defaults (100 logs, customer_id=1)
    python scripts/seed_production_data.py

    # Generate 500 logs for customer 2
    DATABASE_URL="postgresql://user:pass@localhost:5432/aimod" CUSTOMER_ID=2 NUM_LOGS=500 python scripts/seed_production_data.py
"""

import os
import sys
import random
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Dict, Tuple
import uuid

# Add parent directory to path to import from src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'ai-backend'))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from src.db.models import ModerationLog, PlayerHistory

# Configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://aimod:dev_password@localhost:5432/aimod_development"
)
CUSTOMER_ID = int(os.getenv("CUSTOMER_ID", "1"))
NUM_LOGS = int(os.getenv("NUM_LOGS", "100"))

# Message templates by category
MESSAGE_TEMPLATES = {
    'clean': [
        "Hello everyone! How is your day going?",
        "Good game everyone, well played!",
        "Anyone want to team up for the next match?",
        "Thanks for the help earlier!",
        "What's the best strategy for this level?",
        "Nice work team!",
        "gg wp",
        "Looking for a guild to join",
        "When is the next event?",
        "Can someone explain this quest?",
        "That was amazing!",
        "Great teamwork everyone",
        "Does anyone have tips for beginners?",
        "I love this game!",
        "Thanks for carrying me lol",
        "Anyone online for raids tonight?",
        "Congrats on the win!",
        "What class should I play?",
        "This boss is tough, any advice?",
        "Who wants to trade items?",
    ],
    'spam': [
        "BUY CHEAP ITEMS AT GAMESHOP.COM NOW!!!",
        "CLICK HERE FOR FREE DIAMONDS http://scam.com",
        "VISIT MY CHANNEL VISIT MY CHANNEL VISIT MY CHANNEL",
        "$$$ MAKE MONEY FAST $$$",
        "Check out my YouTube!!! Subscribe!!! Like!!!",
        "GET FREE ROBUX AT FREEROBUX.SCAM",
        "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
        "FREE GIVEAWAY!!! CLICK LINK IN BIO!!!",
        "JOIN MY DISCORD SERVER discord.gg/spam",
        "100% FREE NO SCAM VISIT WEBSITE.COM",
        "SELLING ACCOUNTS CHEAP!!!",
        "ADD ME ON SNAPCHAT FOR PRIZES",
        "LIKE AND SUBSCRIBE FOR MORE CONTENT",
        "CHECK OUT MY STREAM TWITCH.TV/SPAMMER",
        "FREE FREE FREE CLICK NOW!!!",
    ],
    'toxic': [
        "You are so bad at this game, uninstall now",
        "Get out of here noob, we don't want you",
        "I hope you lose every match forever",
        "Trash player, go back to tutorial",
        "Your team is garbage",
        "Imagine being this terrible lol",
        "You suck so much it's embarrassing",
        "Worst player I've ever seen",
        "Delete your account already",
        "Stop playing, you're ruining the game",
        "You're the worst teammate ever",
        "Carried by your team, admit it",
        "How are you even ranked this high?",
        "Pathetic gameplay from you",
        "I've seen bots play better",
    ],
    'profanity': [
        "What the f*** was that?",
        "This s*** is so annoying",
        "Holy s***, that was crazy",
        "This is bulls***",
        "What the hell is wrong with you",
        "d*** that was close",
        "Are you s***ting me right now",
        "This game is f***ing broken",
        "No way, that's some bulls***",
        "Get your s*** together team",
    ],
}

# Action distribution weights
# none (60%), warn (25%), mute (10%), kick (4%), ban (1%)
ACTION_WEIGHTS = {
    'none': 60,
    'warn': 25,
    'mute': 10,
    'kick': 4,
    'ban': 1,
}

# Category to action mapping (what action is likely for each category)
CATEGORY_ACTION_MAP = {
    'clean': ['none'],
    'spam': ['none', 'warn', 'mute'],
    'toxic': ['warn', 'mute', 'kick', 'ban'],
    'profanity': ['warn', 'mute', 'kick'],
}

# Severity ranges by category
SEVERITY_RANGES = {
    'clean': (1, 2),
    'spam': (3, 6),
    'toxic': (6, 9),
    'profanity': (4, 7),
}

# Player names pool
PLAYER_NAMES = [
    "ShadowHunter", "DragonSlayer", "NightRider", "FireStorm", "IceQueen",
    "ThunderBolt", "CrimsonBlade", "GoldenEagle", "SilverWolf", "DarkKnight",
    "MysticMage", "StealthNinja", "IronFist", "PhoenixRising", "VenomStrike",
    "CrystalShard", "BloodMoon", "StarGazer", "StormBreaker", "FrostBite",
    "LunarEclipse", "SolarFlare", "CosmicRay", "QuantumLeap", "NovaStar",
    "PixelWarrior", "ByteBandit", "CodeCrusher", "DataDemon", "CyberSamurai",
]


class DataSeeder:
    """Seeds production-like data into the database."""

    def __init__(self, database_url: str, customer_id: int):
        """Initialize the seeder with database connection."""
        self.database_url = database_url
        self.customer_id = customer_id
        self.engine = create_engine(database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.players: List[Dict] = []

    def generate_players(self, count: int = 25) -> List[Dict]:
        """Generate a pool of unique players."""
        players = []
        used_names = set()

        for i in range(count):
            # Ensure unique names
            name = random.choice(PLAYER_NAMES)
            while name in used_names:
                name = random.choice(PLAYER_NAMES) + str(random.randint(1, 999))
            used_names.add(name)

            player = {
                'uuid': str(uuid.uuid4()),
                'name': name,
            }
            players.append(player)

        print(f"Generated {len(players)} unique players")
        return players

    def get_random_timestamp(self, days_ago: int = 7) -> datetime:
        """Generate a random timestamp within the last N days."""
        now = datetime.utcnow()
        start = now - timedelta(days=days_ago)
        random_seconds = random.randint(0, int((now - start).total_seconds()))
        return start + timedelta(seconds=random_seconds)

    def select_message_and_metadata(self) -> Tuple[str, str, str, int, float]:
        """
        Select a random message and determine its metadata.

        Returns:
            Tuple of (message, category, action, severity, confidence)
        """
        # Select category based on distribution
        rand = random.random()
        if rand < 0.60:
            category = 'clean'
        elif rand < 0.80:
            category = 'spam'
        elif rand < 0.95:
            category = 'toxic'
        else:
            category = 'profanity'

        # Select message from category
        message = random.choice(MESSAGE_TEMPLATES[category])

        # Determine action based on category
        possible_actions = CATEGORY_ACTION_MAP[category]
        action = random.choice(possible_actions)

        # If action is 'none', sometimes use other actions based on global weights
        if action == 'none' and random.random() < 0.15:  # 15% chance to override
            action = random.choices(
                list(ACTION_WEIGHTS.keys()),
                weights=list(ACTION_WEIGHTS.values()),
                k=1
            )[0]

        # Determine severity based on category
        min_sev, max_sev = SEVERITY_RANGES[category]
        severity = random.randint(min_sev, max_sev)

        # Adjust severity based on action
        if action == 'ban':
            severity = max(severity, 8)
        elif action == 'kick':
            severity = max(severity, 6)
        elif action == 'mute':
            severity = max(severity, 4)
        elif action == 'warn':
            severity = max(severity, 3)

        # Confidence typically higher for clear violations
        if category == 'clean':
            confidence = random.uniform(0.85, 0.99)
        elif category == 'spam':
            confidence = random.uniform(0.75, 0.95)
        elif category in ['toxic', 'profanity']:
            confidence = random.uniform(0.80, 0.98)
        else:
            confidence = random.uniform(0.70, 0.90)

        return message, category, action, severity, confidence

    def generate_moderation_logs(self, count: int) -> List[Dict]:
        """Generate moderation logs."""
        logs = []

        for i in range(count):
            player = random.choice(self.players)
            message, category, action, severity, confidence = self.select_message_and_metadata()
            timestamp = self.get_random_timestamp(days_ago=7)

            # Determine if it was filtered by pre-filter
            filtered_pre_llm = (category == 'spam' and random.random() < 0.7) or \
                               (category == 'profanity' and random.random() < 0.3)

            # Cost only if not filtered pre-LLM
            llm_cost_usd = 0.0 if filtered_pre_llm else random.uniform(0.0005, 0.0025)

            # Processing time
            if filtered_pre_llm:
                processing_time_ms = random.randint(5, 50)
            else:
                processing_time_ms = random.randint(300, 1500)

            # Reasoning
            reasoning_templates = {
                'clean': "Message appears friendly and respectful with no rule violations detected.",
                'spam': f"Detected spam characteristics: {'advertising' if 'http' in message.lower() else 'repetitive content'}.",
                'toxic': "Message contains toxic language targeting other players.",
                'profanity': "Message contains profanity that violates server rules.",
            }
            reasoning = reasoning_templates.get(category, "Message analyzed for rule violations.")

            log = {
                'customer_id': self.customer_id,
                'player_uuid': player['uuid'],
                'player_name': player['name'],
                'message': message,
                'timestamp': timestamp,
                'ai_category': category,
                'ai_severity': severity,
                'ai_confidence': round(confidence, 2),
                'ai_reasoning': reasoning,
                'recommended_action': action,
                'final_action': action,
                'filtered_pre_llm': filtered_pre_llm,
                'llm_cost_usd': Decimal(str(round(llm_cost_usd, 4))),
                'processing_time_ms': processing_time_ms,
                'manual_review_required': False,
            }

            logs.append(log)

        print(f"Generated {len(logs)} moderation logs")
        return logs

    def insert_logs(self, db: Session, logs: List[Dict]) -> None:
        """Insert moderation logs into the database."""
        for log_data in logs:
            log = ModerationLog(**log_data)
            db.add(log)

        db.commit()
        print(f"Inserted {len(logs)} logs into database")

    def update_player_history(self, db: Session) -> None:
        """Update player history based on inserted logs."""
        # Get all logs for each player
        for player in self.players:
            # Query logs for this player
            logs = db.query(ModerationLog).filter(
                ModerationLog.customer_id == self.customer_id,
                ModerationLog.player_uuid == player['uuid']
            ).all()

            if not logs:
                continue

            # Calculate statistics
            total_messages = len(logs)
            total_violations = sum(1 for log in logs if log.final_action != 'none')
            warnings_count = sum(1 for log in logs if log.final_action == 'warn')
            mutes_count = sum(1 for log in logs if log.final_action == 'mute')
            kicks_count = sum(1 for log in logs if log.final_action == 'kick')
            bans_count = sum(1 for log in logs if log.final_action == 'ban')

            # Find first and last seen
            timestamps = [log.timestamp for log in logs]
            first_seen = min(timestamps)
            last_seen = max(timestamps)

            # Check if player history exists
            player_history = db.query(PlayerHistory).filter(
                PlayerHistory.customer_id == self.customer_id,
                PlayerHistory.player_uuid == player['uuid']
            ).first()

            if player_history:
                # Update existing
                player_history.total_messages = total_messages
                player_history.total_violations = total_violations
                player_history.warnings_count = warnings_count
                player_history.mutes_count = mutes_count
                player_history.kicks_count = kicks_count
                player_history.bans_count = bans_count
                player_history.first_seen = first_seen
                player_history.last_seen = last_seen
            else:
                # Create new
                player_history = PlayerHistory(
                    customer_id=self.customer_id,
                    player_uuid=player['uuid'],
                    player_name=player['name'],
                    total_messages=total_messages,
                    total_violations=total_violations,
                    warnings_count=warnings_count,
                    mutes_count=mutes_count,
                    kicks_count=kicks_count,
                    bans_count=bans_count,
                    first_seen=first_seen,
                    last_seen=last_seen,
                )
                db.add(player_history)

        db.commit()
        print(f"Updated player history for {len(self.players)} players")

    def print_summary(self, db: Session, logs: List[Dict]) -> None:
        """Print summary statistics."""
        print("\n" + "=" * 60)
        print("DATA SEEDING SUMMARY")
        print("=" * 60)

        # Action distribution
        action_counts = {}
        for log in logs:
            action = log['final_action']
            action_counts[action] = action_counts.get(action, 0) + 1

        print(f"\nTotal Logs: {len(logs)}")
        print("\nAction Distribution:")
        for action in sorted(action_counts.keys()):
            count = action_counts[action]
            pct = (count / len(logs)) * 100
            print(f"  {action:10s}: {count:4d} ({pct:5.1f}%)")

        # Category distribution
        category_counts = {}
        for log in logs:
            category = log['ai_category']
            category_counts[category] = category_counts.get(category, 0) + 1

        print("\nCategory Distribution:")
        for category in sorted(category_counts.keys()):
            count = category_counts[category]
            pct = (count / len(logs)) * 100
            print(f"  {category:10s}: {count:4d} ({pct:5.1f}%)")

        # Pre-filter stats
        pre_filtered = sum(1 for log in logs if log['filtered_pre_llm'])
        pct_filtered = (pre_filtered / len(logs)) * 100
        print(f"\nPre-filter Stats:")
        print(f"  Filtered pre-LLM: {pre_filtered} ({pct_filtered:.1f}%)")
        print(f"  Sent to Claude:   {len(logs) - pre_filtered} ({100 - pct_filtered:.1f}%)")

        # Cost stats
        total_cost = sum(float(log['llm_cost_usd']) for log in logs)
        print(f"\nTotal LLM Cost: ${total_cost:.4f}")
        print(f"Average Cost per Message: ${total_cost / len(logs):.6f}")

        # Player stats
        player_count = len(self.players)
        print(f"\nPlayers: {player_count}")
        print(f"Average Messages per Player: {len(logs) / player_count:.1f}")

        # Time range
        timestamps = [log['timestamp'] for log in logs]
        earliest = min(timestamps)
        latest = max(timestamps)
        print(f"\nTime Range:")
        print(f"  Earliest: {earliest.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Latest:   {latest.strftime('%Y-%m-%d %H:%M:%S')}")

        print("=" * 60)

    def seed(self, num_logs: int = 100) -> None:
        """Main seeding function."""
        print(f"\n{'=' * 60}")
        print("STARTING DATA SEEDING")
        print("=" * 60)
        print(f"Database: {self.database_url.split('@')[1] if '@' in self.database_url else 'local'}")
        print(f"Customer ID: {self.customer_id}")
        print(f"Target Logs: {num_logs}")
        print("=" * 60)

        # Generate players (20-30 unique players)
        num_players = random.randint(20, 30)
        self.players = self.generate_players(count=num_players)

        # Generate logs
        logs = self.generate_moderation_logs(count=num_logs)

        # Insert into database
        with self.SessionLocal() as db:
            try:
                print("\nInserting logs into database...")
                self.insert_logs(db, logs)

                print("\nUpdating player history...")
                self.update_player_history(db)

                print("\nGenerating summary...")
                self.print_summary(db, logs)

                print("\n✓ Data seeding completed successfully!")

            except Exception as e:
                print(f"\n✗ Error during seeding: {e}")
                db.rollback()
                raise


def main():
    """Main entry point."""
    try:
        seeder = DataSeeder(DATABASE_URL, CUSTOMER_ID)
        seeder.seed(num_logs=NUM_LOGS)
    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

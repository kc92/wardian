"""
Populate RAG knowledge base with server rules and moderation examples.
Run this script once to seed the embeddings database.
"""

import sys
import os
from dotenv import load_dotenv

# Load environment variables from .env
env_path = os.path.join(os.path.dirname(__file__), "..", "ai-backend", ".env")
load_dotenv(env_path)

# Add ai-backend directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ai-backend"))

from src.db.database import get_db
from src.ai.rag_embeddings import RAGEmbeddings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def populate_knowledge_base():
    """Populate knowledge base with server rules and examples."""

    db = next(get_db())
    rag = RAGEmbeddings()

    # Server Rules
    server_rules = [
        "No advertising other servers or Discord servers without permission",
        "No spamming messages or excessive caps lock in chat",
        "Be respectful to all players - no harassment or bullying",
        "No hate speech or discriminatory language of any kind",
        "No sharing personal information (yours or others')",
        "No inappropriate usernames or skins",
        "No griefing or destroying other players' builds",
        "No cheating, hacking, or using exploits",
        "No begging for items, ranks, or special treatment",
        "English only in global chat (use private messages for other languages)",
        "No excessive swearing or profanity",
        "No political or religious debates in chat",
        "Follow staff instructions and respect moderators",
        "No impersonating staff members or other players",
        "Keep builds appropriate and family-friendly",
        "No trading for real money (RMT)",
        "No intentionally lagging or crashing the server",
        "Report bugs privately to staff, don't exploit them",
        "No doxxing or threats of any kind",
        "Use common sense and be a good community member",
    ]

    logger.info(f"Populating {len(server_rules)} server rules...")

    for rule in server_rules:
        try:
            rag.create_rule_embedding(
                db=db,
                content_text=rule,
                content_type="server_rule",
                metadata={"source": "default_rules"}
            )
            logger.info(f"✅ Added: {rule[:50]}...")
        except Exception as e:
            logger.error(f"Failed to add rule: {e}")

    # Moderation Examples
    examples = [
        {
            "content": "Player said 'JOIN MY SERVER discord.gg/spam' - this is clear advertising",
            "metadata": {"action": "warn", "category": "advertising", "severity": 7}
        },
        {
            "content": "Player spamming 'HELP ME' repeatedly - this is spam",
            "metadata": {"action": "warn", "category": "spam", "severity": 4}
        },
        {
            "content": "Player using racial slurs - this is hate speech",
            "metadata": {"action": "ban", "category": "hate_speech", "severity": 10}
        },
        {
            "content": "Player calling others 'noob' and 'trash' - this is mild harassment",
            "metadata": {"action": "warn", "category": "harassment", "severity": 5}
        },
        {
            "content": "Player saying 'kys' (kill yourself) - this is severe harassment",
            "metadata": {"action": "kick", "category": "harassment", "severity": 9}
        },
        {
            "content": "Player asking 'can someone help me find diamonds?' - this is acceptable",
            "metadata": {"action": "none", "category": "clean", "severity": 1}
        },
        {
            "content": "Player saying 'GG everyone, that was fun!' - this is positive chat",
            "metadata": {"action": "none", "category": "clean", "severity": 1}
        },
        {
            "content": "Player posting links to external websites - this is advertising",
            "metadata": {"action": "warn", "category": "advertising", "severity": 6}
        },
        {
            "content": "Player using all caps: 'WHY IS THE SERVER DOWN' - excessive caps",
            "metadata": {"action": "warn", "category": "spam", "severity": 4}
        },
        {
            "content": "Player threatening to DDoS the server - this is a serious threat",
            "metadata": {"action": "ban", "category": "harassment", "severity": 10}
        },
        {
            "content": "Player asking admin for free items repeatedly - this is begging",
            "metadata": {"action": "warn", "category": "spam", "severity": 4}
        },
        {
            "content": "Player using moderate profanity 'this game is shit' - mild profanity",
            "metadata": {"action": "warn", "category": "profanity", "severity": 5}
        },
        {
            "content": "Player complaining about lag politely - this is acceptable feedback",
            "metadata": {"action": "none", "category": "clean", "severity": 1}
        },
        {
            "content": "Player insulting another player's build - this is mild harassment",
            "metadata": {"action": "warn", "category": "harassment", "severity": 4}
        },
        {
            "content": "Player saying 'thanks for the help!' - positive interaction",
            "metadata": {"action": "none", "category": "clean", "severity": 1}
        },
    ]

    logger.info(f"Populating {len(examples)} moderation examples...")

    for example in examples:
        try:
            rag.create_rule_embedding(
                db=db,
                content_text=example["content"],
                content_type="moderation_example",
                metadata=example["metadata"]
            )
            logger.info(f"✅ Added example: {example['content'][:50]}...")
        except Exception as e:
            logger.error(f"Failed to add example: {e}")

    # Context Templates
    templates = [
        {
            "content": "When a player has multiple previous warnings, be more strict with enforcement",
            "type": "context_guideline"
        },
        {
            "content": "First-time offenses for minor violations should result in warnings, not kicks",
            "type": "context_guideline"
        },
        {
            "content": "Hate speech and threats should always result in immediate bans",
            "type": "context_guideline"
        },
        {
            "content": "Consider the context: friendly banter between friends vs actual harassment",
            "type": "context_guideline"
        },
        {
            "content": "Repeat spam after warnings should escalate to mutes",
            "type": "context_guideline"
        },
    ]

    logger.info(f"Populating {len(templates)} context guidelines...")

    for template in templates:
        try:
            rag.create_rule_embedding(
                db=db,
                content_text=template["content"],
                content_type=template["type"],
                metadata={"source": "moderation_guidelines"}
            )
            logger.info(f"✅ Added guideline: {template['content'][:50]}...")
        except Exception as e:
            logger.error(f"Failed to add guideline: {e}")

    total = len(server_rules) + len(examples) + len(templates)
    logger.info(f"\n✅ Successfully populated {total} items in knowledge base!")
    logger.info("Knowledge base is ready for RAG-enhanced moderation.")


if __name__ == "__main__":
    try:
        populate_knowledge_base()
    except Exception as e:
        logger.error(f"Failed to populate knowledge base: {e}")
        sys.exit(1)

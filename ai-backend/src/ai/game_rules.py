"""
Game-specific moderation rules and spam patterns.

Each game type has unique community behaviors and spam patterns that
require specialized detection rules.
"""

import re
from typing import List, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class GameRules:
    """Base class for game-specific moderation rules."""

    def __init__(self, game_type: str):
        self.game_type = game_type
        self.spam_patterns: List[str] = []
        self.compiled_patterns: List[re.Pattern] = []

    def compile_patterns(self):
        """Compile regex patterns for performance."""
        self.compiled_patterns = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in self.spam_patterns
        ]

    def check_game_specific_spam(self, message: str) -> Optional[Dict[str, Any]]:
        """
        Check for game-specific spam patterns.

        Args:
            message: Message to check

        Returns:
            Pre-filter decision dict if spam found, None otherwise
        """
        for compiled_pattern in self.compiled_patterns:
            if compiled_pattern.search(message):
                logger.info(f"Pre-filter ({self.game_type.upper()}): Game-specific spam detected")
                return {
                    "action": "mute",
                    "category": "spam",
                    "severity": 7,
                    "confidence": 0.93,
                    "reasoning": f"{self.game_type.capitalize()}-specific spam pattern detected",
                    "filtered_pre_llm": True,
                }
        return None


class MinecraftRules(GameRules):
    """
    Minecraft-specific moderation rules.

    Common violations:
    - Server advertising (discord.gg, IP addresses)
    - Op/admin begging
    - Cracked server mentions
    - Griefing threats
    - Duplication exploits
    """

    def __init__(self):
        super().__init__("minecraft")

        self.spam_patterns = [
            # Op/admin begging
            r"(can|could|plz|please|pls).{0,20}(op|admin|mod|staff|rank|permission)",
            r"(give|make).{0,20}(me|us).{0,20}(op|admin|mod|operator)",
            r"(/op|op me|give op)",

            # Cracked/pirated servers
            r"(cracked|pirate|premium|free).{0,20}(server|account|minecraft)",
            r"(tlauncher|team extreme|shiginima)",

            # Griefing
            r"(grief|griefing|destroyed|burned down).{0,30}(base|house|build|spawn)",
            r"(i|we|gonna).{0,20}(grief|burn|destroy|blow up|tnt)",

            # Duplication exploits
            r"(dupe|duplication|duplicating).{0,20}(glitch|bug|exploit|hack)",
            r"(infinite|unlimited).{0,20}(diamonds?|items?|blocks?)",

            # Hacking/cheating
            r"(hacks?|hacking|hack client|hacked client|x-?ray|xray|kill ?aura|fly ?hack)",
            r"(wurst|impact|future|sigma).{0,20}(client|hack)",

            # Spamming coordinates
            r"(base|spawn|coords?).{0,30}(at|is|@).{0,20}(-?\d+,?\s*-?\d+,?\s*-?\d+)",

            # Excessive /commands spam
            r"(/\w+\s*){5,}",  # 5+ commands in sequence
        ]

        self.compile_patterns()


class RustRules(GameRules):
    """
    Rust-specific moderation rules.

    Common violations:
    - Clan recruitment spam
    - Raid announcements/bragging
    - Trading spam (especially gambling sites)
    - "Offline raiding" toxicity
    - Racist "RP" clan names
    """

    def __init__(self):
        super().__init__("rust")

        self.spam_patterns = [
            # Clan recruitment spam
            r"(recruiting|looking for|need|want).{0,30}(clan|group|team|members?|players?)",
            r"(join|invite).{0,20}(our|my).{0,20}(clan|group|team|discord|zerg)",
            r"(clan|zerg|group).{0,30}(recruiting|looking for|accepting|open)",

            # Raid spam/bragging
            r"(raiding|raided|raid|just\s+raid).{0,50}(at|@|near).{0,20}([A-Z]\d+|grid|coords)",
            r"(offline|onlined|door\s*camped?).{0,30}(kid|noob|trash|loser)",

            # Trading/gambling spam
            r"(trading|selling|buying).{0,30}(skins?|items?|scrap|sulfur|guns?)",
            r"(rust\s*)?gambling.{0,20}(site|win|free|bet|casino)",
            r"(skins?|items?).{0,30}(for\s*sale|cheap|discount|giveaway)",
            r"(check|visit|go\s*to).{0,20}(my|our).{0,20}(shop|store|site)",

            # Hackusations spam
            r"(he'?s?|she'?s?|they'?re?|player).{0,20}(hacking|scripting|recoil|aimbot|esp)",
            r"(report|ban|kick).{0,20}(him|her|them|player).{0,20}(hack|script|cheat)",

            # Toxic PvP spam (excessive)
            r"(get|sit|down|ez|sit\s*kid).{0,30}(kid|noob|trash|bot|loser|sit)",
            r"(db|downed?|killed?).{0,30}(and|then).{0,30}(db|downed?|killed?).{0,30}(ez|trash)",  # Excessive bragging

            # Server wipe spam
            r"(when|wipe|wiped?|wiping).{0,30}(today|tomorrow|tonight|map|bp)",

            # Doorcamp complaints (excessive)
            r"(door|roof|bag|beach).{0,20}(camp|camping|camped|camper).{0,30}(noob|trash)",
        ]

        self.compile_patterns()


class ZomboidRules(GameRules):
    """
    Project Zomboid-specific moderation rules.

    Common violations:
    - Safehouse location spam
    - Loot hoarding complaints
    - Server wipe requests
    - Mod installation spam
    - PvP zone advertising
    """

    def __init__(self):
        super().__init__("zomboid")

        self.spam_patterns = [
            # Safehouse/base location spam
            r"(safehouse|base|stash).{0,30}(at|@|located|near).{0,30}(\d+,\s*\d+|muldraugh|west point|louisville)",
            r"(found|looted?).{0,30}(your|their|his|her).{0,30}(base|stash|safehouse|loot)",

            # Loot hoarding drama
            r"(stop|quit|hoarding|hoarder).{0,30}(all|loot|items?|food|medicine|weapons?)",
            r"(you'?re?|he'?s?|she'?s?).{0,20}(hoarding|taking|stealing).{0,20}(all|everything)",

            # Wipe requests/spam
            r"(wipe|reset|restart).{0,20}(server|map|world|please|when)",
            r"(when|why|no).{0,20}(wipe|reset|restart)",

            # Mod spam/complaints
            r"(install|add|remove|disable|enable).{0,30}(mod|workshop|this\s*mod)",
            r"(what|which).{0,20}mods?.{0,20}(are|is|does|do).{0,20}(server|this\s*server|running)",

            # PvP drama
            r"(killed?|murder|pk|pvp).{0,30}(me|us|my\s*friend).{0,30}(for\s*no\s*reason|spawn|fresh\s*spawn)",

            # Trading spam
            r"(trading|selling|buying).{0,30}(gas|food|medicine|ammo|weapons?|cigarettes?|generators?)",

            # Excessive death spam
            r"(died?|death|dead|killed?).{0,30}(again|wtf|bullshit|unfair).{0,30}(zombies?|lag|bug|glitch)",

            # Meta complaints (spammy)
            r"(server|game|zomboid).{0,30}(is|too).{0,30}(hard|easy|broken|laggy|buggy|dead)",
        ]

        self.compile_patterns()


class GmodRules(GameRules):
    """
    Garry's Mod-specific moderation rules.

    Common violations:
    - Job/role spam (DarkRP)
    - RDM/RDA accusations
    - Admin abuse complaints
    - Workshop addon spam
    """

    def __init__(self):
        super().__init__("gmod")

        self.spam_patterns = [
            # RDM/RDA spam (DarkRP)
            r"(rdm|rda|nlr|fail\s*rp|meta\s*gaming).{0,30}(report|admin|sit|warn|ban)",
            r"(he|she|they|player).{0,20}(rdm|rda).{0,20}(me|us|killed)",

            # Job spam (DarkRP)
            r"(job|class|role).{0,20}(is|too).{0,20}(op|overpowered|broken|pay2win)",
            r"(nerf|buff|fix).{0,20}(job|class|role|weapon|swep)",

            # Admin abuse
            r"(admin|mod|staff).{0,20}(abuse|abusing|corrupt|bias|unfair|bad)",
            r"(abuse|abusing).{0,20}(powers?|perms?|admin)",

            # Workshop spam
            r"(addon|workshop|install|download).{0,40}(link|please|pls|plz|need|want)",
        ]

        self.compile_patterns()


class FiveMRules(GameRules):
    """
    FiveM (GTA V RP) specific moderation rules.

    Common violations:
    - FailRP accusations
    - Powergaming/metagaming
    - OOC in IC
    - Gang recruitment
    - Economy spam
    """

    def __init__(self):
        super().__init__("fivem")

        self.spam_patterns = [
            # RP rule violations
            r"(fail\s*rp|power\s*gaming?|meta\s*gaming?|value\s*life|vdm|rdm)",
            r"(ooc|out\s*of\s*character).{0,30}(in|@|ic|rp)",

            # Gang/org recruitment
            r"(recruiting|looking\s*for|hiring).{0,30}(gang|org|mafia|cartel|family)",
            r"(join|apply).{0,20}(our|my).{0,20}(gang|org|family|crew)",

            # Economy/trading spam
            r"(selling|buying|trade|wts|wtb).{0,30}(car|vehicle|gun|drugs?|money)",

            # Server complaints
            r"(this\s*server|server).{0,30}(is|trash|dead|dying|boring|pay2win)",
        ]

        self.compile_patterns()


# Factory function
def get_game_rules(game_type: str) -> GameRules:
    """
    Get game-specific rules instance.

    Args:
        game_type: Game type (minecraft, rust, zomboid, gmod, fivem)

    Returns:
        GameRules instance for that game type
    """
    game_lower = game_type.lower()

    if game_lower == "minecraft":
        return MinecraftRules()
    elif game_lower == "rust":
        return RustRules()
    elif game_lower == "zomboid":
        return ZomboidRules()
    elif game_lower == "gmod":
        return GmodRules()
    elif game_lower == "fivem":
        return FiveMRules()
    else:
        # Return generic rules for unknown games
        logger.info(f"Unknown game type '{game_type}', using base rules")
        rules = GameRules(game_lower)
        rules.compile_patterns()
        return rules

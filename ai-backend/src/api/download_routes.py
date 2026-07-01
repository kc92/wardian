"""
Plugin Download Routes
Version: 1.0.0

Serves downloadable plugin files for different game platforms.
Currently supports Minecraft plugin JAR files.
"""

import os
import logging
from pathlib import Path
from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/downloads", tags=["Downloads"])

# Plugin storage directory (can be configured via environment)
DOWNLOADS_DIR = Path(os.getenv("DOWNLOADS_DIR", "/app/downloads"))

# Plugin version mapping
PLUGIN_VERSIONS = {
    "minecraft": {
        "version": "1.0.3",
        "filename": "wardian-plugin-1.0.3.jar",
        "latest_filename": "wardian-plugin-latest.jar"
    }
}


@router.get("/wardian-plugin-latest.jar")
async def download_minecraft_plugin_latest():
    """
    Download the latest Minecraft plugin JAR file.

    Returns the latest version of the Wardian Minecraft plugin.
    """
    return await _serve_minecraft_plugin()


@router.get("/wardian-plugin-{version}.jar")
async def download_minecraft_plugin_version(version: str):
    """
    Download a specific version of the Minecraft plugin JAR file.

    Path Parameters:
    - version: Plugin version (e.g., "1.0.3")
    """
    return await _serve_minecraft_plugin(version)


async def _serve_minecraft_plugin(version: str = None):
    """
    Internal function to serve Minecraft plugin files.

    Checks multiple locations for the JAR file:
    1. Configured downloads directory
    2. Built plugin in minecraft-plugin/target/
    """
    plugin_info = PLUGIN_VERSIONS.get("minecraft", {})

    if version:
        filename = f"wardian-plugin-{version}.jar"
    else:
        filename = plugin_info.get("latest_filename", "wardian-plugin-latest.jar")

    # Check locations in order of priority
    search_paths = [
        DOWNLOADS_DIR / filename,
        DOWNLOADS_DIR / plugin_info.get("filename", ""),
        Path("/app/minecraft-plugin/target") / "AIModerator-1.0-SNAPSHOT.jar",
        Path("../minecraft-plugin/target") / "AIModerator-1.0-SNAPSHOT.jar",
    ]

    for path in search_paths:
        if path.exists() and path.is_file():
            logger.info(f"Serving Minecraft plugin from: {path}")
            return FileResponse(
                path=str(path),
                filename=filename,
                media_type="application/java-archive",
                headers={
                    "Content-Disposition": f'attachment; filename="{filename}"'
                }
            )

    # If no file found, return helpful error
    logger.warning(f"Minecraft plugin JAR not found. Searched: {[str(p) for p in search_paths]}")
    raise HTTPException(
        status_code=404,
        detail={
            "error": "Plugin file not found",
            "message": "The Minecraft plugin JAR is not available for download. Please contact support.",
            "searched_paths": [str(p) for p in search_paths if not str(p).startswith("/app")]
        }
    )


@router.get("/info")
async def get_download_info():
    """
    Get information about available plugin downloads.

    Returns version info and download URLs for all available plugins.
    """
    downloads = []

    for game, info in PLUGIN_VERSIONS.items():
        downloads.append({
            "game": game,
            "version": info.get("version"),
            "filename": info.get("latest_filename"),
            "download_url": f"/downloads/{info.get('latest_filename')}"
        })

    return {
        "available_downloads": downloads,
        "coming_soon": ["rust", "gmod", "fivem", "discord", "zomboid"]
    }

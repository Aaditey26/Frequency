"""
Connectors package for the Compatibility Engine.

Provides pluggable adapters for importing taste data from various sources:
- Music apps (Spotify, Last.fm, generic exports)
- Shelf.im
- Extensible base for custom connectors
"""

from .base import BaseTasteConnector, ConnectorResult, connector_registry, ITEM_CONVERTERS
from .music import (
    MusicConnector,
    music_connector,
    fetch_lastfm_user,
    parse_music_json,
    parse_music_json_data,
    parse_music_csv,
    create_music_fixture,
)
from .shelf import (
    ShelfConnector,
    shelf_connector,
    parse_shelf_export,
    parse_shelf_json,
    create_shelf_fixture,
    fetch_shelf_profile,
)

__all__ = [
    # Base
    "BaseTasteConnector",
    "ConnectorResult",
    "connector_registry",
    "ITEM_CONVERTERS",
    # Music
    "MusicConnector",
    "music_connector",
    "fetch_lastfm_user",
    "parse_music_json",
    "parse_music_json_data",
    "parse_music_csv",
    "create_music_fixture",
    # Shelf
    "ShelfConnector",
    "shelf_connector",
    "parse_shelf_export",
    "parse_shelf_json",
    "create_shelf_fixture",
    "fetch_shelf_profile",
]
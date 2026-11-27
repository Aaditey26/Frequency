"""
CLI entrypoint for the Compatibility Engine.

Provides commands for:
- Comparing two user profiles
- Song compatibility leaderboard
- Testing connector imports
- Profile wizard for manual entry
"""

from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt, Confirm

from . import (
    AffinityLevel,
    CompatibilityScorer,
    EngineConfig,
    MediaType,
    UserProfile,
    compute_compatibility,
    create_music_fixture,
    create_shelf_fixture,
    parse_music_json,
    parse_music_csv,
    parse_shelf_export,
    parse_shelf_json,
    parse_music_json_data,
    music_connector,
    # Emotional
    EmotionalProfile,
    PersonalityProfile,
    SocialEnergy,
    AttachmentStyle,
    ConflictStyle,
    # Simulation
    VirtualPerson,
    SimulationConfig,
    DEFAULT_SIMULATION_CONFIG,
    simulate_first_date,
    simulate_relationship,
    run_batch_simulation,
    format_batch_result_for_cli,
)
from .models import (
    AlbumItem,
    ArtistItem,
    AudioFeatures,
    BaseItem,
    BookItem,
    GameItem,
    HobbyItem,
    InterestItem,
    MatchBreakdown,
    MediaType,
    MovieItem,
    OTTItem,
    SongCompatibilityResult,
    SongItem,
    TVSeriesItem,
    UserProfile,
    YouTubeChannelItem,
)

app = typer.Typer(
    name="frequency",
    help="Frequency - Emotional & Taste Compatibility Engine",
    add_completion=False,
    no_args_is_help=True,
)

console = Console()

# Category display names for wizard
CATEGORY_INFO = {
    MediaType.GAME: ("games", "Video Games", "Elden Ring:10, Hades:8"),
    MediaType.MOVIE: ("movies", "Movies", "Inception:9, The Matrix:8"),
    MediaType.TV_SERIES: ("tv_series", "TV Series", "Breaking Bad:10, The Wire:9"),
    MediaType.OTT_ITEM: ("ott_items", "OTT Shows", "Stranger Things:8, The Crown:7"),
    MediaType.BOOK: ("books", "Books", "Dune:10, 1984:9"),
    MediaType.YOUTUBE_CHANNEL: ("youtube_channels", "YouTube Channels", "@mkbhd:8, @veritasium:9"),
    MediaType.ARTIST: ("artists", "Artists", "Radiohead:10, Pink Floyd:9"),
    MediaType.ALBUM: ("albums", "Albums", "OK Computer:10, The Dark Side of the Moon:9"),
    MediaType.SONG: ("songs", "Songs", "Karma Police | Radiohead:10, Time | Pink Floyd:8"),
    MediaType.INTEREST: ("interests", "Interests", "AI:9, Photography:7"),
    MediaType.HOBBY: ("hobbies", "Hobbies", "Guitar:8, Hiking:7"),
}


def load_profile(file_path: str | Path) -> UserProfile:
    """Load a UserProfile from JSON file."""
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return UserProfile.model_validate(data)


def save_profile(profile: UserProfile, output_path: str | Path) -> None:
    """Save UserProfile to JSON file."""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(profile.model_dump(mode="json"), f, indent=2, default=str)


def save_report(report, output_path: str | Path) -> None:
    """Save compatibility report to JSON file."""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report.to_summary_dict(), f, indent=2, default=str)


@app.command()
def compare(
    profile_a: Annotated[Path, typer.Argument(help="Path to first user profile JSON")],
    profile_b: Annotated[Path, typer.Argument(help="Path to second user profile JSON")],
    output: Annotated[Path | None, typer.Option("-o", "--output", help="Output JSON file path")] = None,
    config_file: Annotated[Path | None, typer.Option("-c", "--config", help="Custom config JSON file")] = None,
    show_songs: Annotated[bool, typer.Option("--songs/--no-songs", help="Show song compatibility details")] = True,
    top_n: Annotated[int, typer.Option("-n", "--top", help="Number of top song pairs to show")] = 10,
) -> None:
    """
    Compare two user profiles and print compatibility report.
    """
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Loading profiles...", total=None)

        try:
            user_a = load_profile(profile_a)
            user_b = load_profile(profile_b)
        except Exception as e:
            console.print(f"[red]Error loading profiles: {e}[/red]")
            raise typer.Exit(1)

        progress.update(task, description="Computing compatibility...")

        # Load custom config if provided
        config = None
        if config_file:
            try:
                with open(config_file, "r") as f:
                    config_data = json.load(f)
                config = EngineConfig(**config_data)
            except Exception as e:
                console.print(f"[yellow]Warning: Failed to load config: {e}[/yellow]")

        report = compute_compatibility(user_a, user_b, config)

        progress.update(task, description="Done!")

    # Print summary
    print_summary(report, show_songs, top_n)

    # Save output if requested
    if output:
        save_report(report, output)
        console.print(f"\n[green]Report saved to {output}[/green]")


@app.command()
def song_leaderboard(
    profile_a: Annotated[Path, typer.Argument(help="Path to first user profile JSON")],
    profile_b: Annotated[Path, typer.Argument(help="Path to second user profile JSON")],
    top_n: Annotated[int, typer.Option("-n", "--top", help="Number of top songs to show")] = 20,
    per_user: Annotated[bool, typer.Option("--per-user/--pairs", help="Show per-song ratings vs pairwise")] = True,
) -> None:
    """
    Print song compatibility leaderboard between two users.
    """
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Loading profiles...", total=None)

        try:
            user_a = load_profile(profile_a)
            user_b = load_profile(profile_b)
        except Exception as e:
            console.print(f"[red]Error loading profiles: {e}[/red]")
            raise typer.Exit(1)

        progress.update(task, description="Computing song compatibility...")
        report = compute_compatibility(user_a, user_b)

    if per_user:
        print_per_song_ratings(report, top_n)
    else:
        print_top_song_pairs(report, top_n)


@app.command()
def test_connectors(
    music_file: Annotated[Path | None, typer.Option("--music", help="Music export JSON file")] = None,
    music_csv: Annotated[Path | None, typer.Option("--music-csv", help="Music export CSV file")] = None,
    shelf_file: Annotated[Path | None, typer.Option("--shelf", help="Shelf export JSON file")] = None,
    create_fixtures: Annotated[bool, typer.Option("--fixtures", help="Create and test fixture profiles")] = True,
) -> None:
    """
    Test connector imports with sample or fixture data.
    """
    console.print(Panel.fit("[bold]Testing Connectors[/bold]", border_style="blue"))

    # Test Music connector
    console.print("\n[bold cyan]Music Connector[/bold cyan]")

    if music_file:
        console.print(f"Loading music export from {music_file}...")
        result = parse_music_json(music_file)
        print_connector_result(result, "Music JSON")
    elif music_csv:
        console.print(f"Loading music CSV from {music_csv}...")
        from .connectors import music_connector
        result = music_connector.parse_csv_export(music_csv)
        print_connector_result(result, "Music CSV")
    elif create_fixtures:
        console.print("Creating music fixture profile...")
        result = create_music_fixture("music_test_user")
        print_connector_result(result, "Music Fixture")

    # Test Shelf connector
    console.print("\n[bold cyan]Shelf Connector[/bold cyan]")

    if shelf_file:
        console.print(f"Loading Shelf export from {shelf_file}...")
        result = parse_shelf_export(shelf_file)
        print_connector_result(result, "Shelf JSON")
    elif create_fixtures:
        console.print("Creating Shelf fixture profile...")
        result = create_shelf_fixture("shelf_test_user")
        print_connector_result(result, "Shelf Fixture")


@app.command()
def create_sample(
    output_dir: Annotated[Path, typer.Argument(help="Directory to create sample profiles in")] = Path("examples"),
) -> None:
    """
    Create sample profile JSON files for testing.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Create fixture profiles
    music_result = create_music_fixture("sample_user_a")
    shelf_result = create_shelf_fixture("sample_user_b")

    if music_result.success and music_result.profile:
        file_a = output_dir / "sample_user_a.json"
        with open(file_a, "w") as f:
            json.dump(music_result.profile.model_dump(mode="json"), f, indent=2, default=str)
        console.print(f"[green]Created {file_a}[/green]")

    if shelf_result.success and shelf_result.profile:
        file_b = output_dir / "sample_user_b.json"
        with open(file_b, "w") as f:
            json.dump(shelf_result.profile.model_dump(mode="json"), f, indent=2, default=str)
        console.print(f"[green]Created {file_b}[/green]")

    # Create a second music fixture for comparison
    music_result2 = create_music_fixture("sample_user_c", display_name="Another Music Lover")
    if music_result2.success and music_result2.profile:
        file_c = output_dir / "sample_user_c.json"
        with open(file_c, "w") as f:
            json.dump(music_result2.profile.model_dump(mode="json"), f, indent=2, default=str)
        console.print(f"[green]Created {file_c}[/green]")

    console.print(f"\n[bold]Sample profiles created in {output_dir}/[/bold]")
    console.print("Run: compatibility-engine compare examples/sample_user_a.json examples/sample_user_b.json")


# --- Profile Wizard ---

def parse_rating_input(text: str) -> tuple[str, float]:
    """Parse 'Name:rating' or 'Name | Artist:rating' format. Returns (name, affinity_weight)."""
    text = text.strip()
    if not text:
        return "", 0.5

    # Check for rating suffix
    rating = 0.5
    if ":" in text and text.split(":")[-1].strip().replace(".", "").isdigit():
        parts = text.rsplit(":", 1)
        text = parts[0].strip()
        try:
            rating_val = float(parts[1].strip())
            # Convert 1-10 to 0.1-1.0
            rating = max(0.1, min(1.0, rating_val / 10.0))
        except ValueError:
            pass

    return text, rating


def parse_song_input(text: str) -> tuple[str, list[str], float]:
    """Parse song input: 'Song Name | Artist1, Artist2:rating'. Returns (name, artists, affinity_weight)."""
    name_part, rating = parse_rating_input(text)

    artists = ["Unknown Artist"]
    if "|" in name_part:
        song_name, artist_part = name_part.split("|", 1)
        song_name = song_name.strip()
        artists = [a.strip() for a in artist_part.split(",") if a.strip()]
    else:
        song_name = name_part

    return song_name, artists, rating


def parse_album_input(text: str) -> tuple[str, str, float]:
    """Parse album input: 'Album Name | Artist:rating'. Returns (name, artist, affinity_weight)."""
    name_part, rating = parse_rating_input(text)

    artist = "Unknown Artist"
    if "|" in name_part:
        album_name, artist_part = name_part.split("|", 1)
        album_name = album_name.strip()
        artist = artist_part.strip()
    else:
        album_name = name_part

    return album_name, artist, rating


def parse_artist_input(text: str) -> tuple[str, float]:
    """Parse artist input: 'Artist Name:rating'. Returns (name, affinity_weight)."""
    return parse_rating_input(text)


def parse_generic_input(text: str) -> tuple[str, float]:
    """Parse generic input: 'Item Name:rating'. Returns (name, affinity_weight)."""
    return parse_rating_input(text)


def create_item_from_input(category: MediaType, text: str, affinity_weight: float) -> BaseItem | None:
    """Create a taste item from parsed input text."""
    try:
        if category == MediaType.SONG:
            name, artists, rating = parse_song_input(text)
            if not name:
                return None
            return SongItem(
                name=name,
                artists=artists,
                affinity_weight=rating,
                affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR,
            )
        elif category == MediaType.ALBUM:
            name, artist, rating = parse_album_input(text)
            if not name:
                return None
            return AlbumItem(
                name=name,
                artist=artist,
                affinity_weight=rating,
                affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR,
            )
        elif category == MediaType.ARTIST:
            name, rating = parse_artist_input(text)
            if not name:
                return None
            return ArtistItem(
                name=name,
                affinity_weight=rating,
                affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR,
            )
        elif category == MediaType.GAME:
            name, rating = parse_generic_input(text)
            if not name:
                return None
            return GameItem(name=name, affinity_weight=rating, affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR)
        elif category == MediaType.MOVIE:
            name, rating = parse_generic_input(text)
            if not name:
                return None
            return MovieItem(name=name, affinity_weight=rating, affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR)
        elif category == MediaType.TV_SERIES:
            name, rating = parse_generic_input(text)
            if not name:
                return None
            return TVSeriesItem(name=name, affinity_weight=rating, affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR)
        elif category == MediaType.OTT_ITEM:
            name, rating = parse_generic_input(text)
            if not name:
                return None
            return OTTItem(name=name, platform="Unknown", affinity_weight=rating, affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR)
        elif category == MediaType.BOOK:
            name, rating = parse_generic_input(text)
            if not name:
                return None
            return BookItem(name=name, affinity_weight=rating, affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR)
        elif category == MediaType.YOUTUBE_CHANNEL:
            name, rating = parse_generic_input(text)
            if not name:
                return None
            return YouTubeChannelItem(name=name, affinity_weight=rating, affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR)
        elif category == MediaType.INTEREST:
            name, rating = parse_generic_input(text)
            if not name:
                return None
            return InterestItem(name=name, affinity_weight=rating, affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR)
        elif category == MediaType.HOBBY:
            name, rating = parse_generic_input(text)
            if not name:
                return None
            return HobbyItem(name=name, affinity_weight=rating, affinity=list(AffinityLevel)[min(3, int(rating * 4))] if rating > 0 else AffinityLevel.REGULAR)
    except Exception as e:
        console.print(f"[yellow]Warning: Could not parse '{text}': {e}[/yellow]")
    return None


def parse_csv_or_text_list(file_path: str | Path) -> list[tuple[str, float]]:
    """Parse CSV or plain text file into list of (text, rating) tuples."""
    items = []
    path = Path(file_path)

    if path.suffix.lower() == ".csv":
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Try to find name and rating columns
                name = row.get("name") or row.get("title") or row.get("item") or ""
                rating_str = row.get("rating") or row.get("score") or row.get("affinity") or "5"
                try:
                    rating = float(rating_str) / 10.0 if float(rating_str) > 1 else float(rating_str)
                except ValueError:
                    rating = 0.5
                if name:
                    items.append((name, rating))
    else:
        # Plain text - one item per line
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    items.append(parse_rating_input(line))

    return items


@app.command()
def profile_wizard(
    name: Annotated[str, typer.Option("--name", "-n", help="Your display name")],
    out: Annotated[Path, typer.Option("--out", "-o", help="Output JSON file path")],
    skip_empty: Annotated[bool, typer.Option("--skip-empty/--no-skip-empty", help="Skip categories with no input")] = True,
    import_file: Annotated[Path | None, typer.Option("--import", "-i", help="Import from CSV/text file")] = None,
) -> None:
    """
    Interactive profile wizard - walk through all 11 categories and build a profile.

    Enter items comma-separated with optional ratings (1-10):
    - Songs: "Karma Police | Radiohead:10, Time | Pink Floyd:8"
    - Albums: "OK Computer | Radiohead:10"
    - Artists: "Radiohead:10, Pink Floyd:9"
    - Others: "Elden Ring:10, Hades:8"
    """
    console.print(Panel.fit(f"[bold]Profile Wizard for {name}[/bold]", border_style="cyan"))
    console.print("Enter items comma-separated with optional ratings 1-10 (e.g., 'Elden Ring:10, Hades:8')")
    console.print("Press Enter to skip a category\n")

    profile = UserProfile(user_id=name.lower().replace(" ", "_"), display_name=name, source="manual")

    # If import file provided, load it first
    imported_data = {}
    if import_file and import_file.exists():
        console.print(f"[cyan]Importing from {import_file}...[/cyan]")
        imported_items = parse_csv_or_text_list(import_file)
        # For simplicity, put all imported items into the first matching category
        # User can redistribute during wizard
        console.print(f"  Found {len(imported_items)} items")

    for media_type in MediaType:
        attr_name, display_name, example = CATEGORY_INFO[media_type]

        # Build prompt
        prompt_text = f"[bold]{display_name}[/bold] (e.g., {example})"

        if skip_empty:
            prompt_text += " [dim](Enter to skip)[/dim]"

        user_input = Prompt.ask(prompt_text, default="")

        if not user_input.strip():
            if not skip_empty:
                console.print(f"  [dim]Skipped {display_name}[/dim]")
            continue

        # Parse comma-separated items
        items_added = 0
        for item_text in user_input.split(","):
            item_text = item_text.strip()
            if not item_text:
                continue

            # Extract rating if present
            _, rating = parse_rating_input(item_text)
            item = create_item_from_input(media_type, item_text, rating)
            if item:
                getattr(profile, attr_name).append(item)
                items_added += 1

        if items_added > 0:
            console.print(f"  [green]Added {items_added} {display_name.lower()}[/green]")

    # Save profile
    save_profile(profile, out)
    console.print(f"\n[bold green]Profile saved to {out}[/bold green]")
    console.print(f"Total items: {len(profile.all_items())} across {len(profile.non_empty_categories())} categories")


@app.command()
def add(
    profile: Annotated[Path, typer.Argument(help="Path to profile JSON")],
    category: Annotated[str, typer.Option("--category", "-c", help="Category (song, artist, album, game, movie, tv, ott, book, youtube, interest, hobby)")],
    item: Annotated[str, typer.Argument(help="Item text (e.g., 'Karma Police | Radiohead:10')")],
    out: Annotated[Path | None, typer.Option("--out", "-o", help="Output file (defaults to overwriting input)")] = None,
) -> None:
    """
    Add a single item to an existing profile.

    Examples:
      compatibility-engine add my_profile.json --category song "Karma Police | Radiohead:10"
      compatibility-engine add my_profile.json --category artist "Radiohead:9"
      compatibility-engine add my_profile.json --category album "OK Computer | Radiohead:10"
      compatibility-engine add my_profile.json --category game "Elden Ring:10"
    """
    # Load profile
    try:
        user_profile = load_profile(profile)
    except Exception as e:
        console.print(f"[red]Error loading profile: {e}[/red]")
        raise typer.Exit(1)

    # Parse category
    try:
        media_type = MediaType(category.lower().replace("_", ""))
        # Handle aliases
        if category.lower() in ("tv", "tv_series"):
            media_type = MediaType.TV_SERIES
        elif category.lower() in ("youtube", "yt"):
            media_type = MediaType.YOUTUBE_CHANNEL
    except ValueError:
        console.print(f"[red]Unknown category: {category}[/red]")
        console.print(f"Valid: {[mt.value for mt in MediaType]}")
        raise typer.Exit(1)

    # Create item
    _, rating = parse_rating_input(item)
    new_item = create_item_from_input(media_type, item, rating)

    if not new_item:
        console.print(f"[red]Could not parse item: {item}[/red]")
        raise typer.Exit(1)

    # Add to profile
    attr_name = CATEGORY_INFO[media_type][0]
    getattr(user_profile, attr_name).append(new_item)
    user_profile.updated_at = datetime.now()

    # Save
    output_path = out or profile
    save_profile(user_profile, output_path)
    console.print(f"[green]Added '{new_item.name}' to {attr_name}[/green]")
    console.print(f"Saved to {output_path}")


@app.command(name="compare-me")
def compare_me(
    me: Annotated[Path, typer.Option("--me", "-m", help="Your profile JSON")],
    other: Annotated[Path, typer.Argument(help="Friend's profile JSON")],
    output: Annotated[Path | None, typer.Option("-o", "--output", help="Output JSON file path")] = None,
    config_file: Annotated[Path | None, typer.Option("-c", "--config", help="Custom config JSON file")] = None,
    show_songs: Annotated[bool, typer.Option("--songs/--no-songs", help="Show song compatibility details")] = True,
    top_n: Annotated[int, typer.Option("-n", "--top", help="Number of top song pairs to show")] = 10,
) -> None:
    """
    Compare your profile against a friend's profile (alias for compare).
    """
    # Reuse the compare logic directly
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Loading profiles...", total=None)

        try:
            user_a = load_profile(me)
            user_b = load_profile(other)
        except Exception as e:
            console.print(f"[red]Error loading profiles: {e}[/red]")
            raise typer.Exit(1)

        progress.update(task, description="Computing compatibility...")

        # Load custom config if provided
        config = None
        if config_file:
            try:
                with open(config_file, "r") as f:
                    config_data = json.load(f)
                config = EngineConfig(**config_data)
            except Exception as e:
                console.print(f"[yellow]Warning: Failed to load config: {e}[/yellow]")

        report = compute_compatibility(user_a, user_b, config)

        progress.update(task, description="Done!")

    # Print summary
    print_summary(report, show_songs, top_n)

    # Save output if requested
    if output:
        save_report(report, output)
        console.print(f"\n[green]Report saved to {output}[/green]")


# --- Output formatting functions ---


def print_summary(report, show_songs: bool = True, top_n: int = 10) -> None:
    """Print compatibility report summary."""
    console.print("\n")
    console.print(Panel.fit(
        f"[bold]Compatibility Report[/bold]\n"
        f"{report.user_a_name or report.user_a_id}  ↔  {report.user_b_name or report.user_b_id}",
        border_style="green",
    ))

    # Overall score with visual bar
    score = report.overall_score
    bar = "█" * int(score / 5) + "░" * (20 - int(score / 5))
    color = "green" if score >= 70 else "yellow" if score >= 40 else "red"
    console.print(f"\n[bold]Overall Compatibility: [{color}]{score:.1f}%[/{color}][/bold]")
    console.print(f"[{color}]{bar}[/{color}]")

    # Domain scores table
    table = Table(title="Domain Scores", show_header=True, header_style="bold cyan")
    table.add_column("Domain", style="white")
    table.add_column("Score", justify="right")
    table.add_column("Weight", justify="right")
    table.add_column("Weighted", justify="right")
    table.add_column("Shared", justify="right")
    table.add_column("Total A/B", justify="right")

    for ds in report.domain_scores:
        table.add_row(
            ds.domain.value.replace("_", " ").title(),
            f"{ds.score:.1f}%",
            f"{ds.weight:.3f}",
            f"{ds.weighted_score:.1f}",
            str(ds.shared_count),
            f"{ds.total_a} / {ds.total_b}",
        )

    console.print(table)

    # Top shared items
    if report.top_shared_items:
        console.print("\n[bold]Top Shared Items:[/bold]")
        for item in report.top_shared_items[:10]:
            console.print(f"  • {item}")

    # Complementary items
    if report.complementary_items_a:
        console.print(f"\n[bold]Unique to {report.user_a_name or 'User A'}:[/bold]")
        for item in report.complementary_items_a[:5]:
            console.print(f"  • {item}")

    if report.complementary_items_b:
        console.print(f"\n[bold]Unique to {report.user_b_name or 'User B'}:[/bold]")
        for item in report.complementary_items_b[:5]:
            console.print(f"  • {item}")

    # Song compatibility
    if show_songs and report.top_song_pairs:
        console.print("\n")
        print_top_song_pairs(report, top_n)


def print_top_song_pairs(report, top_n: int = 10) -> None:
    """Print top song pair matches."""
    table = Table(title=f"Top {top_n} Song Pair Matches", show_header=True, header_style="bold magenta")
    table.add_column("Rank", justify="right", style="dim")
    table.add_column("Song A", style="white")
    table.add_column("Artist A", style="cyan")
    table.add_column("Song B", style="white")
    table.add_column("Artist B", style="cyan")
    table.add_column("Score", justify="right", style="bold")
    table.add_column("Reason", style="dim")

    for result in report.top_song_pairs[:top_n]:
        song_a = result.song_a
        song_b = result.song_b

        table.add_row(
            str(result.rank or "?"),
            song_a.name[:40],
            (song_a.artists[0] if song_a.artists else "Unknown")[:25],
            song_b.name[:40] if song_b else "N/A",
            (song_b.artists[0] if song_b and song_b.artists else "N/A")[:25],
            f"{result.compatibility_score:.1f}%",
            result.reason[:60],
        )

    console.print(table)


def print_per_song_ratings(report, top_n: int = 20) -> None:
    """Print per-song compatibility ratings for each user."""
    console.print(f"\n[bold]Per-Song Ratings: {report.user_a_name or 'User A'} → {report.user_b_name or 'User B'}[/bold]")

    table_a = Table(title=f"Top {top_n} Songs from User A rated for User B", show_header=True, header_style="bold cyan")
    table_a.add_column("Rank", justify="right", style="dim")
    table_a.add_column("Song", style="white")
    table_a.add_column("Artist", style="cyan")
    table_a.add_column("Album", style="dim")
    table_a.add_column("Score", justify="right", style="bold")
    table_a.add_column("Reason", style="dim")

    for i, result in enumerate(report.per_song_ratings_a[:top_n]):
        song = result.song_a
        table_a.add_row(
            str(i + 1),
            song.name[:40],
            (song.artists[0] if song.artists else "Unknown")[:25],
            (song.album or "N/A")[:25],
            f"{result.compatibility_score:.1f}%",
            result.reason[:60],
        )

    console.print(table_a)

    console.print(f"\n[bold]Per-Song Ratings: {report.user_b_name or 'User B'} → {report.user_a_name or 'User A'}[/bold]")

    table_b = Table(title=f"Top {top_n} Songs from User B rated for User A", show_header=True, header_style="bold cyan")
    table_b.add_column("Rank", justify="right", style="dim")
    table_b.add_column("Song", style="white")
    table_b.add_column("Artist", style="cyan")
    table_b.add_column("Album", style="dim")
    table_b.add_column("Score", justify="right", style="bold")
    table_b.add_column("Reason", style="dim")

    for i, result in enumerate(report.per_song_ratings_b[:top_n]):
        song = result.song_a
        table_b.add_row(
            str(i + 1),
            song.name[:40],
            (song.artists[0] if song.artists else "Unknown")[:25],
            (song.album or "N/A")[:25],
            f"{result.compatibility_score:.1f}%",
            result.reason[:60],
        )

    console.print(table_b)


def print_connector_result(result, label: str) -> None:
    """Print connector test result."""
    if result.success and result.profile:
        p = result.profile
        console.print(f"  [green]✓ {label}[/green]")
        console.print(f"    User: {p.display_name} ({p.user_id})")
        console.print(f"    Source: {p.source}")
        console.print(f"    Categories: {', '.join(mt.value for mt in p.non_empty_categories())}")
        for mt in p.non_empty_categories():
            items = p.get_items_by_type(mt)
            console.print(f"      {mt.value}: {len(items)} items")
    else:
        console.print(f"  [red]✗ {label}[/red]")
        console.print(f"    Error: {result.error}")
        if result.warnings:
            for w in result.warnings:
                console.print(f"    [yellow]Warning: {w}[/yellow]")


# --- Emotional Wizard Sub-commands ---

from .emotional.wizard import app as emotional_app

app.add_typer(emotional_app, name="emotional")


# --- Simulation Commands ---

@app.command()
def simulate(
    me: Annotated[Path, typer.Option("--me", "-m", help="Your profile JSON (with emotional data)")],
    other: Annotated[Path, typer.Argument(help="Other person's profile JSON")],
    runs: Annotated[int, typer.Option("--runs", "-r", help="Number of simulation runs")] = 200,
    seed: Annotated[int, typer.Option("--seed", "-s", help="Random seed for reproducibility")] = 42,
    out: Annotated[Path | None, typer.Option("--out", "-o", help="Output JSON file path")] = None,
    satisfaction_threshold: Annotated[float, typer.Option("--sat-threshold", help="Satisfaction threshold for 'good' run (0-1)")] = 0.5,
    max_conflicts: Annotated[int, typer.Option("--max-conflicts", help="Max unresolved conflicts for 'good' run")] = 3,
) -> None:
    """
    Simulate first date + 90-day relationship between two profiles.

    Runs batch simulation (default 200 runs) with statistical analysis.
    Outputs Wilson confidence interval, weekly satisfaction, key factors,
    conversation starters, and sensitivity check.
    """
    console.print(Panel.fit(
        f"[bold]Frequency Simulation[/bold]\n"
        f"{me}  ↔  {other}\n"
        f"Runs: {runs} | Seed: {seed}",
        border_style="cyan",
    ))

    # Load profiles
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Loading profiles...", total=None)

        try:
            # Load as unified profiles (taste + emotional)
            with open(me, "r", encoding="utf-8") as f:
                me_data = json.load(f)
            with open(other, "r", encoding="utf-8") as f:
                other_data = json.load(f)
        except Exception as e:
            console.print(f"[red]Error loading profiles: {e}[/red]")
            raise typer.Exit(1)

        progress.update(task, description="Building virtual persons...")

        # Create taste profiles
        profile_a = UserProfile.model_validate(me_data)
        profile_b = UserProfile.model_validate(other_data)

        # Create emotional profiles
        emotional_a = EmotionalProfile.model_validate(me_data)
        emotional_b = EmotionalProfile.model_validate(other_data)

        # Build virtual persons
        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        progress.update(task, description="Running batch simulation...")

        # Configure simulation
        config = SimulationConfig(
            num_runs=runs,
            seed=seed,
            satisfaction_threshold=satisfaction_threshold,
            max_unresolved_conflicts=max_conflicts,
        )

        # Run batch simulation
        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed)

        progress.update(task, description="Done!")

    # Print summary
    console.print(result.summary)

    # Print concise CLI format
    console.print()
    console.print(format_batch_result_for_cli(result))

    # Save output if requested
    if out:
        output_data = {
            "config": {
                "runs": runs,
                "seed": seed,
                "satisfaction_threshold": satisfaction_threshold,
                "max_unresolved_conflicts": max_conflicts,
            },
            "person_a": person_a.user_id,
            "person_b": person_b.user_id,
            "good_percent": result.good_percent,
            "wilson_ci": [result.wilson_ci_low, result.wilson_ci_high],
            "weekly_satisfaction_a": result.weekly_satisfaction_a,
            "weekly_satisfaction_b": result.weekly_satisfaction_b,
            "top_positive_factors": result.top_positive_factors,
            "top_negative_factors": result.top_negative_factors,
            "common_hard_moments": result.common_hard_moments,
            "sensitivity_flag": result.sensitivity_flag,
            "sensitivity_details": result.sensitivity_details,
            "summary": result.summary,
        }
        with open(out, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, default=str)
        console.print(f"\n[green]Report saved to {out}[/green]")


@app.command()
def simulate_demo(
    runs: Annotated[int, typer.Option("--runs", "-r", help="Number of simulation runs")] = 200,
    seed: Annotated[int, typer.Option("--seed", "-s", help="Random seed")] = 42,
    out: Annotated[Path | None, typer.Option("--out", "-o", help="Output JSON file path")] = None,
) -> None:
    """
    Run a demo simulation with two pre-built profiles with emotional data.

    Creates two demo profiles with taste + emotional data and runs the simulation.
    """
    console.print(Panel.fit("[bold]Frequency Demo Simulation[/bold]", border_style="cyan"))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Creating demo profiles...", total=None)

        # Create two demo profiles with both taste and emotional data
        from frequency.models import UserProfile, GameItem, MovieItem, ArtistItem, SongItem, HobbyItem, InterestItem

        # Profile A - Alex
        profile_a = UserProfile(
            user_id="demo_alex",
            display_name="Alex",
            games=[
                GameItem(name="Hades", affinity_weight=1.0, tags=["roguelike", "action"]),
                GameItem(name="Baldur's Gate 3", affinity_weight=0.9, tags=["rpg", "story"]),
                GameItem(name="Disco Elysium", affinity_weight=0.8, tags=["rpg", "philosophical"]),
            ],
            movies=[
                MovieItem(name="Everything Everywhere All at Once", affinity_weight=0.9, genres=["sci-fi", "comedy"]),
                MovieItem(name="The Matrix", affinity_weight=0.8, genres=["sci-fi", "action"]),
            ],
            artists=[
                ArtistItem(name="Radiohead", affinity_weight=1.0, tags=["alternative", "rock"]),
                ArtistItem(name="King Gizzard & the Lizard Wizard", affinity_weight=0.8, tags=["psychedelic", "prog"]),
                ArtistItem(name="Pink Floyd", affinity_weight=0.7, tags=["progressive", "rock"]),
            ],
            songs=[
                SongItem(name="Paranoid Android", artists=["Radiohead"], affinity_weight=1.0),
                SongItem(name="Time", artists=["Pink Floyd"], affinity_weight=0.9),
            ],
            hobbies=[
                HobbyItem(name="photography", affinity_weight=0.8, skill_level="intermediate"),
                HobbyItem(name="hiking", affinity_weight=0.7, skill_level="beginner"),
            ],
            interests=[
                InterestItem(name="philosophy", affinity_weight=0.7),
                InterestItem(name="indie games", affinity_weight=0.9),
            ],
        )

        emotional_a = EmotionalProfile(user_id="demo_alex")
        emotional_a.personality = PersonalityProfile(
            openness=8,
            conscientiousness=6,
            extraversion=5,
            agreeableness=7,
            neuroticism=4,
            attachment_style=AttachmentStyle.SECURE,
            conflict_style=ConflictStyle.TALK_IT_OUT,
        )
        emotional_a.social_energy = SocialEnergy(
            time_with_people_feels_good=7,
            alone_time_needed=5,
            meet_frequency=6,
        )
        emotional_a.add_easy("quiet_dinners", 9)
        emotional_a.add_easy("deep_talks", 8)
        emotional_a.add_easy("outdoor_walks", 8)
        emotional_a.add_easy("gaming_together", 9)
        emotional_a.add_hard("loud_crowds", 6)
        emotional_a.add_hard("surprise_plans", 5)
        emotional_a.add_helps("give_me_space", 7)
        emotional_a.add_helps("check_in_gently", 8)

        # Profile B - Sam
        profile_b = UserProfile(
            user_id="demo_sam",
            display_name="Sam",
            games=[
                GameItem(name="Hades", affinity_weight=1.0, tags=["roguelike", "action"]),
                GameItem(name="Stardew Valley", affinity_weight=0.9, tags=["farming", "cozy"]),
                GameItem(name="Celeste", affinity_weight=0.8, tags=["platformer", "difficult"]),
            ],
            movies=[
                MovieItem(name="Everything Everywhere All at Once", affinity_weight=0.9, genres=["sci-fi", "comedy"]),
                MovieItem(name="Her", affinity_weight=0.8, genres=["sci-fi", "romance"]),
            ],
            artists=[
                ArtistItem(name="Radiohead", affinity_weight=1.0, tags=["alternative", "rock"]),
                ArtistItem(name="Mitski", affinity_weight=0.9, tags=["indie", "rock"]),
                ArtistItem(name="Phoebe Bridgers", affinity_weight=0.8, tags=["indie", "folk"]),
            ],
            songs=[
                SongItem(name="Karma Police", artists=["Radiohead"], affinity_weight=1.0),
                SongItem(name="Motion Sickness", artists=["Phoebe Bridgers"], affinity_weight=0.9),
            ],
            hobbies=[
                HobbyItem(name="photography", affinity_weight=0.9, skill_level="advanced"),
                HobbyItem(name="reading", affinity_weight=0.7, skill_level="intermediate"),
            ],
            interests=[
                InterestItem(name="indie music", affinity_weight=0.9),
                InterestItem(name="cozy games", affinity_weight=0.8),
            ],
        )

        emotional_b = EmotionalProfile(user_id="demo_sam")
        emotional_b.personality = PersonalityProfile(
            openness=7,
            conscientiousness=7,
            extraversion=4,
            agreeableness=8,
            neuroticism=5,
            attachment_style=AttachmentStyle.ANXIOUS,
            conflict_style=ConflictStyle.NEED_SPACE_FIRST,
        )
        emotional_b.social_energy = SocialEnergy(
            time_with_people_feels_good=5,
            alone_time_needed=8,
            meet_frequency=4,
        )
        emotional_b.add_easy("quiet_dinners", 8)
        emotional_b.add_easy("deep_talks", 9)
        emotional_b.add_easy("planned_dates", 8)
        emotional_b.add_easy("reading_together", 7)
        emotional_b.add_hard("loud_crowds", 8)
        emotional_b.add_hard("meeting_new_people", 7)
        emotional_b.add_hard("sudden_schedule_changes", 6)
        emotional_b.add_helps("reassure_me", 9)
        emotional_b.add_helps("plan_ahead", 8)
        emotional_b.add_helps("listen_without_fixing", 7)

        # Build virtual persons
        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        progress.update(task, description="Running batch simulation...")

        # Configure simulation
        config = SimulationConfig(
            num_runs=runs,
            seed=seed,
            satisfaction_threshold=0.5,
            max_unresolved_conflicts=3,
        )

        # Run batch simulation
        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed)

        progress.update(task, description="Done!")

    # Print summary
    console.print(result.summary)

    # Print concise CLI format
    console.print()
    console.print(format_batch_result_for_cli(result))

    # Save output if requested
    if out:
        output_data = {
            "config": {
                "runs": runs,
                "seed": seed,
                "satisfaction_threshold": 0.5,
                "max_unresolved_conflicts": 3,
            },
            "person_a": "demo_alex (Alex)",
            "person_b": "demo_sam (Sam)",
            "good_percent": result.good_percent,
            "wilson_ci": [result.wilson_ci_low, result.wilson_ci_high],
            "weekly_satisfaction_a": result.weekly_satisfaction_a,
            "weekly_satisfaction_b": result.weekly_satisfaction_b,
            "top_positive_factors": result.top_positive_factors,
            "top_negative_factors": result.top_negative_factors,
            "common_hard_moments": result.common_hard_moments,
            "sensitivity_flag": result.sensitivity_flag,
            "sensitivity_details": result.sensitivity_details,
            "summary": result.summary,
        }
        with open(out, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, default=str)
        console.print(f"\n[green]Report saved to {out}[/green]")


@app.command()
def simulate_calibration(
    runs: Annotated[int, typer.Option("--runs", "-r", help="Number of simulation runs per pair")] = 200,
    seed: Annotated[int, typer.Option("--seed", "-s", help="Random seed for reproducibility")] = 42,
    out: Annotated[Path | None, typer.Option("--out", "-o", help="Output JSON file path")] = None,
) -> None:
    """
    Run calibration simulations on three contrasting demo pairs.

    Tests: well-matched, mixed, and clashing pairs.
    Prints side-by-side comparison table.
    """
    console.print(Panel.fit("[bold]Frequency Calibration Suite[/bold]", border_style="cyan"))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Loading calibration profiles...", total=None)

        # Load the three calibration pairs
        pairs = []

        # Well-matched
        with open("examples/calibration_well_matched.json", "r", encoding="utf-8") as f:
            data_a = json.load(f)
        with open("examples/calibration_well_matched_b.json", "r", encoding="utf-8") as f:
            data_b = json.load(f)
        pairs.append(("Well-Matched", data_a, data_b))

        # Mixed
        with open("examples/calibration_mixed.json", "r", encoding="utf-8") as f:
            data_a = json.load(f)
        with open("examples/calibration_mixed_b.json", "r", encoding="utf-8") as f:
            data_b = json.load(f)
        pairs.append(("Mixed", data_a, data_b))

        # Clashing
        with open("examples/calibration_clashing.json", "r", encoding="utf-8") as f:
            data_a = json.load(f)
        with open("examples/calibration_clashing_b.json", "r", encoding="utf-8") as f:
            data_b = json.load(f)
        pairs.append(("Clashing", data_a, data_b))

        progress.update(task, description="Running simulations...")

        # Run simulation for each pair
        results = []
        config = SimulationConfig(
            num_runs=runs,
            seed=seed,
            satisfaction_threshold=0.45,
            max_unresolved_conflicts=2,
        )

        for name, data_a, data_b in pairs:
            progress.update(task, description=f"Simulating {name} pair...")

            profile_a = UserProfile.model_validate(data_a)
            profile_b = UserProfile.model_validate(data_b)
            emotional_a = EmotionalProfile.model_validate(data_a)
            emotional_b = EmotionalProfile.model_validate(data_b)

            person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
            person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

            result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed)
            results.append((name, result))

        progress.update(task, description="Done!")

    # Print side-by-side table
    console.print()
    table = Table(title="Calibration Results", show_header=True, header_style="bold cyan")
    table.add_column("Metric", style="white")
    table.add_column("Well-Matched", justify="right", style="green")
    table.add_column("Mixed", justify="right", style="yellow")
    table.add_column("Clashing", justify="right", style="red")

    for name, result in results:
        good_pct = result.good_percent * 100
        ci_low = result.wilson_ci_low * 100
        ci_high = result.wilson_ci_high * 100

        # Weekly satisfaction trend (first vs last week)
        weekly_a = result.weekly_satisfaction_a
        weekly_b = result.weekly_satisfaction_b
        if weekly_a and weekly_b:
            start_avg = (weekly_a[0] + weekly_b[0]) / 2
            end_avg = (weekly_a[-1] + weekly_b[-1]) / 2
            trend = f"{start_avg:.2f}→{end_avg:.2f}"
        else:
            trend = "N/A"

        # Saturation flag
        sat_flag = "⚠ SATURATED" if result.saturated_flag else ""
        unc_flag = "⚠ UNCERTAIN" if result.sensitivity_flag else ""
        flags = f"{sat_flag} {unc_flag}".strip()

        table.add_row("Good %", f"{good_pct:.1f}%")
        table.add_row("95% CI", f"[{ci_low:.1f}%, {ci_high:.1f}%]")
        table.add_row("Weekly Trend", trend)
        table.add_row("Flags", flags)
        table.add_row("", "", "", "")  # Separator

    console.print(table)

    # Print interpretation
    console.print()
    console.print("[bold]Interpretation:[/bold]")
    for name, result in results:
        good_pct = result.good_percent * 100
        if name == "Well-Matched":
            expected = "60-90%"
        elif name == "Mixed":
            expected = "30-65%"
        else:
            expected = "5-30%"

        status = "✓" if (
            (name == "Well-Matched" and 60 <= good_pct <= 90) or
            (name == "Mixed" and 30 <= good_pct <= 65) or
            (name == "Clashing" and 5 <= good_pct <= 30)
        ) else "✗"

        console.print(f"  {status} {name}: {good_pct:.1f}% good (target: {expected})")

    # Save output if requested
    if out:
        output_data = {
            "config": {
                "runs": runs,
                "seed": seed,
                "satisfaction_threshold": 0.45,
                "max_unresolved_conflicts": 2,
            },
            "pairs": {}
        }
        for name, result in results:
            output_data["pairs"][name] = {
                "good_percent": result.good_percent,
                "wilson_ci": [result.wilson_ci_low, result.wilson_ci_high],
                "weekly_satisfaction_a": result.weekly_satisfaction_a,
                "weekly_satisfaction_b": result.weekly_satisfaction_b,
                "top_positive_factors": result.top_positive_factors,
                "top_negative_factors": result.top_negative_factors,
                "common_hard_moments": result.common_hard_moments,
                "sensitivity_flag": result.sensitivity_flag,
                "sensitivity_details": result.sensitivity_details,
                "saturated_flag": result.saturated_flag,
                "summary": result.summary,
            }
        with open(out, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2, default=str)
        console.print(f"\n[green]Report saved to {out}[/green]")


if __name__ == "__main__":
    app()
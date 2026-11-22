"""
CLI entrypoint for the Compatibility Engine.

Provides commands for:
- Comparing two user profiles
- Song compatibility leaderboard
- Testing connector imports
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn

from . import (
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
)
from .models import SongCompatibilityResult

app = typer.Typer(
    name="compatibility-engine",
    help="Multi-Domain Taste & Song Compatibility Engine",
    add_completion=False,
    no_args_is_help=True,
)

console = Console()


def load_profile(file_path: str | Path) -> UserProfile:
    """Load a UserProfile from JSON file."""
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return UserProfile.model_validate(data)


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


if __name__ == "__main__":
    app()
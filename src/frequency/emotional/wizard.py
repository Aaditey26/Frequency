"""
Interactive Emotional Profile Wizard for Frequency.

Provides a kindly worded walkthrough for building an EmotionalProfile with examples,
summary at the end, and saving into the profile JSON. Supports pasted lists and
add/remove commands for easy/hard/helps items.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from .models import (
    AttachmentStyle,
    ConflictStyle,
    DEFAULT_EASY_SITUATIONS,
    DEFAULT_HARD_SITUATIONS,
    DEFAULT_WHAT_HELPS,
    EASY_SITUATION_EXAMPLES,
    EASY_SITUATION_LABELS,
    HARD_SITUATION_EXAMPLES,
    HARD_SITUATION_LABELS,
    PersonalityProfile,
    SocialEnergy,
    EmotionalProfile,
    SituationRating,
    WhatHelpsRating,
    WHAT_HELPS_EXAMPLES,
    WHAT_HELPS_LABELS,
)
from frequency.models import UserProfile

console = Console()

app = typer.Typer(
    name="emotional-wizard",
    help="Interactive emotional profile wizard",
    add_completion=False,
    no_args_is_help=True,
)


def print_section(title: str, description: str = "") -> None:
    """Print a section header."""
    console.print()
    console.print(Panel.fit(f"[bold cyan]{title}[/bold cyan]", border_style="cyan"))
    if description:
        console.print(f"[dim]{description}[/dim]")
    console.print()


def print_example(key: str, examples_dict: dict, labels_dict: dict) -> None:
    """Print an example for a situation/action."""
    label = labels_dict.get(key, key)
    example = examples_dict.get(key, "")
    console.print(f"  [dim]→ {label}: {example}[/dim]")


def get_rating(prompt_text: str, default: int = 5) -> int:
    """Get a 1-10 rating from user."""
    while True:
        try:
            value = Prompt.ask(prompt_text, default=str(default))
            rating = int(value)
            if 1 <= rating <= 10:
                return rating
            console.print("[red]Please enter a number between 1 and 10.[/red]")
        except ValueError:
            console.print("[red]Please enter a valid number.[/red]")


def get_attachment_style() -> AttachmentStyle:
    """Get attachment style from user."""
    console.print("\n[bold]Attachment Style:[/bold]")
    console.print("  [1] Secure — comfortable with intimacy and independence")
    console.print("  [2] Anxious — craves closeness, worries about abandonment")
    console.print("  [3] Avoidant — values independence, uncomfortable with closeness")
    console.print("  [4] Mixed — combination, varies by situation")

    while True:
        choice = Prompt.ask("Choose (1-4)", default="1")
        mapping = {
            "1": AttachmentStyle.SECURE,
            "2": AttachmentStyle.ANXIOUS,
            "3": AttachmentStyle.AVOIDANT,
            "4": AttachmentStyle.MIXED,
        }
        if choice in mapping:
            return mapping[choice]
        console.print("[red]Please choose 1, 2, 3, or 4.[/red]")


def get_conflict_style() -> ConflictStyle:
    """Get conflict style from user."""
    console.print("\n[bold]Conflict Style:[/bold]")
    console.print("  [1] Talk it out — address issues directly and calmly")
    console.print("  [2] Need space first — cool down alone, then discuss")
    console.print("  [3] Avoid — prefer to let things go, dislike confrontation")
    console.print("  [4] Escalate — emotions run high, may say things in the heat of the moment")

    while True:
        choice = Prompt.ask("Choose (1-4)", default="1")
        mapping = {
            "1": ConflictStyle.TALK_IT_OUT,
            "2": ConflictStyle.NEED_SPACE_FIRST,
            "3": ConflictStyle.AVOID,
            "4": ConflictStyle.ESCALATE,
        }
        if choice in mapping:
            return mapping[choice]
        console.print("[red]Please choose 1, 2, 3, or 4.[/red]")


def rate_situations(
    situations: list[str],
    labels: dict,
    examples: dict,
    category_name: str,
    profile: EmotionalProfile,
    add_method: str,
) -> None:
    """Rate a list of situations interactively."""
    console.print(f"\n[bold]{category_name}[/bold]")
    console.print("Rate each 1-10 (1 = not at all, 10 = very much). Press Enter to skip.\n")

    for situation in situations:
        label = labels.get(situation, situation)
        example = examples.get(situation, "")

        console.print(f"  [cyan]{label}[/cyan]")
        if example:
            console.print(f"  [dim]   e.g., {example}[/dim]")

        # Check if already rated
        existing = None
        if add_method == "add_easy":
            for item in profile.easy_situations:
                if item.situation == situation:
                    existing = item.rating
                    break
        elif add_method == "add_hard":
            for item in profile.hard_situations:
                if item.situation == situation:
                    existing = item.rating
                    break

        default_str = f" (current: {existing})" if existing else ""
        rating_str = Prompt.ask(f"    Rating 1-10{default_str}", default="")

        if rating_str.strip():
            try:
                rating = int(rating_str)
                rating = max(1, min(10, rating))
                getattr(profile, add_method)(situation, rating)
                console.print(f"    [green]✓ Set to {rating}[/green]")
            except ValueError:
                console.print("    [yellow]Skipped (invalid number)[/yellow]")
        elif existing:
            console.print(f"    [dim]Kept at {existing}[/dim]")
        else:
            console.print("    [dim]Skipped[/dim]")


def rate_what_helps(
    helps_list: list[str],
    labels: dict,
    examples: dict,
    profile: EmotionalProfile,
) -> None:
    """Rate what-helps actions."""
    console.print("\n[bold]What Helps Me[/bold]")
    console.print("When things get hard, how much does each help? Rate 1-10. Press Enter to skip.\n")

    for action in helps_list:
        label = labels.get(action, action)
        example = examples.get(action, "")

        console.print(f"  [cyan]{label}[/cyan]")
        if example:
            console.print(f"  [dim]   e.g., {example}[/dim]")

        # Check if already rated
        existing = None
        for item in profile.what_helps:
            if item.action == action:
                existing = item.rating
                break

        default_str = f" (current: {existing})" if existing else ""
        rating_str = Prompt.ask(f"    How much this helps 1-10{default_str}", default="")

        if rating_str.strip():
            try:
                rating = int(rating_str)
                rating = max(1, min(10, rating))
                profile.add_helps(action, rating)
                console.print(f"    [green]✓ Set to {rating}[/green]")
            except ValueError:
                console.print("    [yellow]Skipped (invalid number)[/yellow]")
        elif existing:
            console.print(f"    [dim]Kept at {existing}[/dim]")
        else:
            console.print("    [dim]Skipped[/dim]")


def manage_custom_items(
    profile: EmotionalProfile,
    category: str,
    default_list: list[str],
    labels: dict,
    examples: dict,
) -> None:
    """Allow adding/removing custom items for easy/hard situations."""
    console.print(f"\n[bold]Custom {category.title()} Situations[/bold]")
    console.print("Add your own situations, or remove defaults you don't relate to.")

    while True:
        console.print("\nOptions:")
        console.print("  [a] Add a custom situation")
        console.print("  [r] Remove a situation")
        console.print("  [l] List current situations")
        console.print("  [d] Done")

        choice = Prompt.ask("Choose", default="d").lower()

        if choice == "a":
            name = Prompt.ask("  Situation name (your own words)")
            if name.strip():
                # Create a key from the name
                key = name.lower().replace(" ", "_").replace("-", "_")
                rating = get_rating(f"  Rating for '{name}' (1-10)", 5)
                if category == "easy":
                    profile.add_easy(key, rating, custom_label=name)
                else:
                    profile.add_hard(key, rating, custom_label=name)
                console.print(f"  [green]✓ Added '{name}' with rating {rating}[/green]")

        elif choice == "r":
            # List current
            items = profile.easy_situations if category == "easy" else profile.hard_situations
            if not items:
                console.print("  [dim]No situations to remove[/dim]")
                continue
            console.print("  Current situations:")
            for i, item in enumerate(items, 1):
                console.print(f"    {i}. {item.label} (rating: {item.rating})")
            idx_str = Prompt.ask("  Number to remove (or Enter to cancel)", default="")
            if idx_str.strip():
                try:
                    idx = int(idx_str) - 1
                    if 0 <= idx < len(items):
                        removed = items.pop(idx)
                        console.print(f"  [green]✓ Removed '{removed.label}'[/green]")
                    else:
                        console.print("  [red]Invalid number[/red]")
                except ValueError:
                    console.print("  [red]Invalid input[/red]")

        elif choice == "l":
            items = profile.easy_situations if category == "easy" else profile.hard_situations
            if not items:
                console.print("  [dim]No situations yet[/dim]")
            else:
                for item in items:
                    console.print(f"  • {item.label}: {item.rating}/10")

        elif choice == "d":
            break


def parse_pasted_list(profile: EmotionalProfile, category: str) -> None:
    """Parse a pasted list like 'loud_crowds:8, long_calls:6'."""
    console.print(f"\n[bold]Paste {category.title()} Situations (optional)[/bold]")
    console.print("Format: 'key:rating, key2:rating' (e.g., 'loud_crowds:8, long_calls:6')")
    console.print("Available keys:")

    if category == "easy":
        for key in DEFAULT_EASY_SITUATIONS:
            console.print(f"  • {key}")
    elif category == "hard":
        for key in DEFAULT_HARD_SITUATIONS:
            console.print(f"  • {key}")
    elif category == "helps":
        for key in DEFAULT_WHAT_HELPS:
            console.print(f"  • {key}")

    text = Prompt.ask("Paste list (or Enter to skip)", default="")
    if text.strip():
        parsed = profile.parse_pasted_list(text, category)  # type: ignore
        for key, rating in parsed:
            if category == "easy":
                profile.add_easy(key, rating)
            elif category == "hard":
                profile.add_hard(key, rating)
            elif category == "helps":
                profile.add_helps(key, rating)
        console.print(f"  [green]✓ Parsed {len(parsed)} items[/green]")


def print_summary(profile: EmotionalProfile) -> None:
    """Print a summary of the emotional profile."""
    console.print()
    console.print(Panel.fit("[bold green]Emotional Profile Summary[/bold green]", border_style="green"))

    # Personality
    console.print("\n[bold]Personality (Big Five, 0-10):[/bold]")
    p = profile.personality
    table = Table(show_header=False, box=None)
    table.add_column("Trait", style="cyan")
    table.add_column("Score", justify="right")
    table.add_row("Openness", str(p.openness))
    table.add_row("Conscientiousness", str(p.conscientiousness))
    table.add_row("Extraversion", str(p.extraversion))
    table.add_row("Agreeableness", str(p.agreeableness))
    table.add_row("Neuroticism (sensitivity)", str(p.neuroticism))
    console.print(table)
    console.print(f"  Attachment: [cyan]{p.attachment_style.value}[/cyan]")
    console.print(f"  Conflict style: [cyan]{p.conflict_style.value}[/cyan]")

    # Social energy
    console.print("\n[bold]Social Energy:[/bold]")
    se = profile.social_energy
    console.print(f"  Time with people feels good: {se.time_with_people_feels_good}/10")
    console.print(f"  Alone time needed: {se.alone_time_needed}/10")
    console.print(f"  Meet frequency preference: {se.meet_frequency}/10")

    # Easy situations
    console.print("\n[bold]Things I Find Easy (energy-giving):[/bold]")
    if profile.easy_situations:
        for item in profile.easy_situations:
            console.print(f"  • {item.label}: {item.rating}/10")
    else:
        console.print("  [dim](none set)[/dim]")

    # Hard situations
    console.print("\n[bold]Things I Find Hard (draining):[/bold]")
    if profile.hard_situations:
        for item in profile.hard_situations:
            console.print(f"  • {item.label}: {item.rating}/10")
    else:
        console.print("  [dim](none set)[/dim]")

    # What helps
    console.print("\n[bold]What Helps Me:[/bold]")
    if profile.what_helps:
        for item in profile.what_helps:
            console.print(f"  • {item.label}: {item.rating}/10")
    else:
        console.print("  [dim](none set)[/dim]")

    if profile.notes:
        console.print(f"\n[bold]Notes:[/bold] {profile.notes}")


def load_existing_profile(profile_path: Path) -> tuple[UserProfile | None, EmotionalProfile | None]:
    """Load existing taste and emotional profiles."""
    taste_profile = None
    emotional_profile = None

    if profile_path.exists():
        with open(profile_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Load taste profile
        if "games" in data or "movies" in data or "artists" in data:
            try:
                taste_profile = UserProfile.model_validate(data)
            except Exception:
                pass

        # Load emotional profile if present
        if "personality" in data or "social_energy" in data or "easy_situations" in data:
            try:
                emotional_profile = EmotionalProfile.model_validate(data)
            except Exception:
                pass

    return taste_profile, emotional_profile


def merge_profiles(taste_profile: UserProfile, emotional_profile: EmotionalProfile) -> dict:
    """Merge taste and emotional profiles into unified JSON."""
    result = taste_profile.model_dump(mode="json")
    # Add emotional fields
    result.update(emotional_profile.model_dump(mode="json", exclude={"user_id"}))
    return result


@app.command()
def emotional_wizard(
    profile: Annotated[Path, typer.Option("--profile", "-p", help="Path to profile JSON (will be created/updated)")],
    name: Annotated[str | None, typer.Option("--name", "-n", help="Your display name")] = None,
) -> None:
    """
    Interactive emotional profile wizard.

    Walkthrough:
    1. Personality (Big Five, attachment style, conflict style)
    2. Social energy preferences
    3. Things you find easy (energy-giving situations)
    4. Things you find hard (draining situations)
    5. What helps you when things get hard
    6. Summary and save

    Supports pasted lists: 'loud_crowds:8, long_calls:6'
    """
    console.print(Panel.fit(
        "[bold]Welcome to the Frequency Emotional Profile Wizard[/bold]\n\n"
        "This helps build a picture of what gives you energy, what drains you,\n"
        "and what helps when things get tough. No diagnoses — just your experience.\n"
        "Everything is optional; skip anything that doesn't feel right.",
        border_style="cyan",
    ))

    profile_path = Path(profile)

    # Load existing profiles
    taste_profile, existing_emotional = load_existing_profile(profile_path)

    if existing_emotional:
        console.print(f"\n[green]Found existing emotional profile for {existing_emotional.user_id}[/green]")
        emotional_profile = existing_emotional
    else:
        user_id = taste_profile.user_id if taste_profile else (name or "user").lower().replace(" ", "_")
        emotional_profile = EmotionalProfile(user_id=user_id)

    # Update display name if provided
    if name and taste_profile:
        taste_profile.display_name = name
    elif name and not taste_profile:
        # Create minimal taste profile
        from frequency.models import UserProfile
        taste_profile = UserProfile(user_id=emotional_profile.user_id, display_name=name)

    # 1. Personality
    print_section("1. Personality", "Big Five traits (0-10), attachment style, conflict style")

    p = emotional_profile.personality
    console.print("[dim]Rate each trait 0-10. 5 is neutral/average.[/dim]\n")

    p.openness = get_rating("  Openness to experience (curious, creative, open to new things)", p.openness)
    p.conscientiousness = get_rating("  Conscientiousness (organized, disciplined, reliable)", p.conscientiousness)
    p.extraversion = get_rating("  Extraversion (outgoing, energetic, social)", p.extraversion)
    p.agreeableness = get_rating("  Agreeableness (cooperative, trusting, compassionate)", p.agreeableness)
    p.neuroticism = get_rating("  Neuroticism / emotional sensitivity (anxious, moody, reactive)", p.neuroticism)

    p.attachment_style = get_attachment_style()
    p.conflict_style = get_conflict_style()

    # 2. Social Energy
    print_section("2. Social Energy", "How much social time feels good, how much alone time you need")

    se = emotional_profile.social_energy
    se.time_with_people_feels_good = get_rating(
        "  How much time with people feels good (1-10)", se.time_with_people_feels_good
    )
    se.alone_time_needed = get_rating(
        "  How much alone time you need to recharge (1-10)", se.alone_time_needed
    )
    se.meet_frequency = get_rating(
        "  How often you like to meet people / go on dates (1-10)", se.meet_frequency
    )

    # 3. Things I Find Easy
    print_section("3. Things I Find Easy", "Situations that give you energy or comfort")
    rate_situations(
        DEFAULT_EASY_SITUATIONS,
        EASY_SITUATION_LABELS,
        EASY_SITUATION_EXAMPLES,
        "Easy Situations (Defaults)",
        emotional_profile,
        "add_easy",
    )
    parse_pasted_list(emotional_profile, "easy")
    manage_custom_items(emotional_profile, "easy", DEFAULT_EASY_SITUATIONS, EASY_SITUATION_LABELS, EASY_SITUATION_EXAMPLES)

    # 4. Things I Find Hard
    print_section("4. Things I Find Hard", "Situations that drain you or feel awkward")
    rate_situations(
        DEFAULT_HARD_SITUATIONS,
        HARD_SITUATION_LABELS,
        HARD_SITUATION_EXAMPLES,
        "Hard Situations (Defaults)",
        emotional_profile,
        "add_hard",
    )
    parse_pasted_list(emotional_profile, "hard")
    manage_custom_items(emotional_profile, "hard", DEFAULT_HARD_SITUATIONS, HARD_SITUATION_LABELS, HARD_SITUATION_EXAMPLES)

    # 5. What Helps Me
    print_section("5. What Helps Me", "What a partner can do when things get hard")
    rate_what_helps(DEFAULT_WHAT_HELPS, WHAT_HELPS_LABELS, WHAT_HELPS_EXAMPLES, emotional_profile)
    parse_pasted_list(emotional_profile, "helps")

    # 6. Notes
    print_section("6. Additional Notes (Optional)")
    console.print("Anything else you'd like to note in your own words?")
    notes = Prompt.ask("  Notes (or Enter to skip)", default="")
    if notes.strip():
        emotional_profile.notes = notes

    # Summary
    print_summary(emotional_profile)

    # Confirm and save
    console.print()
    if Confirm.ask("\n[bold]Save this emotional profile?[/bold]", default=True):
        if taste_profile:
            # Merge and save unified profile
            merged = merge_profiles(taste_profile, emotional_profile)
            with open(profile_path, "w", encoding="utf-8") as f:
                json.dump(merged, f, indent=2, default=str)
            console.print(f"\n[bold green]✓ Unified profile saved to {profile_path}[/bold green]")
        else:
            # Save emotional profile only
            with open(profile_path, "w", encoding="utf-8") as f:
                json.dump(emotional_profile.model_dump(mode="json"), f, indent=2, default=str)
            console.print(f"\n[bold green]✓ Emotional profile saved to {profile_path}[/bold green]")
    else:
        console.print("\n[yellow]Not saved.[/yellow]")


@app.command()
def add_easy(
    profile: Annotated[Path, typer.Argument(help="Path to profile JSON")],
    situation: Annotated[str, typer.Argument(help="Situation key or custom name")],
    rating: Annotated[int, typer.Argument(help="Rating 1-10")],
    custom_label: Annotated[str | None, typer.Option("--label", "-l", help="Custom label for display")] = None,
) -> None:
    """Add an easy situation to an existing profile."""
    profile_path = Path(profile)
    with open(profile_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Ensure emotional profile structure exists
    if "easy_situations" not in data:
        data["easy_situations"] = []

    # Check if already exists
    for item in data["easy_situations"]:
        if item.get("situation") == situation:
            item["rating"] = max(1, min(10, rating))
            if custom_label:
                item["custom_label"] = custom_label
            break
    else:
        new_item = {"situation": situation, "rating": max(1, min(10, rating))}
        if custom_label:
            new_item["custom_label"] = custom_label
        data["easy_situations"].append(new_item)

    data["updated_at"] = datetime.now().isoformat()

    with open(profile_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)

    console.print(f"[green]✓ Added/updated easy situation '{situation}' with rating {rating}[/green]")


@app.command()
def add_hard(
    profile: Annotated[Path, typer.Argument(help="Path to profile JSON")],
    situation: Annotated[str, typer.Argument(help="Situation key or custom name")],
    rating: Annotated[int, typer.Argument(help="Rating 1-10")],
    custom_label: Annotated[str | None, typer.Option("--label", "-l", help="Custom label for display")] = None,
) -> None:
    """Add a hard situation to an existing profile."""
    profile_path = Path(profile)
    with open(profile_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if "hard_situations" not in data:
        data["hard_situations"] = []

    for item in data["hard_situations"]:
        if item.get("situation") == situation:
            item["rating"] = max(1, min(10, rating))
            if custom_label:
                item["custom_label"] = custom_label
            break
    else:
        new_item = {"situation": situation, "rating": max(1, min(10, rating))}
        if custom_label:
            new_item["custom_label"] = custom_label
        data["hard_situations"].append(new_item)

    data["updated_at"] = datetime.now().isoformat()

    with open(profile_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)

    console.print(f"[green]✓ Added/updated hard situation '{situation}' with rating {rating}[/green]")


@app.command()
def add_helps(
    profile: Annotated[Path, typer.Argument(help="Path to profile JSON")],
    action: Annotated[str, typer.Argument(help="Action key (e.g., give_me_space)")],
    rating: Annotated[int, typer.Argument(help="Rating 1-10")],
) -> None:
    """Add a what-helps action to an existing profile."""
    profile_path = Path(profile)
    with open(profile_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if "what_helps" not in data:
        data["what_helps"] = []

    for item in data["what_helps"]:
        if item.get("action") == action:
            item["rating"] = max(1, min(10, rating))
            break
    else:
        data["what_helps"].append({"action": action, "rating": max(1, min(10, rating))})

    data["updated_at"] = datetime.now().isoformat()

    with open(profile_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)

    console.print(f"[green]✓ Added/updated what-helps '{action}' with rating {rating}[/green]")


@app.command()
def remove(
    profile: Annotated[Path, typer.Argument(help="Path to profile JSON")],
    category: Annotated[str, typer.Argument(help="Category: easy, hard, or helps")],
    key: Annotated[str, typer.Argument(help="Situation/action key to remove")],
) -> None:
    """Remove an item from an emotional profile."""
    profile_path = Path(profile)
    with open(profile_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    field_map = {"easy": "easy_situations", "hard": "hard_situations", "helps": "what_helps"}
    key_field = {"easy": "situation", "hard": "situation", "helps": "action"}

    if category not in field_map:
        console.print("[red]Category must be 'easy', 'hard', or 'helps'[/red]")
        raise typer.Exit(1)

    field = field_map[category]
    kfield = key_field[category]

    if field in data:
        data[field] = [item for item in data[field] if item.get(kfield) != key]
        data["updated_at"] = datetime.now().isoformat()

        with open(profile_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)

        console.print(f"[green]✓ Removed {category} item '{key}'[/green]")
    else:
        console.print(f"[yellow]No {category} items found[/yellow]")


@app.command()
def show(
    profile: Annotated[Path, typer.Argument(help="Path to profile JSON")],
) -> None:
    """Display an emotional profile summary."""
    profile_path = Path(profile)
    with open(profile_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Try to load as EmotionalProfile
    try:
        emotional_profile = EmotionalProfile.model_validate(data)
        print_summary(emotional_profile)
    except Exception as e:
        console.print(f"[red]Could not load emotional profile: {e}[/red]")


if __name__ == "__main__":
    app()
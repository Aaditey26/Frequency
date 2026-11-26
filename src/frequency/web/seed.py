"""
Demo user seeding for the Swipe Matcher.

Creates ~30 realistic demo users with varied tastes across all 11 categories.
"""

from __future__ import annotations

from typing import Any

from ..models import (
    AffinityLevel,
    AlbumItem,
    ArtistItem,
    AudioFeatures,
    BookItem,
    GameItem,
    HobbyItem,
    InterestItem,
    MovieItem,
    OTTItem,
    SongItem,
    TVSeriesItem,
    UserProfile,
    YouTubeChannelItem,
)
from .service import SwipeService


# Demo user data - varied tastes across categories
DEMO_USERS = [
    {
        "user_id": "demo_alex",
        "display_name": "Alex 🎮",
        "games": [
            {"name": "Hades", "affinity": "obsessed"},
            {"name": "Elden Ring", "affinity": "enthusiast"},
            {"name": "Disco Elysium", "affinity": "enthusiast"},
            {"name": "Baldur's Gate 3", "affinity": "regular"},
            {"name": "The Witcher 3", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Everything Everywhere All At Once", "affinity": "obsessed"},
            {"name": "The Matrix", "affinity": "enthusiast"},
            {"name": "Inception", "affinity": "enthusiast"},
            {"name": "Parasite", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Severance", "affinity": "obsessed"},
            {"name": "Black Mirror", "affinity": "enthusiast"},
            {"name": "The Last of Us", "affinity": "regular"},
        ],
        "books": [
            {"name": "Project Hail Mary", "affinity": "enthusiast"},
            {"name": "Dune", "affinity": "enthusiast"},
            {"name": "The Three-Body Problem", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Radiohead", "affinity": "obsessed"},
            {"name": "Pink Floyd", "affinity": "enthusiast"},
            {"name": "Tame Impala", "affinity": "enthusiast"},
            {"name": "King Gizzard", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Paranoid Android | Radiohead", "affinity": "obsessed"},
            {"name": "Time | Pink Floyd", "affinity": "enthusiast"},
            {"name": "The Less I Know The Better | Tame Impala", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Indie Games", "affinity": "enthusiast"},
            {"name": "Sci-Fi", "affinity": "enthusiast"},
            {"name": "Mechanical Keyboards", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Gaming", "affinity": "obsessed"},
            {"name": "Keyboard Building", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_sarah",
        "display_name": "Sarah 🎵",
        "games": [
            {"name": "Stardew Valley", "affinity": "enthusiast"},
            {"name": "Animal Crossing", "affinity": "enthusiast"},
            {"name": "Celeste", "affinity": "regular"},
        ],
        "movies": [
            {"name": "La La Land", "affinity": "obsessed"},
            {"name": "Whiplash", "affinity": "enthusiast"},
            {"name": "Begin Again", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Ted Lasso", "affinity": "enthusiast"},
            {"name": "Schitt's Creek", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Taylor Swift", "affinity": "obsessed"},
            {"name": "Phoebe Bridgers", "affinity": "enthusiast"},
            {"name": "Mitski", "affinity": "enthusiast"},
            {"name": "Lorde", "affinity": "regular"},
        ],
        "songs": [
            {"name": "All Too Well (10 Minute Version) | Taylor Swift", "affinity": "obsessed"},
            {"name": "Motion Sickness | Phoebe Bridgers", "affinity": "enthusiast"},
            {"name": "Nobody | Mitski", "affinity": "enthusiast"},
        ],
        "albums": [
            {"name": "Folklore | Taylor Swift", "affinity": "obsessed"},
            {"name": "Punisher | Phoebe Bridgers", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Songwriting", "affinity": "enthusiast"},
            {"name": "Concerts", "affinity": "enthusiast"},
            {"name": "Vinyl Collection", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Guitar", "affinity": "enthusiast"},
            {"name": "Journaling", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_marcus",
        "display_name": "Marcus 🏀",
        "games": [
            {"name": "NBA 2K24", "affinity": "enthusiast"},
            {"name": "FIFA 24", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Creed", "affinity": "enthusiast"},
            {"name": "Space Jam", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "The Last Dance", "affinity": "obsessed"},
            {"name": "Cobra Kai", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Drake", "affinity": "enthusiast"},
            {"name": "Kendrick Lamar", "affinity": "enthusiast"},
            {"name": "J. Cole", "affinity": "regular"},
        ],
        "songs": [
            {"name": "God's Plan | Drake", "affinity": "enthusiast"},
            {"name": "HUMBLE. | Kendrick Lamar", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Basketball", "affinity": "obsessed"},
            {"name": "Sneakers", "affinity": "enthusiast"},
            {"name": "Fitness", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Basketball", "affinity": "obsessed"},
            {"name": "Weightlifting", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_priya",
        "display_name": "Priya 📚",
        "games": [
            {"name": "Civilization VI", "affinity": "enthusiast"},
            {"name": "Crusader Kings III", "affinity": "regular"},
        ],
        "movies": [
            {"name": "The Grand Budapest Hotel", "affinity": "enthusiast"},
            {"name": "Amélie", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "The Crown", "affinity": "enthusiast"},
            {"name": "Downton Abbey", "affinity": "regular"},
        ],
        "books": [
            {"name": "The Seven Husbands of Evelyn Hugo", "affinity": "obsessed"},
            {"name": "Circe", "affinity": "enthusiast"},
            {"name": "A Court of Thorns and Roses", "affinity": "enthusiast"},
            {"name": "The Invisible Life of Addie LaRue", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Hozier", "affinity": "enthusiast"},
            {"name": "Florence + The Machine", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Take Me To Church | Hozier", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Fantasy Novels", "affinity": "obsessed"},
            {"name": "Romance Books", "affinity": "enthusiast"},
            {"name": "Mythology", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Reading", "affinity": "obsessed"},
            {"name": "Creative Writing", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_james",
        "display_name": "James 🎬",
        "games": [],
        "movies": [
            {"name": "Parasite", "affinity": "obsessed"},
            {"name": "Oldboy", "affinity": "enthusiast"},
            {"name": "The Handmaiden", "affinity": "enthusiast"},
            {"name": "Burning", "affinity": "regular"},
            {"name": "Memories of Murder", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Squid Game", "affinity": "enthusiast"},
            {"name": "Pachinko", "affinity": "regular"},
        ],
        "books": [
            {"name": "Pachinko", "affinity": "enthusiast"},
        ],
        "artists": [
            {"name": "BTS", "affinity": "enthusiast"},
            {"name": "IU", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Spring Day | BTS", "affinity": "enthusiast"},
        ],
        "youtube_channels": [
            {"name": "Every Frame a Painting", "affinity": "enthusiast"},
            {"name": "Nerdwriter1", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Korean Cinema", "affinity": "obsessed"},
            {"name": "Film Theory", "affinity": "enthusiast"},
        ],
        "hobbies": [],
    },
    {
        "user_id": "demo_elena",
        "display_name": "Elena 🎨",
        "games": [
            {"name": "Journey", "affinity": "enthusiast"},
            {"name": "Gris", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Spirited Away", "affinity": "obsessed"},
            {"name": "Your Name", "affinity": "enthusiast"},
            {"name": "The Secret World of Arrietty", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Joe Hisaishi", "affinity": "obsessed"},
            {"name": "Ryuichi Sakamoto", "affinity": "enthusiast"},
        ],
        "songs": [
            {"name": "One Summer's Day | Joe Hisaishi", "affinity": "obsessed"},
        ],
        "interests": [
            {"name": "Animation", "affinity": "obsessed"},
            {"name": "Digital Art", "affinity": "enthusiast"},
            {"name": "Studio Ghibli", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Digital Illustration", "affinity": "enthusiast"},
            {"name": "Watercolor", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_raj",
        "display_name": "Raj 💻",
        "games": [
            {"name": "Factorio", "affinity": "obsessed"},
            {"name": "Satisfactory", "affinity": "enthusiast"},
            {"name": "Dyson Sphere Program", "affinity": "enthusiast"},
            {"name": "Minecraft", "affinity": "regular"},
        ],
        "movies": [
            {"name": "The Social Network", "affinity": "enthusiast"},
            {"name": "Ex Machina", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Silicon Valley", "affinity": "enthusiast"},
            {"name": "Mr. Robot", "affinity": "regular"},
        ],
        "books": [
            {"name": "Clean Code", "affinity": "regular"},
            {"name": "Designing Data-Intensive Applications", "affinity": "regular"},
        ],
        "youtube_channels": [
            {"name": "Fireship", "affinity": "enthusiast"},
            {"name": "Computerphile", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Daft Punk", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Programming", "affinity": "obsessed"},
            {"name": "System Design", "affinity": "enthusiast"},
            {"name": "Open Source", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Coding Side Projects", "affinity": "enthusiast"},
            {"name": "Mechanical Keyboards", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_lisa",
        "display_name": "Lisa 🌿",
        "games": [
            {"name": "Animal Crossing: New Horizons", "affinity": "obsessed"},
            {"name": "Stardew Valley", "affinity": "enthusiast"},
        ],
        "movies": [
            {"name": "My Neighbor Totoro", "affinity": "enthusiast"},
            {"name": "The Secret Garden", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Gardener's World", "affinity": "regular"},
        ],
        "books": [
            {"name": "Braiding Sweetgrass", "affinity": "enthusiast"},
            {"name": "The Hidden Life of Trees", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Bon Iver", "affinity": "enthusiast"},
            {"name": "Sufjan Stevens", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Gardening", "affinity": "obsessed"},
            {"name": "Sustainability", "affinity": "enthusiast"},
            {"name": "Birdwatching", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Gardening", "affinity": "obsessed"},
            {"name": "Composting", "affinity": "regular"},
            {"name": "Hiking", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_kenji",
        "display_name": "Kenji 🍜",
        "games": [
            {"name": "Persona 5 Royal", "affinity": "obsessed"},
            {"name": "Final Fantasy XIV", "affinity": "enthusiast"},
            {"name": "Dragon Quest XI", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Your Name", "affinity": "enthusiast"},
            {"name": "A Silent Voice", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Attack on Titan", "affinity": "enthusiast"},
            {"name": "Frieren", "affinity": "regular"},
        ],
        "books": [
            {"name": "One Piece (Manga)", "affinity": "enthusiast"},
        ],
        "artists": [
            {"name": "YOASOBI", "affinity": "enthusiast"},
            {"name": "Official HIGE DANDism", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Idol | YOASOBI", "affinity": "enthusiast"},
        ],
        "youtube_channels": [
            {"name": "Gigguk", "affinity": "regular"},
        ],
        "interests": [
            {"name": "JRPGs", "affinity": "obsessed"},
            {"name": "Anime", "affinity": "enthusiast"},
            {"name": "Japanese Culture", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Gaming", "affinity": "enthusiast"},
        ],
    },
    {
        "user_id": "demo_maria",
        "display_name": "Maria 💃",
        "games": [
            {"name": "Just Dance 2024", "affinity": "enthusiast"},
        ],
        "movies": [
            {"name": "Mamma Mia!", "affinity": "enthusiast"},
            {"name": "La La Land", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Dancing with the Stars", "affinity": "regular"},
        ],
        "artists": [
            {"name": "ABBA", "affinity": "enthusiast"},
            {"name": "Gloria Estefan", "affinity": "regular"},
            {"name": "Shakira", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Dancing Queen | ABBA", "affinity": "enthusiast"},
            {"name": "Hips Don't Lie | Shakira", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Latin Dance", "affinity": "obsessed"},
            {"name": "Fitness", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Salsa Dancing", "affinity": "obsessed"},
            {"name": "Bachata", "affinity": "enthusiast"},
            {"name": "Yoga", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_oliver",
        "display_name": "Oliver 🎸",
        "games": [
            {"name": "Guitar Hero III", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Almost Famous", "affinity": "enthusiast"},
            {"name": "School of Rock", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Led Zeppelin", "affinity": "obsessed"},
            {"name": "The Beatles", "affinity": "enthusiast"},
            {"name": "Pink Floyd", "affinity": "enthusiast"},
            {"name": "Queen", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Stairway to Heaven | Led Zeppelin", "affinity": "obsessed"},
            {"name": "Bohemian Rhapsody | Queen", "affinity": "enthusiast"},
            {"name": "Free Bird | Lynyrd Skynyrd", "affinity": "regular"},
        ],
        "albums": [
            {"name": "Led Zeppelin IV | Led Zeppelin", "affinity": "obsessed"},
            {"name": "The Dark Side of the Moon | Pink Floyd", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Classic Rock", "affinity": "obsessed"},
            {"name": "Vinyl Records", "affinity": "enthusiast"},
            {"name": "Guitar Gear", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Guitar", "affinity": "enthusiast"},
            {"name": "Vinyl Collecting", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_chen",
        "display_name": "Chen 🏮",
        "games": [
            {"name": "Mahjong Soul", "affinity": "enthusiast"},
            {"name": "Genshin Impact", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Crouching Tiger, Hidden Dragon", "affinity": "enthusiast"},
            {"name": "In the Mood for Love", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "The Untamed", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Jay Chou", "affinity": "enthusiast"},
            {"name": "Faye Wong", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Chrysanthemum Terrace | Jay Chou", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Chinese History", "affinity": "regular"},
            {"name": "Tea Culture", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Mahjong", "affinity": "enthusiast"},
            {"name": "Calligraphy", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_zoe",
        "display_name": "Zoe 🧪",
        "games": [
            {"name": "Kerbal Space Program", "affinity": "enthusiast"},
            {"name": "Universe Sandbox", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Interstellar", "affinity": "obsessed"},
            {"name": "The Martian", "affinity": "enthusiast"},
            {"name": "Apollo 13", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Cosmos", "affinity": "enthusiast"},
            {"name": "For All Mankind", "affinity": "regular"},
        ],
        "books": [
            {"name": "A Brief History of Time", "affinity": "enthusiast"},
            {"name": "The Feynman Lectures", "affinity": "regular"},
        ],
        "youtube_channels": [
            {"name": "Veritasium", "affinity": "obsessed"},
            {"name": "Kurzgesagt", "affinity": "enthusiast"},
            {"name": "PBS Space Time", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Vangelis", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Physics", "affinity": "obsessed"},
            {"name": "Astronomy", "affinity": "enthusiast"},
            {"name": "Space Exploration", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Stargazing", "affinity": "regular"},
            {"name": "Model Rockets", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_finn",
        "display_name": "Finn 🏕️",
        "games": [
            {"name": "The Long Dark", "affinity": "enthusiast"},
            {"name": "Firewatch", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Into the Wild", "affinity": "enthusiast"},
            {"name": "The Revenant", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Alone", "affinity": "regular"},
        ],
        "books": [
            {"name": "Wild", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Bon Iver", "affinity": "enthusiast"},
            {"name": "Fleet Foxes", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Backpacking", "affinity": "obsessed"},
            {"name": "Nature Photography", "affinity": "enthusiast"},
            {"name": "Minimalism", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Backpacking", "affinity": "obsessed"},
            {"name": "Camping", "affinity": "enthusiast"},
            {"name": "Photography", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_nina",
        "display_name": "Nina 🍰",
        "games": [
            {"name": "Cooking Simulator", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Julie & Julia", "affinity": "enthusiast"},
            {"name": "Ratatouille", "affinity": "enthusiast"},
        ],
        "tv_series": [
            {"name": "The Great British Bake Off", "affinity": "obsessed"},
            {"name": "Chef's Table", "affinity": "enthusiast"},
        ],
        "books": [
            {"name": "Salt, Fat, Acid, Heat", "affinity": "enthusiast"},
        ],
        "youtube_channels": [
            {"name": "Binging with Babish", "affinity": "enthusiast"},
            {"name": "Bon Appétit", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Baking", "affinity": "obsessed"},
            {"name": "Cooking", "affinity": "enthusiast"},
            {"name": "Food Science", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Baking", "affinity": "obsessed"},
            {"name": "Recipe Development", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_diego",
        "display_name": "Diego 🎮🎸",
        "games": [
            {"name": "Metal Gear Solid V", "affinity": "enthusiast"},
            {"name": "Devil May Cry 5", "affinity": "regular"},
        ],
        "movies": [
            {"name": "John Wick", "affinity": "enthusiast"},
            {"name": "Baby Driver", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Metallica", "affinity": "obsessed"},
            {"name": "Megadeth", "affinity": "enthusiast"},
            {"name": "Slayer", "affinity": "regular"},
            {"name": "Guns N' Roses", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Master of Puppets | Metallica", "affinity": "obsessed"},
            {"name": "Holy Wars... | Megadeth", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Heavy Metal", "affinity": "obsessed"},
            {"name": "Action Games", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Drums", "affinity": "enthusiast"},
        ],
    },
    {
        "user_id": "demo_aisha",
        "display_name": "Aisha 📸",
        "games": [],
        "movies": [
            {"name": "The Grand Budapest Hotel", "affinity": "enthusiast"},
            {"name": "Amélie", "affinity": "enthusiast"},
        ],
        "tv_series": [
            {"name": "Abstract: The Art of Design", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Khruangbin", "affinity": "enthusiast"},
            {"name": "Men I Trust", "affinity": "regular"},
        ],
        "youtube_channels": [
            {"name": "Peter McKinnon", "affinity": "enthusiast"},
            {"name": "Sean Tucker", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Street Photography", "affinity": "obsessed"},
            {"name": "Film Photography", "affinity": "enthusiast"},
            {"name": "Design", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Photography", "affinity": "obsessed"},
            {"name": "Film Developing", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_tom",
        "display_name": "Tom 🚀",
        "games": [
            {"name": "Elite Dangerous", "affinity": "enthusiast"},
            {"name": "Star Citizen", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Interstellar", "affinity": "obsessed"},
            {"name": "2001: A Space Odyssey", "affinity": "enthusiast"},
            {"name": "Gravity", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "The Expanse", "affinity": "obsessed"},
            {"name": "For All Mankind", "affinity": "enthusiast"},
        ],
        "books": [
            {"name": "The Expanse series", "affinity": "enthusiast"},
            {"name": "Project Hail Mary", "affinity": "regular"},
        ],
        "youtube_channels": [
            {"name": "Scott Manley", "affinity": "enthusiast"},
            {"name": "Everyday Astronaut", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Space Exploration", "affinity": "obsessed"},
            {"name": "Rocketry", "affinity": "enthusiast"},
            {"name": "Hard Sci-Fi", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Kerbal Space Program", "affinity": "enthusiast"},
        ],
    },
    {
        "user_id": "demo_luna",
        "display_name": "Luna 🌙",
        "games": [
            {"name": "Dream Daddy", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Moonlight", "affinity": "enthusiast"},
            {"name": "Call Me By Your Name", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Heartstopper", "affinity": "enthusiast"},
            {"name": "Our Flag Means Death", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Girl in Red", "affinity": "enthusiast"},
            {"name": "Clairo", "affinity": "regular"},
            {"name": "Beabadoobee", "affinity": "regular"},
        ],
        "songs": [
            {"name": "I Wanna Be Your Girlfriend | Girl in Red", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "LGBTQ+ Media", "affinity": "enthusiast"},
            {"name": "Indie Pop", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Journaling", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_omar",
        "display_name": "Omar 🏎️",
        "games": [
            {"name": "Forza Horizon 5", "affinity": "enthusiast"},
            {"name": "Gran Turismo 7", "affinity": "regular"},
            {"name": "Assetto Corsa", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Ford v Ferrari", "affinity": "enthusiast"},
            {"name": "Rush", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Drive to Survive", "affinity": "enthusiast"},
        ],
        "youtube_channels": [
            {"name": "Donut Media", "affinity": "enthusiast"},
            {"name": "Engineering Explained", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Cars", "affinity": "obsessed"},
            {"name": "Racing", "affinity": "enthusiast"},
            {"name": "Car Modification", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Sim Racing", "affinity": "enthusiast"},
            {"name": "Car Meets", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_yuki",
        "display_name": "Yuki 🎌",
        "games": [
            {"name": "Elden Ring", "affinity": "enthusiast"},
            {"name": "Dark Souls III", "affinity": "regular"},
            {"name": "Sekiro", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Seven Samurai", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Vinland Saga", "affinity": "enthusiast"},
            {"name": "Attack on Titan", "affinity": "regular"},
        ],
        "books": [
            {"name": "Berserk (Manga)", "affinity": "enthusiast"},
            {"name": "Vagabond (Manga)", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Linked Horizon", "affinity": "regular"},
        ],
        "interests": [
            {"name": "FromSoftware Games", "affinity": "enthusiast"},
            {"name": "Seinen Manga", "affinity": "regular"},
        ],
        "hobbies": [],
    },
    {
        "user_id": "demo_zoe2",
        "display_name": "Zoe K. 🎹",
        "games": [],
        "movies": [
            {"name": "The Piano", "affinity": "enthusiast"},
        ],
        "artists": [
            {"name": "Ludovico Einaudi", "affinity": "obsessed"},
            {"name": "Yiruma", "affinity": "enthusiast"},
            {"name": "Max Richter", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Nuvole Bianche | Ludovico Einaudi", "affinity": "obsessed"},
            {"name": "River Flows In You | Yiruma", "affinity": "enthusiast"},
        ],
        "albums": [
            {"name": "Divenire | Ludovico Einaudi", "affinity": "obsessed"},
        ],
        "interests": [
            {"name": "Classical Piano", "affinity": "obsessed"},
            {"name": "Ambient Music", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Piano", "affinity": "obsessed"},
            {"name": "Composition", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_liam",
        "display_name": "Liam 🏃",
        "games": [],
        "movies": [
            {"name": "Chariots of Fire", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Tour de France", "affinity": "regular"},
        ],
        "artists": [
            {"name": "The Prodigy", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Running", "affinity": "obsessed"},
            {"name": "Marathons", "affinity": "enthusiast"},
            {"name": "Cycling", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Running", "affinity": "obsessed"},
            {"name": "Cycling", "affinity": "regular"},
            {"name": "Triathlon Training", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_sofia",
        "display_name": "Sofia 🧶",
        "games": [
            {"name": "Cozy Grove", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Little Women", "affinity": "enthusiast"},
        ],
        "tv_series": [
            {"name": "Gilmore Girls", "affinity": "enthusiast"},
        ],
        "books": [
            {"name": "The Thursday Murder Club", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Norah Jones", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Knitting", "affinity": "obsessed"},
            {"name": "Crochet", "affinity": "enthusiast"},
            {"name": "Cozy Mysteries", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "Knitting", "affinity": "obsessed"},
            {"name": "Crochet", "affinity": "enthusiast"},
            {"name": "Cross-stitch", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_kai",
        "display_name": "Kai 🏄",
        "games": [],
        "movies": [
            {"name": "The Endless Summer", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Jack Johnson", "affinity": "enthusiast"},
            {"name": "Ben Harper", "affinity": "regular"},
        ],
        "songs": [
            {"name": "Better Together | Jack Johnson", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Surfing", "affinity": "obsessed"},
            {"name": "Ocean Conservation", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Surfing", "affinity": "obsessed"},
            {"name": "Beach Cleanup", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_maya",
        "display_name": "Maya 🤖",
        "games": [
            {"name": "Horizon Zero Dawn", "affinity": "enthusiast"},
            {"name": "Detroit: Become Human", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Ex Machina", "affinity": "obsessed"},
            {"name": "Her", "affinity": "enthusiast"},
            {"name": "Blade Runner 2049", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Westworld", "affinity": "enthusiast"},
            {"name": "Black Mirror", "affinity": "regular"},
        ],
        "books": [
            {"name": "Neuromancer", "affinity": "regular"},
        ],
        "youtube_channels": [
            {"name": "Two Minute Papers", "affinity": "enthusiast"},
            {"name": "Lex Fridman", "affinity": "regular"},
        ],
        "interests": [
            {"name": "AI/ML", "affinity": "obsessed"},
            {"name": "Robotics", "affinity": "enthusiast"},
            {"name": "Transhumanism", "affinity": "regular"},
        ],
        "hobbies": [
            {"name": "ML Side Projects", "affinity": "enthusiast"},
        ],
    },
    {
        "user_id": "demo_ivan",
        "display_name": "Ivan ♟️",
        "games": [
            {"name": "Chess.com", "affinity": "obsessed"},
            {"name": "Civilization VI", "affinity": "regular"},
        ],
        "movies": [
            {"name": "Searching for Bobby Fischer", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "The Queen's Gambit", "affinity": "enthusiast"},
        ],
        "books": [
            {"name": "My Great Predecessors", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Chess", "affinity": "obsessed"},
            {"name": "Strategy Games", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Chess", "affinity": "obsessed"},
            {"name": "Puzzle Solving", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_aria",
        "display_name": "Aria 🎭",
        "games": [],
        "movies": [
            {"name": "The Phantom of the Opera", "affinity": "enthusiast"},
            {"name": "Les Misérables (2012)", "affinity": "regular"},
        ],
        "tv_series": [
            {"name": "Glee", "affinity": "regular"},
        ],
        "artists": [
            {"name": "Andrew Lloyd Webber", "affinity": "regular"},
        ],
        "songs": [
            {"name": "The Music of the Night | Andrew Lloyd Webber", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Musical Theatre", "affinity": "obsessed"},
            {"name": "Broadway", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Singing", "affinity": "enthusiast"},
            {"name": "Acting", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_ben",
        "display_name": "Ben ☕",
        "games": [],
        "movies": [],
        "artists": [
            {"name": "Chet Baker", "affinity": "regular"},
        ],
        "youtube_channels": [
            {"name": "James Hoffmann", "affinity": "obsessed"},
            {"name": "European Coffee Trip", "affinity": "enthusiast"},
        ],
        "interests": [
            {"name": "Specialty Coffee", "affinity": "obsessed"},
            {"name": "Coffee Brewing", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Home Barista", "affinity": "obsessed"},
            {"name": "Latte Art", "affinity": "regular"},
        ],
    },
    {
        "user_id": "demo_clara",
        "display_name": "Clara 🧘",
        "games": [],
        "movies": [],
        "artists": [
            {"name": "Deva Premal", "affinity": "regular"},
        ],
        "interests": [
            {"name": "Yoga", "affinity": "obsessed"},
            {"name": "Meditation", "affinity": "enthusiast"},
            {"name": "Mindfulness", "affinity": "enthusiast"},
        ],
        "hobbies": [
            {"name": "Yoga", "affinity": "obsessed"},
            {"name": "Meditation", "affinity": "enthusiast"},
            {"name": "Pilates", "affinity": "regular"},
        ],
    },
]


def _build_profile_from_demo(demo: dict[str, Any]) -> UserProfile:
    """Build a UserProfile from demo data dict."""
    profile_dict = {
        "user_id": demo["user_id"],
        "display_name": demo["display_name"],
    }

    # Map demo categories to model fields
    category_map = {
        "games": (GameItem, "games"),
        "movies": (MovieItem, "movies"),
        "tv_series": (TVSeriesItem, "tv_series"),
        "ott_items": (OTTItem, "ott_items"),
        "books": (BookItem, "books"),
        "youtube_channels": (YouTubeChannelItem, "youtube_channels"),
        "artists": (ArtistItem, "artists"),
        "albums": (AlbumItem, "albums"),
        "songs": (SongItem, "songs"),
        "interests": (InterestItem, "interests"),
        "hobbies": (HobbyItem, "hobbies"),
    }

    for field_key, (item_class, attr_name) in category_map.items():
        items_data = demo.get(field_key, [])
        if items_data:
            items = []
            for item_data in items_data:
                if field_key == "songs":
                    # Parse "Song | Artist" format
                    name = item_data["name"]
                    artists = ["Unknown Artist"]
                    if "|" in name:
                        name, artist = name.split("|", 1)
                        artists = [artist.strip()]
                    items.append(
                        item_class(name=name.strip(), artists=artists, affinity=item_data["affinity"])
                    )
                elif field_key == "albums":
                    name = item_data["name"]
                    artist = "Unknown Artist"
                    if "|" in name:
                        name, artist = name.split("|", 1)
                    items.append(item_class(name=name.strip(), artist=artist.strip(), affinity=item_data["affinity"]))
                elif field_key == "artists":
                    items.append(item_class(name=item_data["name"], affinity=item_data["affinity"]))
                else:
                    items.append(item_class(name=item_data["name"], affinity=item_data["affinity"]))
            profile_dict[attr_name] = items

    return UserProfile.model_validate(profile_dict)


def seed_demo_users(service: SwipeService, count: int = 30) -> list[dict[str, Any]]:
    """
    Create demo users with profiles.
    Returns list of created user dicts.
    """
    created = []
    users_to_create = DEMO_USERS[:count]

    for demo in users_to_create:
        # Create user
        if not service.db.get_user(demo["user_id"]):
            service.create_user(demo["user_id"], demo["display_name"])

        # Build and save profile
        profile = _build_profile_from_demo(demo)
        profile_json = profile.model_dump_json()
        service.db.upsert_profile(demo["user_id"], profile_json)

        created.append({"user_id": demo["user_id"], "display_name": demo["display_name"]})

    return created


if __name__ == "__main__":
    # Standalone test
    svc = create_service("test_seed.db")
    created = seed_demo_users(svc, 5)
    print(f"Created {len(created)} demo users")
    for u in created:
        print(f"  - {u['display_name']} ({u['user_id']})")
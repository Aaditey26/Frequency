import frequency_engine as engine

a = {
    "music_artists": ["Conan Gray", "Frank Ocean"],
    "albums": ["Found Heaven", "Blonde"],
    "album_depth": 0.8,
    "movie_genres": ["drama", "thriller"],
    "ott_platforms": ["Netflix"],
    "tv_genres": ["mystery", "drama"],
    "tv_pace": "binge",
    "hobbies": ["photography", "reading"],
    "sports_played": ["tennis"],
    "sports_followed": ["F1"],
    "gaming_hardware": ["PC"],
    "gaming_focus": 0.6,
    "multiplayer_games": ["Minecraft"],
    "active_hours": [19, 20, 21],
    "board_games": ["Chess"],
    "board_complexity": 3.5,
}
b = {
    "music_artists": ["Conan Gray", "Mitski"],
    "albums": ["Found Heaven", "Be the Cowboy"],
    "album_depth": 0.7,
    "movie_genres": ["drama", "comedy"],
    "ott_platforms": ["Netflix", "Prime Video"],
    "tv_genres": ["mystery", "comedy"],
    "tv_pace": "binge",
    "hobbies": ["photography", "travel"],
    "sports_played": ["tennis"],
    "sports_followed": ["F1"],
    "gaming_hardware": ["PC"],
    "gaming_focus": 0.5,
    "multiplayer_games": ["Minecraft"],
    "active_hours": [19, 20, 22],
    "board_games": ["Chess"],
    "board_complexity": 3.0,
}
result = engine.calculate_compatibility(a, b)
print("Frequency test compatibility:", result["overall"])
for category, score in result["scores"].items():
    print(category, "—", "N/A" if score is None else f"{score*100:.1f}%")

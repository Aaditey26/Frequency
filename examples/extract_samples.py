#!/usr/bin/env python3
"""
Extract individual profile files from sample_profiles.json for CLI testing.
"""

import json
from pathlib import Path

def main():
    samples_file = Path(__file__).parent / "sample_profiles.json"
    output_dir = Path(__file__).parent

    with open(samples_file, "r") as f:
        data = json.load(f)

    for profile_data in data["profiles"]:
        user_id = profile_data["user_id"]
        output_file = output_dir / f"{user_id}.json"
        with open(output_file, "w") as f:
            json.dump(profile_data, f, indent=2)
        print(f"Created {output_file}")

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
TrendNest Pinterest Posting Agent

Posts pins to a Pinterest Business account using the Pinterest API v5.
Supports scheduling pins with a configurable delay between posts.

Usage:
    python post_pins.py                  # Post all pins from pins.json
    python post_pins.py --list-boards    # List all boards to find board IDs
    python post_pins.py --dry-run        # Preview pins without posting
"""

import argparse
import json
import os
import sys
import time

import requests
from dotenv import load_dotenv

# Pinterest API v5 base URL
PINTEREST_API_BASE = "https://api.pinterest.com/v5"


def load_config():
    """Load configuration from .env file."""
    load_dotenv()

    access_token = os.getenv("PINTEREST_ACCESS_TOKEN")
    board_id = os.getenv("PINTEREST_BOARD_ID")

    if not access_token:
        print("Error: PINTEREST_ACCESS_TOKEN not found in .env file.")
        print("Please add your Pinterest access token to the .env file.")
        print("See .env.example for the required format.")
        sys.exit(1)

    return access_token, board_id


def get_headers(access_token):
    """Return authorization headers for Pinterest API."""
    return {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }


def list_boards(access_token):
    """List all boards on the authenticated Pinterest account."""
    url = f"{PINTEREST_API_BASE}/boards"
    headers = get_headers(access_token)
    params = {"page_size": 25}

    print("\nFetching boards...\n")

    all_boards = []
    bookmark = None

    while True:
        if bookmark:
            params["bookmark"] = bookmark

        response = requests.get(url, headers=headers, params=params, timeout=30)

        if response.status_code != 200:
            print(f"Error fetching boards: {response.status_code}")
            print(response.json())
            sys.exit(1)

        data = response.json()
        boards = data.get("items", [])
        all_boards.extend(boards)

        bookmark = data.get("bookmark")
        if not bookmark:
            break

    if not all_boards:
        print("No boards found. Make sure you have at least one board on your account.")
        return

    print(f"Found {len(all_boards)} board(s):\n")
    print(f"{'Board Name':<40} {'Board ID':<25} {'Pin Count'}")
    print("-" * 80)
    for board in all_boards:
        name = board.get("name", "Unknown")
        board_id = board.get("id", "Unknown")
        pin_count = board.get("pin_count", 0)
        print(f"{name:<40} {board_id:<25} {pin_count}")

    print("\nCopy the Board ID for your target board and add it to your .env file as:")
    print("PINTEREST_BOARD_ID=<board_id>")


def load_pins(pins_file="pins.json"):
    """Load pin data from JSON file."""
    if not os.path.exists(pins_file):
        print(f"Error: {pins_file} not found.")
        print("Please create a pins.json file with your pin data.")
        sys.exit(1)

    with open(pins_file, "r") as f:
        pins = json.load(f)

    if not isinstance(pins, list) or len(pins) == 0:
        print("Error: pins.json must contain a non-empty array of pin objects.")
        sys.exit(1)

    return pins


def create_pin(access_token, board_id, pin_data, destination_link):
    """
    Create a single pin on Pinterest using the API v5.

    Args:
        access_token: Pinterest API access token
        board_id: Target board ID
        pin_data: Dict with title, description, hashtags, image_url
        destination_link: URL to link the pin to

    Returns:
        Tuple of (success: bool, response_data: dict)
    """
    url = f"{PINTEREST_API_BASE}/pins"
    headers = get_headers(access_token)

    # Combine description and hashtags
    full_description = f"{pin_data['description']}\n\n{pin_data['hashtags']}"

    payload = {
        "board_id": board_id,
        "title": pin_data["title"],
        "description": full_description,
        "link": destination_link,
        "media_source": {
            "source_type": "image_url",
            "url": pin_data["image_url"],
        },
    }

    response = requests.post(url, headers=headers, json=payload, timeout=60)

    if response.status_code in (200, 201):
        return True, response.json()
    else:
        return False, response.json()


def post_all_pins(
    access_token, board_id, pins, destination_link, delay_seconds=120, dry_run=False
):
    """
    Post all pins with a delay between each.

    Args:
        access_token: Pinterest API access token
        board_id: Target board ID
        pins: List of pin data dicts
        destination_link: URL to link all pins to
        delay_seconds: Seconds to wait between posting each pin
        dry_run: If True, preview pins without posting
    """
    total = len(pins)
    print(f"\n{'[DRY RUN] ' if dry_run else ''}Posting {total} pin(s) to board {board_id}")
    print(f"Destination link: {destination_link}")
    print(f"Delay between pins: {delay_seconds} seconds")
    print("=" * 60)

    results = []

    for i, pin in enumerate(pins, 1):
        print(f"\n--- Pin {i}/{total} ---")
        print(f"  Title:       {pin['title']}")
        print(f"  Description: {pin['description']}")
        print(f"  Hashtags:    {pin['hashtags']}")
        print(f"  Image URL:   {pin['image_url']}")

        if dry_run:
            print(f"  Status:      [DRY RUN] Would be posted")
            results.append({"pin": i, "status": "dry_run"})
        else:
            print(f"  Posting...", end=" ", flush=True)
            success, response_data = create_pin(
                access_token, board_id, pin, destination_link
            )

            if success:
                pin_id = response_data.get("id", "unknown")
                print(f"SUCCESS (Pin ID: {pin_id})")
                results.append({"pin": i, "status": "success", "pin_id": pin_id})
            else:
                error_msg = response_data.get("message", str(response_data))
                print(f"FAILED - {error_msg}")
                results.append({"pin": i, "status": "failed", "error": error_msg})

        # Wait between pins (except after the last one)
        if i < total and not dry_run:
            print(f"\n  Waiting {delay_seconds} seconds before next pin...")
            time.sleep(delay_seconds)

    # Summary
    print("\n" + "=" * 60)
    print("POSTING SUMMARY")
    print("=" * 60)
    for r in results:
        status = r["status"].upper()
        pin_id = r.get("pin_id", "")
        error = r.get("error", "")
        extra = f" (ID: {pin_id})" if pin_id else f" - {error}" if error else ""
        print(f"  Pin {r['pin']}: {status}{extra}")

    success_count = sum(1 for r in results if r["status"] == "success")
    if not dry_run:
        print(f"\n  {success_count}/{total} pins posted successfully.")

    return results


def main():
    parser = argparse.ArgumentParser(
        description="TrendNest Pinterest Posting Agent"
    )
    parser.add_argument(
        "--list-boards",
        action="store_true",
        help="List all boards on the Pinterest account",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview pins without actually posting them",
    )
    parser.add_argument(
        "--pins-file",
        default="pins.json",
        help="Path to the JSON file with pin data (default: pins.json)",
    )
    parser.add_argument(
        "--destination-link",
        default="https://linktr.ee/TrendNest",
        help="Destination URL for all pins (default: https://linktr.ee/TrendNest)",
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=120,
        help="Delay in seconds between posting each pin (default: 120)",
    )

    args = parser.parse_args()

    access_token, board_id = load_config()

    if args.list_boards:
        list_boards(access_token)
        return

    if not board_id:
        print("Error: PINTEREST_BOARD_ID not found in .env file.")
        print("Run 'python post_pins.py --list-boards' to find your board ID,")
        print("then add it to your .env file.")
        sys.exit(1)

    pins = load_pins(args.pins_file)

    post_all_pins(
        access_token=access_token,
        board_id=board_id,
        pins=pins,
        destination_link=args.destination_link,
        delay_seconds=args.delay,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()

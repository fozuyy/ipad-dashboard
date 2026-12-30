import html
import json
import re
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

URL = (
    "https://store-site-backend-static-ipv4.ak.epicgames.com/"
    "freeGamesPromotions?locale=en-US&country=CA&allowCountries=CA"
)
TORONTO = ZoneInfo("America/Toronto")


def parse_date(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def current_free_game(data, now):
    candidates = []
    elements = data["data"]["Catalog"]["searchStore"]["elements"]
    for element in elements:
        price = (element.get("price") or {}).get("totalPrice") or {}
        if price.get("discountPrice") not in (0, None):
            continue
        promotions = element.get("promotions") or {}
        for group in promotions.get("promotionalOffers") or []:
            for offer in group.get("promotionalOffers") or []:
                start = parse_date(offer["startDate"])
                end = parse_date(offer["endDate"])
                if start <= now < end:
                    candidates.append((start, end, element))
    if not candidates:
        return None
    start, end, element = max(candidates, key=lambda item: item[0])
    image = ""
    for key_image in element.get("keyImages") or []:
        if key_image.get("type") in ("OfferImageWide", "DieselStoreFrontWide"):
            image = key_image.get("url", "")
            break
    if not image and element.get("keyImages"):
        image = element["keyImages"][0].get("url", "")
    description = (element.get("description") or "Free on Epic for a limited time.").strip()
    if len(description) > 180:
        description = description[:177].rstrip() + "..."
    return {
        "title": element["title"],
        "image": image,
        "description": description,
        "end": end,
    }


def safe_text(value):
    # The dashboard cube is built inside single-quoted JavaScript strings.
    return html.escape(value, quote=True).replace("'", "&#39;")


def replace_marked(page, marker, value):
    pattern = r'(<[^>]+data-epic="' + marker + r'"[^>]*>)[^<]*(</[^>]+>)'
    updated, count = re.subn(pattern, r"\g<1>" + value + r"\g<2>", page, count=1)
    if count != 1:
        raise SystemExit("dashboard marker missing: " + marker)
    return updated


def update_page(page, game):
    end_toronto = game["end"].astimezone(TORONTO)
    claim = end_toronto.strftime("Claim before %b %-d, %-I:%M %p Toronto")
    next_drop = end_toronto.strftime("Mystery game, %b %-d at %-I:%M %p")
    page = replace_marked(page, "title", safe_text(game["title"]))
    page = replace_marked(page, "description", safe_text(game["description"]))
    page = replace_marked(page, "claim", safe_text(claim))
    page = replace_marked(page, "next", safe_text(next_drop))
    if game["image"]:
        pattern = r'(<img data-epic="image" src=")[^"]+(")'
        page, count = re.subn(pattern, r"\g<1>" + html.escape(game["image"], quote=True) + r"\g<2>", page, count=1)
        if count != 1:
            raise SystemExit("dashboard marker missing: image")
    return page


def main():
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    game = current_free_game(data, datetime.now(timezone.utc))
    if not game:
        raise SystemExit("no free game found")
    with open("index.html", encoding="utf-8") as file:
        page = file.read()
    updated = update_page(page, game)
    if updated != page:
        with open("index.html", "w", encoding="utf-8") as file:
            file.write(updated)
    print(game["title"], game["end"].astimezone(TORONTO).isoformat())


if __name__ == "__main__":
    main()

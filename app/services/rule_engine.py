"""Rule-based complaint categorization and priority assignment."""

CATEGORY_RULES = {
    "Waste Management": [
        "garbage", "trash", "waste", "dump", "bin", "rubbish", "litter", "compost"
    ],
    "Water Supply and Leakage": [
        "water", "pipe", "leak", "leakage", "burst", "tap", "drain", "flood", "sewage"
    ],
    "Streetlight Maintenance": [
        "streetlight", "light", "lamp", "pole", "dark", "bulb", "flicker", "blackout"
    ],
    "Road and Infrastructure Maintenance": [
        "pothole", "road", "asphalt", "pavement", "sidewalk", "footpath", "bridge", "crack"
    ],
    "Traffic and Public Safety": [
        "traffic", "signal", "crossing", "accident", "sign", "junction", "congestion", "hazard"
    ],
    "Public Sanitation": [
        "sanitation", "toilet", "restroom", "hygiene", "mosquito", "odor", "smell", "dirty"
    ],
}

CRITICAL_KEYWORDS = [
    "fire", "collapse", "electrocution", "live wire", "exposed wire",
    "major flood", "sinkhole", "gas leak", "accident", "emergency", "danger", "blocking road"
]

HIGH_KEYWORDS = [
    "burst", "overflow", "broken signal", "dark street", "no water",
    "blocked", "urgent", "severe", "contaminated", "hazard"
]

LOW_KEYWORDS = [
    "minor", "fade", "faded", "small", "request", "routine", "cosmetic"
]


def classify_complaint(title: str, description: str, selected_category_name: str | None = None) -> dict:
    """
    Determine suggested category name and priority level using keyword rules.
    Returns dict with keys: suggested_category, priority.
    """
    text = f"{title or ''} {description or ''}".lower()

    # Category detection (falls back to selected_category_name or Waste Management)
    best_category = selected_category_name
    best_score = 0
    for category_name, keywords in CATEGORY_RULES.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > best_score:
            best_score = score
            best_category = category_name

    if not best_category:
        best_category = "Waste Management"

    # Priority detection
    if any(kw in text for kw in CRITICAL_KEYWORDS):
        priority = "Critical"
    elif any(kw in text for kw in HIGH_KEYWORDS):
        priority = "High"
    elif any(kw in text for kw in LOW_KEYWORDS):
        priority = "Low"
    else:
        priority = "Medium"

    return {
        "suggested_category": best_category,
        "priority": priority,
    }

"""One-time avatar + icon generator.

Run this once to produce all bundled SVGs in assets/avatars/ and assets/icons/.
Keeps the repo deterministic: any agent can re-generate assets if they go missing.

Usage: python scripts/generate_assets.py
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AV_DIR = ROOT / "assets" / "avatars"
IC_DIR = ROOT / "assets" / "icons"
AV_DIR.mkdir(parents=True, exist_ok=True)
IC_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Avatars: simple head+shoulders "cute" figures, 200x200 viewBox
# Each avatar: (skin, hair, shirt) hex colors + hair style
# ---------------------------------------------------------------------------
AVATARS = {
    # id : (skin, hair, shirt, hair_style)
    "person-1": ("#f4c4a1", "#b91c1c", "#0d9488", "long"),      # woman, red hair, teal shirt (Sarah-like)
    "person-2": ("#e8b48a", "#1f2937", "#2563eb", "short"),     # man, dark hair, blue shirt (Alex-like)
    "person-3": ("#d9a472", "#92400e", "#059669", "short"),     # man, brown hair, green shirt
    "person-4": ("#f5cfae", "#111827", "#7c3aed", "long"),      # woman, black hair, purple shirt
    "person-5": ("#e3b48a", "#4b5563", "#6b7280", "buzz"),      # person, grey shirt (glasses added)
    "person-6": ("#f4c4a1", "#f59e0b", "#ea580c", "curly"),     # person, curly blonde, orange shirt
}


def make_avatar(skin: str, hair: str, shirt: str, hair_style: str, glasses: bool = False) -> str:
    """Return a full SVG (with <?xml?> prefix) for an avatar."""
    # Hair (varies by style)
    if hair_style == "long":
        hair_path = (
            f'<path d="M 60 85 Q 55 45 100 40 Q 145 45 140 85 L 140 130 '
            f'Q 145 150 135 170 L 125 170 L 128 120 Q 125 110 115 108 '
            f'M 85 108 Q 75 110 72 120 L 75 170 L 65 170 Q 55 150 60 130 Z" '
            f'fill="{hair}"/>'
        )
    elif hair_style == "short":
        hair_path = (
            f'<path d="M 58 82 Q 56 48 100 42 Q 144 48 142 82 '
            f'Q 135 72 100 70 Q 66 72 58 82 Z" '
            f'fill="{hair}"/>'
        )
    elif hair_style == "buzz":
        hair_path = (
            f'<path d="M 62 80 Q 62 55 100 52 Q 138 55 138 80 '
            f'Q 135 75 100 73 Q 66 75 62 80 Z" '
            f'fill="{hair}"/>'
        )
    else:  # curly
        hair_path = (
            f'<g fill="{hair}">'
            f'<circle cx="70" cy="66" r="14"/>'
            f'<circle cx="88" cy="54" r="14"/>'
            f'<circle cx="112" cy="54" r="14"/>'
            f'<circle cx="130" cy="66" r="14"/>'
            f'<circle cx="136" cy="82" r="10"/>'
            f'<circle cx="64" cy="82" r="10"/>'
            f'</g>'
        )

    glasses_svg = ""
    if glasses:
        glasses_svg = (
            '<g fill="none" stroke="#111827" stroke-width="2.5">'
            '<circle cx="84" cy="100" r="10"/>'
            '<circle cx="116" cy="100" r="10"/>'
            '<line x1="94" y1="100" x2="106" y2="100"/>'
            '</g>'
        )

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <!-- Shirt / shoulders -->
  <path d="M 25 200 Q 25 155 75 145 L 75 135 Q 85 142 100 142 Q 115 142 125 135 L 125 145 Q 175 155 175 200 Z" fill="{shirt}"/>
  <!-- Neck -->
  <rect x="88" y="128" width="24" height="18" rx="4" fill="{skin}"/>
  <!-- Head -->
  <ellipse cx="100" cy="95" rx="38" ry="42" fill="{skin}"/>
  <!-- Hair -->
  {hair_path}
  <!-- Eyes -->
  <circle cx="85" cy="98" r="2.8" fill="#1f2937"/>
  <circle cx="115" cy="98" r="2.8" fill="#1f2937"/>
  <!-- Cheeks -->
  <circle cx="78" cy="110" r="5" fill="#fca5a5" opacity="0.55"/>
  <circle cx="122" cy="110" r="5" fill="#fca5a5" opacity="0.55"/>
  <!-- Smile -->
  <path d="M 90 115 Q 100 123 110 115" fill="none" stroke="#1f2937" stroke-width="2" stroke-linecap="round"/>
  {glasses_svg}
</svg>
'''


# ---------------------------------------------------------------------------
# Icons
# ---------------------------------------------------------------------------
def icon_database() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <g fill="#10b981" stroke="#065f46" stroke-width="3">
    <ellipse cx="100" cy="55" rx="60" ry="18"/>
    <path d="M 40 55 L 40 145 Q 40 163 100 163 Q 160 163 160 145 L 160 55"/>
    <path d="M 40 95 Q 40 113 100 113 Q 160 113 160 95" fill="none"/>
    <path d="M 40 125 Q 40 143 100 143 Q 160 143 160 125" fill="none"/>
  </g>
</svg>
'''


def icon_server() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <g stroke="#1e3a8a" stroke-width="3">
    <rect x="30" y="40" width="140" height="42" rx="8" fill="#3b82f6"/>
    <rect x="30" y="90" width="140" height="42" rx="8" fill="#60a5fa"/>
    <rect x="30" y="140" width="140" height="30" rx="8" fill="#93c5fd"/>
    <circle cx="55" cy="61" r="5" fill="#10b981"/>
    <circle cx="75" cy="61" r="5" fill="#f59e0b"/>
    <line x1="100" y1="61" x2="160" y2="61" stroke-linecap="round"/>
    <circle cx="55" cy="111" r="5" fill="#10b981"/>
    <circle cx="75" cy="111" r="5" fill="#f59e0b"/>
    <line x1="100" y1="111" x2="160" y2="111" stroke-linecap="round"/>
  </g>
</svg>
'''


def icon_cloud() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <path d="M 50 140 Q 20 140 20 110 Q 20 82 50 80 Q 55 50 90 50 Q 125 50 130 80 Q 170 80 170 115 Q 170 140 140 140 Z"
        fill="#60a5fa" stroke="#1e3a8a" stroke-width="3"/>
</svg>
'''


def icon_user() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <circle cx="100" cy="72" r="32" fill="#fbbf24" stroke="#92400e" stroke-width="3"/>
  <path d="M 35 175 Q 35 115 100 115 Q 165 115 165 175 Z" fill="#fbbf24" stroke="#92400e" stroke-width="3"/>
</svg>
'''


def icon_api() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <rect x="30" y="60" width="140" height="80" rx="14" fill="#a78bfa" stroke="#4c1d95" stroke-width="3"/>
  <text x="100" y="112" text-anchor="middle" font-family="Inter, sans-serif" font-size="32" font-weight="800" fill="white">API</text>
</svg>
'''


def icon_mobile() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <rect x="60" y="20" width="80" height="160" rx="14" fill="#1f2937" stroke="#111827" stroke-width="3"/>
  <rect x="68" y="32" width="64" height="120" rx="4" fill="#60a5fa"/>
  <circle cx="100" cy="167" r="6" fill="#6b7280"/>
</svg>
'''


def icon_laptop() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <rect x="40" y="50" width="120" height="80" rx="8" fill="#1f2937" stroke="#111827" stroke-width="3"/>
  <rect x="48" y="58" width="104" height="64" fill="#60a5fa"/>
  <rect x="20" y="130" width="160" height="14" rx="4" fill="#9ca3af" stroke="#4b5563" stroke-width="2"/>
</svg>
'''


def icon_lock() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <path d="M 60 95 L 60 65 Q 60 35 100 35 Q 140 35 140 65 L 140 95"
        fill="none" stroke="#1e3a8a" stroke-width="10" stroke-linecap="round"/>
  <rect x="45" y="90" width="110" height="85" rx="12" fill="#3b82f6" stroke="#1e3a8a" stroke-width="3"/>
  <circle cx="100" cy="125" r="10" fill="#1e3a8a"/>
  <rect x="96" y="130" width="8" height="22" fill="#1e3a8a"/>
</svg>
'''


def icon_unlock() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <path d="M 60 95 L 60 65 Q 60 35 100 35 Q 140 35 140 65"
        fill="none" stroke="#065f46" stroke-width="10" stroke-linecap="round"/>
  <rect x="45" y="90" width="110" height="85" rx="12" fill="#10b981" stroke="#065f46" stroke-width="3"/>
  <circle cx="100" cy="125" r="10" fill="#065f46"/>
  <rect x="96" y="130" width="8" height="22" fill="#065f46"/>
</svg>
'''


def icon_key() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <circle cx="60" cy="100" r="32" fill="none" stroke="#d97706" stroke-width="10"/>
  <line x1="90" y1="100" x2="175" y2="100" stroke="#d97706" stroke-width="10" stroke-linecap="round"/>
  <line x1="145" y1="100" x2="145" y2="130" stroke="#d97706" stroke-width="10" stroke-linecap="round"/>
  <line x1="165" y1="100" x2="165" y2="124" stroke="#d97706" stroke-width="10" stroke-linecap="round"/>
</svg>
'''


def icon_gear() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <path d="M 100 20 L 115 40 L 140 30 L 150 55 L 175 65 L 170 90 L 185 110 L 170 130 L 175 155 L 150 165 L 140 190 L 115 180 L 100 200 L 85 180 L 60 190 L 50 165 L 25 155 L 30 130 L 15 110 L 30 90 L 25 65 L 50 55 L 60 30 L 85 40 Z"
        fill="#6b7280" stroke="#1f2937" stroke-width="3"/>
  <circle cx="100" cy="110" r="28" fill="white" stroke="#1f2937" stroke-width="3"/>
</svg>
'''


def icon_queue() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <g stroke="#4c1d95" stroke-width="3">
    <rect x="30" y="70" width="35" height="60" rx="6" fill="#a78bfa"/>
    <rect x="75" y="70" width="35" height="60" rx="6" fill="#a78bfa"/>
    <rect x="120" y="70" width="35" height="60" rx="6" fill="#a78bfa"/>
    <path d="M 30 100 L 15 100" fill="none" stroke-linecap="round" marker-end="url(#qarrow)"/>
    <path d="M 170 100 L 185 100" fill="none" stroke-linecap="round" marker-end="url(#qarrow)"/>
  </g>
  <defs>
    <marker id="qarrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#4c1d95"/>
    </marker>
  </defs>
</svg>
'''


def icon_cache() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <rect x="30" y="45" width="140" height="110" rx="14" fill="#fca5a5" stroke="#7f1d1d" stroke-width="3"/>
  <text x="100" y="118" text-anchor="middle" font-family="Inter, sans-serif" font-size="38" font-weight="800" fill="#7f1d1d">⚡</text>
</svg>
'''


ICONS = {
    "database": icon_database,
    "server":   icon_server,
    "cloud":    icon_cloud,
    "user":     icon_user,
    "api":      icon_api,
    "mobile":   icon_mobile,
    "laptop":   icon_laptop,
    "lock":     icon_lock,
    "unlock":   icon_unlock,
    "key":      icon_key,
    "gear":     icon_gear,
    "queue":    icon_queue,
    "cache":    icon_cache,
}


def main() -> None:
    for name, (skin, hair, shirt, style) in AVATARS.items():
        glasses = name == "person-5"
        svg = make_avatar(skin, hair, shirt, style, glasses=glasses)
        (AV_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"  avatar: {name}")
    for name, fn in ICONS.items():
        (IC_DIR / f"{name}.svg").write_text(fn(), encoding="utf-8")
        print(f"  icon: {name}")
    print(f"Done. {len(AVATARS)} avatars, {len(ICONS)} icons.")


if __name__ == "__main__":
    main()

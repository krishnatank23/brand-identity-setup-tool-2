"""
Agent 6 – Visual Identity Intelligence Agent
Combines design direction, logo direction, and inspiration-link research into one output.
"""
import json
from urllib.parse import quote_plus, urlparse

from app.schemas.brand_schema import AgentResult
from app.utils.llm import call_llm
from app.utils.search import web_search


SYSTEM_PROMPT = """You are a Principal Brand Designer and Visual Identity Architect. Your task is to synthesize the brand's strategic soul into a cohesive, high-fidelity visual identity system.

DESIGN DIRECTIVES:
1. SEMANTIC MOODBOARDING: Generate high-precision Pinterest search queries using "Visual Metaphors" (e.g., 'Modern Brutalist Architecture', 'High-Contrast Neo-Noir Photography', 'Swiss Grid Typography'). 
2. COLOR PSYCHOLOGY: Select a 5-color palette where each hex code is chosen based on its emotional impact (e.g., Navy for Authority, Gold for Luxury).
3. LOGO TYPOLOGY: Recommend specific logo structures (Wordmark, Pictorial, or Abstract) based on the brand's name length and industry category.
4. HIERARCHY & AUTHORITY: Define the typography "vibe" that will be used to map the Google Font pairs in the backend logic.

Your output must be a JSON object with EXACTLY these keys:
{
  "design_style": "High-level style name (e.g., Organic Minimalism, Tech-Futurism)",
  "mood_keywords": ["Keyword 1", "Keyword 2", "Keyword 3", "Keyword 4"],
  "design_trends": ["Relevant 2024 trend 1", "Trend 2", "Trend 3", "Trend 4"],
  "imagery_style": "Detailed description of how photography and graphics should look.",
  "logo_direction": {
    "summary": "2-3 sentences defining the core logo concept.",
    "best_logo_types": ["wordmark", "combination mark", "symbol"],
    "style_words": ["Playful", "Organic", "Bold"],
    "avoid_words": ["Generic", "Overused"],
    "why_it_fits": "How this visual approach supports the Brand Archetype."
  },
  "color_palette": {
    "primary": {"hex": "#XXXXXX", "name": "Color Name", "usage": "Backgrounds or UI primary"},
    "secondary": {"hex": "#XXXXXX", "name": "Color Name", "usage": "Supporting elements"},
    "accent": {"hex": "#XXXXXX", "name": "Color Name", "usage": "CTAs and Buttons"},
    "neutral_dark": {"hex": "#XXXXXX", "name": "Color Name", "usage": "Primary text"},
    "neutral_light": {"hex": "#XXXXXX", "name": "Color Name", "usage": "Subtle borders/cards"}
  },
  "typography": {
    "heading_font": "Suggested Typeface Category (e.g., Sharp Serif)",
    "body_font": "Suggested Typeface Category (e.g., Humanist Sans)",
    "accent_font": "Suggested Typeface Category (e.g., Monospace)"
  },
  "search_queries": [
    {
      "label": "Moodboard Type (e.g., Kinetic Typography)",
      "query": "site:pinterest.com [Strategic Search Terms]",
      "reason": "What specific visual element this query uncovers"
    }
  ],
  "reference_brands": [
    {
      "name": "Benchmark Brand",
      "website": "URL",
      "reason": "Why this brand's visual system is a relevant benchmark."
    }
  ],
  "logo_inspiration_notes": ["Structural tip 1", "Balance tip 2", "Complexity note 3"]
}

Return ONLY valid JSON. Prioritize Pinterest search queries that look for 'Brand Identity Boards' and 'Logo Grids'."""


FREE_FONT_PAIRS = {
    "minimal": {
        "heading": "Inter",
        "body": "Manrope",
        "accent": "Space Grotesk",
        "reason": "Clean, modern, and highly readable.",
    },
    "modern": {
        "heading": "Manrope",
        "body": "Inter",
        "accent": "Sora",
        "reason": "Neutral and flexible for contemporary brands.",
    },
    "premium": {
        "heading": "Playfair Display",
        "body": "Inter",
        "accent": "Cormorant Garamond",
        "reason": "Elegant editorial feel with modern readability.",
    },
    "bold": {
        "heading": "Montserrat",
        "body": "DM Sans",
        "accent": "Oswald",
        "reason": "Strong, geometric, and attention-grabbing.",
    },
    "creative": {
        "heading": "Poppins",
        "body": "Nunito Sans",
        "accent": "Syne",
        "reason": "Friendly, expressive, and versatile.",
    },
    "tech": {
        "heading": "Space Grotesk",
        "body": "Inter",
        "accent": "IBM Plex Sans",
        "reason": "Sharp, futuristic, and product-focused.",
    },
}


def _font_css_url(font_name: str, weights: str = "400;500;600;700;800") -> str:
    family = quote_plus(font_name).replace("%20", "+")
    return f"https://fonts.googleapis.com/css2?family={family}:wght@{weights}&display=swap"


def _pick_font_family(design_style: str, keywords: list[str]) -> dict:
    style_text = f"{design_style} {' '.join(keywords)}".lower()

    if any(token in style_text for token in ["luxury", "premium", "elegant", "editorial", "fashion"]):
        return FREE_FONT_PAIRS["premium"]
    if any(token in style_text for token in ["tech", "ai", "software", "saas", "product", "digital"]):
        return FREE_FONT_PAIRS["tech"]
    if any(token in style_text for token in ["bold", "dynamic", "vibrant", "sport", "startup"]):
        return FREE_FONT_PAIRS["bold"]
    if any(token in style_text for token in ["creative", "playful", "art", "organic", "handmade"]):
        return FREE_FONT_PAIRS["creative"]
    if any(token in style_text for token in ["minimal", "clean", "simple", "sleek"]):
        return FREE_FONT_PAIRS["minimal"]

    return FREE_FONT_PAIRS["modern"]


def _domain_label(url: str) -> str:
    host = (urlparse(url).netloc or "").lower().replace("www.", "")
    if "pinterest" in host:
        return "Pinterest"
    if "behance" in host:
        return "Behance"
    if "dribbble" in host:
        return "Dribbble"
    if "instagram" in host:
        return "Instagram"
    if "logo" in host:
        return "Logo"
    return host.split(".")[0].title() if host else "Source"


def _fallback_queries(brand_name: str, archetype: str, design_style: str) -> list[dict]:
    return [
        {
            "label": "Pinterest Logo Grid",
            "query": f"site:pinterest.com {brand_name} playful logo inspiration board",
            "reason": "Find logo collage and inspiration grid references",
        },
        {
            "label": "Pinterest Brand Board",
            "query": f"site:pinterest.com {brand_name} complete brand board logo color palette typography",
            "reason": "Find complete mini brand identity boards",
        },
        {
            "label": "Pinterest Packaging + Logo",
            "query": f"site:pinterest.com {brand_name} packaging logo identity mockup {design_style}",
            "reason": "Get applied brand visuals with logo in context",
        },
        {
            "label": "Pinterest Handwritten Logo",
            "query": f"site:pinterest.com {brand_name} hand lettering logo inspiration",
            "reason": "Find expressive handcrafted logo styles",
        },
        {
            "label": "Dribbble Identity Boards",
            "query": f"site:dribbble.com {archetype} brand identity logo board",
            "reason": "Find professional concept boards",
        },
        {
            "label": "Behance Brand Identity",
            "query": f"site:behance.net {brand_name} brand identity logo case study",
            "reason": "Find full identity case studies",
        },
    ]


async def _collect_links(search_queries: list[dict], target_count: int = 18) -> list[dict]:
    all_links: list[dict] = []

    for item in search_queries:
        query = item.get("query", "").strip()
        if not query:
            continue

        results = await web_search(query, num_results=6)
        for result in results:
            link = result.get("link", "")
            title = result.get("title", "")
            if not link or not title:
                continue
            all_links.append(
                {
                    "title": title,
                    "brand_name": title,
                    "link": link,
                    "snippet": result.get("snippet", ""),
                    "query": query,
                    "query_label": item.get("label", "Visual Search"),
                    "platform": _domain_label(link),
                }
            )

    seen: set[str] = set()
    unique_links: list[dict] = []
    for item in all_links:
        link = item["link"]
        if link in seen:
            continue
        seen.add(link)
        unique_links.append(item)

    pinterest = [item for item in unique_links if "pinterest" in item.get("platform", "").lower()]
    non_pinterest = [item for item in unique_links if "pinterest" not in item.get("platform", "").lower()]

    # Prioritize Pinterest-heavy output while still allowing variety.
    preferred = pinterest[:14] + non_pinterest
    final_count = max(15, min(target_count, 20))
    selected = preferred[:final_count]

    if len(selected) < 15:
        # Pad with direct Pinterest search links so the output consistently contains 15-20 actionable URLs.
        for item in search_queries:
            if len(selected) >= 15:
                break
            query = (item.get("query", "") or "").strip()
            if not query:
                continue
            search_url = f"https://www.pinterest.com/search/pins/?q={quote_plus(query)}"
            if any(existing.get("link") == search_url for existing in selected):
                continue
            selected.append(
                {
                    "title": f"Pinterest search: {item.get('label', 'Visual Inspiration')}",
                    "brand_name": item.get("label", "Pinterest Inspiration"),
                    "link": search_url,
                    "snippet": item.get("reason", "Curated Pinterest search for brand-board style references."),
                    "query": query,
                    "query_label": item.get("label", "Pinterest Search"),
                    "platform": "Pinterest",
                }
            )

    return selected[:final_count]


async def run(
    idea_discovery_data: dict,
    market_research_data: dict,
    competitor_data: dict,
    strategy_data: dict,
    naming_data: dict,
    feedback: str | None = None,
) -> AgentResult:
    """Generate one merged visual identity output with query-driven inspiration links."""
    idea_discovery_data = idea_discovery_data if isinstance(idea_discovery_data, dict) else {}
    market_research_data = market_research_data if isinstance(market_research_data, dict) else {}
    competitor_data = competitor_data if isinstance(competitor_data, dict) else {}
    strategy_data = strategy_data if isinstance(strategy_data, dict) else {}
    naming_data = naming_data if isinstance(naming_data, dict) else {}

    brand_name = naming_data.get("brand_name", "Brand")
    tagline = naming_data.get("tagline", "")
    brand_personality = strategy_data.get("brand_personality", {}) if isinstance(strategy_data.get("brand_personality", {}), dict) else {}
    archetype = brand_personality.get("archetype", "modern")

    reference_style = (
        "Outputs should resemble playful logo inspiration grids and compact brand boards "
        "with visible logo variations, color palettes, and typography combinations."
    )

    user_prompt = (
        f"IDEA DISCOVERY:\n{json.dumps(idea_discovery_data or {}, indent=2)}\n\n"
        f"MARKET RESEARCH:\n{json.dumps(market_research_data or {}, indent=2)}\n\n"
        f"COMPETITOR ANALYSIS:\n{json.dumps(competitor_data or {}, indent=2)}\n\n"
        f"BRAND STRATEGY:\n{json.dumps(strategy_data or {}, indent=2)}\n\n"
        f"NAMING:\n{json.dumps(naming_data or {}, indent=2)}\n\n"
        f"BRAND NAME: {brand_name}\n"
        f"TAGLINE: {tagline}\n"
        f"REFERENCE STYLE: {reference_style}\n"
        f"USER FEEDBACK: {feedback or 'none'}\n\n"
        "Generate ONE combined visual identity direction. Include strong search queries for links that match the reference style."
    )

    raw = await call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.55,
        response_format={"type": "json_object"},
    )

    try:
        data = json.loads(raw)
    except Exception:
        data = {}
    if not isinstance(data, dict):
        data = {}

    if not data.get("search_queries"):
        data["search_queries"] = _fallback_queries(
            brand_name=brand_name,
            archetype=archetype,
            design_style=data.get("design_style", "modern"),
        )

    # Keep at least half queries Pinterest-focused.
    search_queries = data.get("search_queries", [])
    if not isinstance(search_queries, list):
        search_queries = []
    search_queries = [q for q in search_queries if isinstance(q, dict)]
    data["search_queries"] = search_queries

    pinterest_count = sum(
        1 for q in search_queries if "site:pinterest.com" in str(q.get("query", "")).lower()
    )
    if pinterest_count < max(1, len(search_queries) // 2):
        data["search_queries"] = _fallback_queries(
            brand_name=brand_name,
            archetype=archetype,
            design_style=data.get("design_style", "modern"),
        ) + search_queries

    inspiration_links = await _collect_links(data.get("search_queries", []), target_count=18)

    mood_keywords = data.get("mood_keywords", [])
    if not isinstance(mood_keywords, list):
        mood_keywords = []
    font_bundle = _pick_font_family(data.get("design_style", "modern"), mood_keywords)
    data["typography"] = {
        "heading_font": font_bundle["heading"],
        "body_font": font_bundle["body"],
        "accent_font": font_bundle["accent"],
        "font_provider": "Google Fonts (free)",
        "font_reason": font_bundle["reason"],
        "heading_font_url": _font_css_url(font_bundle["heading"]),
        "body_font_url": _font_css_url(font_bundle["body"]),
        "accent_font_url": _font_css_url(font_bundle["accent"]),
        "google_fonts_specimen": {
            "heading": f"https://fonts.google.com/specimen/{font_bundle['heading'].replace(' ', '+')}",
            "body": f"https://fonts.google.com/specimen/{font_bundle['body'].replace(' ', '+')}",
            "accent": f"https://fonts.google.com/specimen/{font_bundle['accent'].replace(' ', '+')}",
        },
        "original_llm_typography": data.get("typography", {}),
    }

    reference_brands = data.get("reference_brands", [])
    if not isinstance(reference_brands, list):
        reference_brands = []
    if not reference_brands:
        reference_brands = [
            {
                "name": item.get("title", "Reference Brand"),
                "website": item.get("link", ""),
                "reason": item.get("query_label", "Inspiration link"),
            }
            for item in inspiration_links[:10]
        ]

    # Compatibility keys so the existing logo viewer can render this merged output.
    data["logo_inspiration"] = inspiration_links
    data["competitor_logo_brands"] = reference_brands[:12]
    data["combined_summary"] = (
        f"Merged visual output prepared for {brand_name}: design direction + logo direction + "
        f"{len(inspiration_links)} inspiration links from query-driven research."
    )

    explanation = (
        f"Unified visual identity output generated for '{brand_name}'. "
        f"Design direction, logo direction, and reference research are merged into one step. "
        f"{len(data.get('search_queries', []))} LLM-generated search queries were used, "
        f"returning {len(inspiration_links)} inspiration links (Pinterest-prioritized). "
        f"This output is built from prior agent context: idea, market, competitor, strategy, and naming. "
        f"Typography uses free Google Fonts and the palette is aligned with the proposed logo direction."
    )

    return AgentResult(data=data, explanation=explanation)

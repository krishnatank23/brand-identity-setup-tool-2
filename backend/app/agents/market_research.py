import json
from app.utils.llm import call_llm
from app.utils.search import web_search
from app.schemas.brand_schema import AgentResult

SYSTEM_PROMPT = """You are an expert market research analyst.
Given a refined business idea and web search results, produce a comprehensive market analysis.

Return a JSON object with EXACTLY these keys:
{
  "market_size": "Estimated market size and growth rate",
  "market_trends": ["trend1", "trend2", "trend3", "trend4"],
  "target_demographics": {
    "age_range": "e.g. 25-45",
    "income_level": "e.g. middle to high",
    "interests": ["interest1", "interest2"],
    "behavior_patterns": ["pattern1", "pattern2"]
  },
  "market_gaps": ["gap1", "gap2", "gap3"],
  "entry_barriers": ["barrier1", "barrier2"],
  "growth_opportunities": ["opportunity1", "opportunity2", "opportunity3"],
  "key_sources": ["source_title1", "source_title2"]
}

Return ONLY valid JSON, no markdown formatting."""

async def run(idea_data: dict) -> AgentResult:
    """Execute the Market Research Agent with deep competitor and trend search."""
    refined_idea = idea_data.get("refined_idea", "")
    industry = idea_data.get("industry_category", "")
    problem = idea_data.get("problem_solved", "")

    # DYNAMIC QUERY GENERATION: Search for "Everything"
    # We target: Industry Trends, Competitors, and Specific Problem Gaps
    search_queries = [
        # 1. Macro Industry Trends
        f"latest trends in {industry} 2024 2025 consumer behavior",
        # 2. Competitor Identification (Search for 'Top brands' or 'Alternatives to')
        f"top companies and startups solving {problem} in {industry}",
        f"competitor analysis for {refined_idea[:50]}",
        # 3. Market Gaps & Pain Points
        f"customer complaints and unmet needs in {industry} market 2024",
        # 4. Market Sizing & Growth
        f"{industry} market size report CAGR 2024-2030"
    ]

    all_results = []
    for q in search_queries:
        # Fetching more results to ensure we catch competitors
        results = await web_search(q, num_results=6)
        all_results.extend(results)

    # Dedup and clean context
    search_context = "\n".join(
        f"- [{r.get('title', 'Source')}]: {r.get('snippet', '')}" 
        for r in all_results if r.get('snippet')
    )

    user_prompt = (
        f"BRAND IDEA: {refined_idea}\n"
        f"INDUSTRY/CATEGORY: {industry}\n"
        f"CORE PROBLEM SOLVED: {problem}\n\n"
        f"WEB SEARCH DATA (COMPETITORS & TRENDS):\n{search_context}\n\n"
        f"Identify the top 3-5 competitors and provide a full market analysis based on the latest 2024/25 data."
    )

    raw = await call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        temperature=0.4, # Lower temperature for factual market data
        response_format={"type": "json_object"},
    )

    try:
      data = json.loads(raw)
    except Exception:
      data = {}

    # Ensure stable schema for UI even when model output is partial.
    data.setdefault("market_size", "Temporarily unavailable")
    data.setdefault("market_trends", [])
    data.setdefault("competitor_landscape", [])
    data.setdefault("target_demographics", {
      "primary_segment": "General audience",
      "psychographics": [],
      "behavior_patterns": [],
    })
    data.setdefault("market_gaps", [])
    data.setdefault("growth_drivers", [])
    data.setdefault("key_sources", [])

    # Enhanced Explanation
    comps = [c.get('name') for c in data.get('competitor_landscape', []) if isinstance(c, dict) and c.get('name')]
    trends = data.get('market_trends', []) if isinstance(data.get('market_trends', []), list) else []
    gaps = data.get('market_gaps', []) if isinstance(data.get('market_gaps', []), list) else []
    first_gap = gaps[0] if gaps else "general market whitespace"
    explanation = (
        f"Market analysis complete for '{industry}'. "
        f"Identified {len(comps)} key competitors: {', '.join(comps[:3])}. "
        f"The market size is valued at {data.get('market_size', 'TBD')}. "
      f"Current trends are driven by {', '.join(trends[:2]) if trends else 'emerging demand shifts'}. "
      f"A major gap was found in {first_gap}. "
        f"Data gathered from {len(all_results)} search points across trends and competition."
    )

    return AgentResult(data=data, explanation=explanation)
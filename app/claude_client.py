import os
from anthropic import Anthropic

_client: Anthropic | None = None


def _client_lazy() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic()  # reads ANTHROPIC_API_KEY env var
    return _client


def _model() -> str:
    return os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5")


SYSTEM_PROMPT = """You classify small/medium European companies (mostly Dutch) by industry, given the company name and website URL.

For each company, return:
- "industry": a short industry label, max 3 words (examples: "Hotel", "Camping", "Construction", "IT services", "Healthcare", "Real estate")
- "category": exactly one of "hospitality", "not_hospitality", "uncertain"

"hospitality" means the company's primary business is guest accommodation, lodging, or food-service hospitality: hotels, hostels, B&Bs, vacation parks, campings, resorts, restaurants, cafes, bars, hospitality groups. NOT: animal pensions/kennels, healthcare facilities, conference centers that aren't hotels, generic event companies, real-estate developers who happen to own hotels.

If the company is clearly hospitality, use "hospitality".
If clearly something else, use "not_hospitality".
If you genuinely cannot tell from the name and URL alone, use "uncertain". Prefer "not_hospitality" over "uncertain" when the company name strongly suggests another industry.

You will be given a numbered list and you must return exactly one entry per input, preserving the idx number."""


CLASSIFY_TOOL = {
    "name": "classify_companies",
    "description": "Return one classification entry per input company.",
    "input_schema": {
        "type": "object",
        "properties": {
            "results": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "idx": {"type": "integer", "description": "The 1-based index from the input list."},
                        "industry": {"type": "string", "description": "Short industry label, max 3 words."},
                        "category": {
                            "type": "string",
                            "enum": ["hospitality", "not_hospitality", "uncertain"],
                        },
                    },
                    "required": ["idx", "industry", "category"],
                },
            }
        },
        "required": ["results"],
    },
}


def classify_batch(items: list[dict]) -> list[dict]:
    """items: [{"idx": int, "name": str|None, "url": str|None}, ...]

    Returns the parsed `results` array from the model. Items missing from
    the response should be handled by the caller (treat as uncertain).
    """
    if not items:
        return []

    lines = []
    for it in items:
        name = (it.get("name") or "(no name)").strip()
        url = (it.get("url") or "(no url)").strip()
        lines.append(f"[{it['idx']}] Name: {name}  URL: {url}")
    user_text = "Classify each of the following companies:\n\n" + "\n".join(lines)

    msg = _client_lazy().messages.create(
        model=_model(),
        max_tokens=2048,
        system=[{
            "type": "text",
            "text": SYSTEM_PROMPT,
            "cache_control": {"type": "ephemeral"},
        }],
        tools=[CLASSIFY_TOOL],
        tool_choice={"type": "tool", "name": "classify_companies"},
        messages=[{"role": "user", "content": user_text}],
    )

    for block in msg.content:
        if getattr(block, "type", None) == "tool_use" and getattr(block, "name", None) == "classify_companies":
            data = block.input or {}
            return list(data.get("results", []))
    return []

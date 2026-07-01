from app.services.ai_service import get_ai_response


def build_prompt(transcript: str, user_requirement: str) -> str:
    return (
        "You are an AI YouTube video summarizer.\n\n"
        f"Video transcript:\n{transcript}\n\n"
        f"User requirement:\n{user_requirement}\n\n"
        "Now generate the answer exactly according to the user requirement.\n"
        "If user asks for short summary, give short summary.\n"
        "If user asks for detailed notes, give detailed notes.\n"
        "If user asks for Hindi, answer in Hindi.\n"
        "If user asks for key points, give bullet points.\n"
        "If user asks for timestamp-wise summary, include timestamps if available.\n\n"
        "At the very end of your response, add a section called:\n"
        "---IMPORTANT_TIMESTAMPS---\n"
        "List 3-8 of the most important moments from this video as comma-separated numbers (seconds only, no text).\n"
        "Example: ---IMPORTANT_TIMESTAMPS--- 30, 120, 300, 480"
    )


async def generate_summary(transcript: str, user_requirement: str, provider: str, model: str) -> str:
    prompt = build_prompt(transcript, user_requirement)
    return await get_ai_response(provider, model, prompt)


def parse_frame_timestamps(raw_summary: str) -> list[int]:
    marker = "---IMPORTANT_TIMESTAMPS---"
    if marker in raw_summary:
        after = raw_summary.split(marker, 1)[1].strip()
        parts = after.split(",")
        seconds = []
        for p in parts:
            p = p.strip()
            if p.isdigit():
                seconds.append(int(p))
        return seconds[:10]
    return []

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import GeneratedImage
from app.utils.auth_utils import decode_access_token
from app.services.ai_service import get_ai_response
from app.config import GEMINI_API_KEY, SEEDREAM_API_KEY
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import httpx
from html import escape
from pathlib import Path
from urllib.parse import quote, urlencode
import uuid
import json
import re
import base64

router = APIRouter()
security = HTTPBearer()
STATIC_GENERATED_DIR = Path("static") / "generated"

IMAGE_MODELS = {
    "svg-roadmap": {"label": "Perfect text roadmap", "endpoint": "svg", "params": {}},
    "gemini-2.5-flash-image": {"label": "Gemini 2.5 Flash Image", "endpoint": "gemini", "params": {}},
    "flux": {"label": "FLUX", "endpoint": "legacy", "params": {"model": "flux"}},
    "gptimage": {"label": "GPT Image", "endpoint": "legacy", "params": {"model": "gptimage"}},
    "seedream": {"label": "Seedream", "endpoint": "gen", "params": {"model": "seedream"}, "requires_key": True},
    "turbo": {"label": "Fast image", "endpoint": "legacy", "params": {"model": "turbo"}},
}

ROADMAP_LAYOUT = [
    {"color": "#4f8f3a", "x": 80, "y": 240},
    {"color": "#24756d", "x": 530, "y": 205},
    {"color": "#1e6fa8", "x": 980, "y": 240},
    {"color": "#6f4b9e", "x": 130, "y": 550},
    {"color": "#c5681b", "x": 620, "y": 565},
    {"color": "#80532a", "x": 1060, "y": 545},
    {"color": "#a83228", "x": 205, "y": 785},
    {"color": "#c18421", "x": 830, "y": 775},
    {"color": "#996018", "x": 1160, "y": 760},
]

VIDEO_MODELS = {
    "animated-svg": {"label": "Animated SVG video", "endpoint": "svg"},
    "seedance": {"label": "Seedance", "params": {"model": "seedance"}, "requires_key": True},
    "veo": {"label": "Veo alpha", "params": {"model": "veo"}, "requires_key": True},
}


def fallback_visual_prompt(prompt: str, media_type: str) -> str:
    if media_type == "video":
        return (
            f"{prompt}. Cinematic text-to-video prompt, coherent motion, natural camera movement, "
            "clear subject, realistic lighting, smooth temporal consistency, detailed scene, no text overlays."
        )
    return (
        f"{prompt}. Ultra-detailed high quality image, strong composition, realistic lighting, sharp focus, "
        "rich textures, professional color grading, no watermark, no distorted hands, no extra text."
    )


async def refine_visual_prompt(prompt: str, media_type: str, enabled: bool) -> str:
    if not enabled:
        return prompt
    instruction = (
        "Rewrite this user prompt into one concise production-ready AI image/video generation prompt. "
        "Keep the user's intent, add visual style, subject details, camera, lighting, composition, quality terms, "
        "and negative constraints. Return only the improved prompt, no quotes."
    )
    if not GEMINI_API_KEY:
        return fallback_visual_prompt(prompt, media_type)
    try:
        refined = await get_ai_response("gemini", "gemini-2.5-flash", f"{instruction}\n\nMedia: {media_type}\nUser prompt: {prompt}")
        return refined.strip()[:1800] or fallback_visual_prompt(prompt, media_type)
    except Exception:
        return fallback_visual_prompt(prompt, media_type)


def with_query(url: str, params: dict) -> str:
    clean_params = {key: value for key, value in params.items() if value}
    return f"{url}?{urlencode(clean_params)}" if clean_params else url


def svg_tspans(text: str, x: int, y: int, max_chars: int, line_height: int, css_class: str = "") -> str:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > max_chars and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return "".join(
        f'<tspan x="{x}" y="{y + index * line_height}" class="{css_class}">{escape(line)}</tspan>'
        for index, line in enumerate(lines[:3])
    )


def roadmap_item_svg(label: str, x: int, y: int, width: int = 145) -> str:
    return f"""
      <g>
        <rect x="{x}" y="{y}" width="{width}" height="44" rx="8" fill="#fff6da" stroke="#6b3e16" stroke-width="2"/>
        <text font-size="15" font-weight="800" fill="#2b1b0b">{svg_tspans(label, x + 12, y + 18, 18, 16)}</text>
      </g>
    """


def infer_roadmap_topic(prompt: str) -> str:
    match = re.search(r"road\s*map\s+of\s+([a-zA-Z0-9+#.\s-]+)", prompt, re.IGNORECASE)
    if match:
        return match.group(1).strip(" .:-").replace(" language", "").replace(" Language", "")[:40]
    match = re.search(r"([a-zA-Z0-9+#.]+)\s+(?:developer\s+)?road\s*map", prompt, re.IGNORECASE)
    if match:
        return match.group(1).strip(" .:-").replace(" language", "").replace(" Language", "")[:40]
    return "Developer"


def fallback_roadmap_data(prompt: str) -> dict:
    topic = infer_roadmap_topic(prompt)
    topic_key = topic.lower()
    if "python" in topic_key:
        stages = [
            {"title": "Python Basics Village", "items": ["Syntax", "Variables", "Data Types", "Control Flow", "Functions"]},
            {"title": "Data Structures Forest", "items": ["Lists", "Tuples", "Sets", "Dictionaries", "Comprehensions"]},
            {"title": "OOP & Modules Peaks", "items": ["Classes", "Objects", "Inheritance", "Packages", "Virtual Environments"]},
            {"title": "Files & Errors Canyon", "items": ["File I/O", "Exceptions", "Logging", "Debugging"]},
            {"title": "Libraries Harbor", "items": ["NumPy", "Pandas", "Matplotlib", "Requests", "BeautifulSoup"]},
            {"title": "Web Development City", "items": ["Flask", "Django", "FastAPI", "REST APIs"]},
            {"title": "Data & AI Labs", "items": ["Jupyter", "Scikit-learn", "PyTorch", "TensorFlow"]},
            {"title": "Testing & DevOps Path", "items": ["Pytest", "Git", "Docker", "CI/CD"]},
            {"title": "Python Mastery Summit", "items": ["Architecture", "Performance", "Security", "Projects"]},
        ]
    elif "javascript" in topic_key or "js" in topic_key:
        stages = [
            {"title": "JavaScript Basics", "items": ["Syntax", "Variables", "Types", "Functions", "Control Flow"]},
            {"title": "DOM & Browser", "items": ["DOM", "Events", "Forms", "Fetch API"]},
            {"title": "Modern JS", "items": ["ES6+", "Modules", "Promises", "Async/Await"]},
            {"title": "Frontend Frameworks", "items": ["React", "Vue", "Angular", "State Management"]},
            {"title": "Backend Node", "items": ["Node.js", "Express", "APIs", "Auth"]},
            {"title": "Databases", "items": ["MongoDB", "PostgreSQL", "ORMs"]},
            {"title": "Testing", "items": ["Jest", "Vitest", "Playwright"]},
            {"title": "Tooling", "items": ["npm", "Vite", "Webpack", "TypeScript"]},
            {"title": "Mastery", "items": ["Architecture", "Performance", "Security"]},
        ]
    else:
        stages = [
            {"title": f"{topic} Basics", "items": ["Syntax", "Core Concepts", "Setup", "Tools"]},
            {"title": "Foundations", "items": ["Data", "Control Flow", "Functions", "Debugging"]},
            {"title": "Intermediate Skills", "items": ["Modules", "Patterns", "Error Handling"]},
            {"title": "Projects", "items": ["Mini Apps", "Practice", "Portfolio"]},
            {"title": "Databases", "items": ["SQL", "NoSQL", "ORMs"]},
            {"title": "Web & APIs", "items": ["HTTP", "REST", "Auth", "Deployment"]},
            {"title": "Testing", "items": ["Unit Tests", "Integration", "Automation"]},
            {"title": "DevOps", "items": ["Git", "Docker", "CI/CD", "Cloud"]},
            {"title": "Mastery", "items": ["Architecture", "Security", "Performance"]},
        ]
    return {"topic": topic, "subtitle": f"Your journey from zero to {topic} hero", "stages": stages}


def parse_json_object(value: str) -> dict | None:
    match = re.search(r"\{.*\}", value, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


async def build_roadmap_data(prompt: str, enhance: bool) -> dict:
    fallback = fallback_roadmap_data(prompt)
    if not enhance or not GEMINI_API_KEY:
        return fallback
    instruction = (
        "Extract a clean roadmap infographic structure from the user's prompt. "
        "Return only valid JSON with keys: topic, subtitle, stages. "
        "stages must be an array of exactly 9 objects. Each object has title and items. "
        "Each items array should contain 3 to 6 short labels. "
        "If the user asks Python, use Python topics, not Java. Do not copy unrelated examples."
    )
    try:
        response = await get_ai_response("gemini", "gemini-2.5-flash", f"{instruction}\n\nPrompt:\n{prompt}")
        data = parse_json_object(response)
        if not data:
            return fallback
        stages = data.get("stages")
        if not isinstance(stages, list) or len(stages) < 3:
            return fallback
        clean_stages = []
        for stage in stages[:9]:
            title = str(stage.get("title", "")).strip()[:48]
            items = [str(item).strip()[:32] for item in stage.get("items", []) if str(item).strip()][:6]
            if title and items:
                clean_stages.append({"title": title, "items": items})
        if len(clean_stages) < 3:
            return fallback
        while len(clean_stages) < 9:
            clean_stages.append(fallback["stages"][len(clean_stages)])
        return {
            "topic": str(data.get("topic") or fallback["topic"]).strip()[:40],
            "subtitle": str(data.get("subtitle") or fallback["subtitle"]).strip()[:80],
            "stages": clean_stages[:9],
        }
    except Exception:
        return fallback


def build_roadmap_svg(roadmap: dict) -> str:
    stage_svg = []
    path_points = [(155, 420), (610, 360), (1060, 395), (245, 665), (700, 700), (1140, 660), (360, 860), (900, 850), (1250, 820)]
    path_d = "M " + " C ".join(
        [
            f"{path_points[index][0]} {path_points[index][1]}, {path_points[min(index + 1, len(path_points)-1)][0]} {path_points[min(index + 1, len(path_points)-1)][1]}, {path_points[min(index + 1, len(path_points)-1)][0]} {path_points[min(index + 1, len(path_points)-1)][1]}"
            for index in range(len(path_points) - 1)
        ]
    )
    for index, stage in enumerate(roadmap["stages"][:9], start=1):
        layout = ROADMAP_LAYOUT[index - 1]
        x = layout["x"]
        y = layout["y"]
        color = layout["color"]
        title = stage["title"]
        item_rows = []
        for item_index, item in enumerate(stage["items"][:6]):
            item_x = x + (item_index % 2) * 155
            item_y = y + 64 + (item_index // 2) * 55
            item_rows.append(roadmap_item_svg(item, item_x, item_y))
        stage_svg.append(f"""
          <g filter="url(#softShadow)">
            <circle cx="{x - 28}" cy="{y + 20}" r="27" fill="{color}" stroke="#f8e6aa" stroke-width="4"/>
            <text x="{x - 28}" y="{y + 29}" text-anchor="middle" font-size="28" font-weight="900" fill="#fff">{index}</text>
            <rect x="{x + 5}" y="{y}" width="330" height="42" rx="10" fill="{color}" stroke="#4a260c" stroke-width="2"/>
            <text x="{x + 20}" y="{y + 27}" font-size="20" font-weight="900" fill="#fff">{escape(title.upper())}</text>
            {''.join(item_rows)}
          </g>
        """)
    topic = escape(str(roadmap.get("topic") or "Developer").upper())
    subtitle = escape(str(roadmap.get("subtitle") or "Your journey from zero to mastery"))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1000" viewBox="0 0 1600 1000">
  <defs>
    <linearGradient id="parchment" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0" stop-color="#f7d78b"/>
      <stop offset=".45" stop-color="#d99e4d"/>
      <stop offset="1" stop-color="#f4cf81"/>
    </linearGradient>
    <radialGradient id="sea" cx="50%" cy="55%" r="65%">
      <stop offset="0" stop-color="#6fb9c7"/>
      <stop offset="1" stop-color="#2b728f"/>
    </radialGradient>
    <filter id="softShadow"><feDropShadow dx="0" dy="5" stdDeviation="4" flood-color="#3a1d08" flood-opacity=".35"/></filter>
    <style>
      text {{ font-family: Georgia, 'Times New Roman', serif; }}
      .small {{ font-size: 13px; font-weight: 700; }}
    </style>
  </defs>
  <rect width="1600" height="1000" fill="#0e1329"/>
  <rect x="18" y="18" width="1564" height="964" rx="34" fill="url(#parchment)" stroke="#5b2f0d" stroke-width="10"/>
  <rect x="44" y="44" width="1512" height="912" rx="24" fill="none" stroke="#8b541f" stroke-width="3" stroke-dasharray="8 10"/>
  <ellipse cx="800" cy="585" rx="540" ry="260" fill="url(#sea)" opacity=".32"/>
  <path d="{path_d}" fill="none" stroke="#fff4ca" stroke-width="42" stroke-linecap="round" stroke-linejoin="round" filter="url(#softShadow)"/>
  <path d="{path_d}" fill="none" stroke="#b8652a" stroke-width="5" stroke-dasharray="10 16" stroke-linecap="round"/>
  <g filter="url(#softShadow)">
    <path d="M390 38h820l-45 92H435z" fill="#c88735" stroke="#5b2f0d" stroke-width="5"/>
    <text x="800" y="82" text-anchor="middle" font-size="33" font-weight="900" fill="#4b2508">THE GRAND</text>
    <text x="800" y="132" text-anchor="middle" font-size="56" font-weight="900" fill="#4b2508">{topic} DEVELOPER'S</text>
    <text x="800" y="178" text-anchor="middle" font-size="38" font-weight="900" fill="#4b2508">ROAD MAP</text>
    <text x="800" y="210" text-anchor="middle" font-size="20" font-weight="800" fill="#5f3512">{subtitle}</text>
  </g>
  <g transform="translate(92 72)" filter="url(#softShadow)">
    <circle cx="72" cy="72" r="54" fill="#f5d48b" stroke="#5b2f0d" stroke-width="4"/>
    <text x="72" y="24" text-anchor="middle" font-size="25" font-weight="900" fill="#3b220c">N</text>
    <text x="72" y="134" text-anchor="middle" font-size="25" font-weight="900" fill="#3b220c">S</text>
    <text x="12" y="82" text-anchor="middle" font-size="25" font-weight="900" fill="#3b220c">W</text>
    <text x="132" y="82" text-anchor="middle" font-size="25" font-weight="900" fill="#3b220c">E</text>
    <path d="M72 18l17 54-17 54-17-54z" fill="#8b541f"/>
    <path d="M18 72l54-17 54 17-54 17z" fill="#c88735"/>
  </g>
  <g filter="url(#softShadow)">
    <rect x="1350" y="70" width="160" height="145" rx="14" fill="#f6d894" stroke="#6b3e16" stroke-width="3"/>
    <text x="1430" y="102" text-anchor="middle" font-size="23" font-weight="900" fill="#2b1b0b">LEGEND</text>
    <text x="1372" y="134" class="small" fill="#2b1b0b">▣ Concept / Topic</text>
    <text x="1372" y="162" class="small" fill="#2b1b0b">⚙ Tool / Tech</text>
    <text x="1372" y="190" class="small" fill="#2b1b0b">⚑ Milestone</text>
  </g>
  {''.join(stage_svg)}
  <g filter="url(#softShadow)">
    <rect x="44" y="845" width="145" height="92" rx="10" fill="#f6d894" stroke="#6b3e16" stroke-width="3"/>
    <text x="62" y="880" font-size="17" font-weight="900" fill="#2b1b0b">Keep Building.</text>
    <text x="62" y="905" font-size="17" font-weight="900" fill="#2b1b0b">Keep Learning.</text>
    <text x="62" y="930" font-size="17" font-weight="900" fill="#2b1b0b">Keep Growing.</text>
  </g>
</svg>"""


def save_svg_media(svg: str) -> str:
    STATIC_GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"roadmap-{uuid.uuid4().hex}.svg"
    path = STATIC_GENERATED_DIR / filename
    path.write_text(svg, encoding="utf-8")
    return f"http://localhost:8000/static/generated/{filename}"


def build_animated_prompt_svg(prompt: str, refined_prompt: str) -> str:
    title = infer_roadmap_topic(prompt)
    if title == "Developer":
        title = prompt.strip().split(".")[0][:42] or "AI Video"
    safe_title = escape(title.title())
    safe_prompt = escape(refined_prompt[:180])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
  <defs>
    <linearGradient id="bg" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0" stop-color="#10183f"/>
      <stop offset=".5" stop-color="#5b35e6"/>
      <stop offset="1" stop-color="#1fa7c8"/>
    </linearGradient>
    <radialGradient id="glow" cx="50%" cy="45%" r="50%">
      <stop offset="0" stop-color="#ffffff" stop-opacity=".42"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
    </radialGradient>
    <filter id="shadow"><feDropShadow dx="0" dy="16" stdDeviation="18" flood-color="#020617" flood-opacity=".35"/></filter>
    <style>
      text {{ font-family: Inter, Segoe UI, Arial, sans-serif; }}
      .orb {{ animation: float 5s ease-in-out infinite alternate; }}
      .orb2 {{ animation-delay: -1.6s; }}
      .orb3 {{ animation-delay: -3s; }}
      .path {{ stroke-dasharray: 18 18; animation: dash 6s linear infinite; }}
      .card {{ animation: rise 4s ease-in-out infinite alternate; }}
      @keyframes float {{ from {{ transform: translateY(18px) scale(.96); }} to {{ transform: translateY(-18px) scale(1.03); }} }}
      @keyframes dash {{ to {{ stroke-dashoffset: -220; }} }}
      @keyframes rise {{ from {{ transform: translateY(8px); }} to {{ transform: translateY(-8px); }} }}
    </style>
  </defs>
  <rect width="1280" height="720" fill="url(#bg)"/>
  <circle class="orb" cx="230" cy="170" r="150" fill="url(#glow)"/>
  <circle class="orb orb2" cx="1010" cy="210" r="190" fill="url(#glow)"/>
  <circle class="orb orb3" cx="640" cy="620" r="240" fill="url(#glow)"/>
  <path class="path" d="M70 520 C300 330, 465 650, 640 420 S960 180, 1210 335" fill="none" stroke="#ffffff" stroke-opacity=".72" stroke-width="9" stroke-linecap="round"/>
  <g filter="url(#shadow)">
    <rect class="card" x="170" y="120" width="940" height="420" rx="34" fill="#ffffff" fill-opacity=".14" stroke="#ffffff" stroke-opacity=".34"/>
    <text x="640" y="220" text-anchor="middle" font-size="54" font-weight="900" fill="#ffffff">{safe_title}</text>
    <text x="640" y="282" text-anchor="middle" font-size="24" font-weight="700" fill="#dbeafe">AI generated animated visual</text>
    <foreignObject x="260" y="325" width="760" height="130">
      <div xmlns="http://www.w3.org/1999/xhtml" style="color:#eef2ff;font:600 24px/1.45 Inter,Segoe UI,Arial;text-align:center;">{safe_prompt}</div>
    </foreignObject>
    <rect x="500" y="474" width="280" height="54" rx="27" fill="#ffffff" fill-opacity=".18" stroke="#ffffff" stroke-opacity=".4"/>
    <text x="640" y="509" text-anchor="middle" font-size="20" font-weight="900" fill="#ffffff">Open-source fallback</text>
  </g>
  <text x="640" y="680" text-anchor="middle" font-size="16" font-weight="700" fill="#bfdbfe">Generated locally as animated SVG because free hosted video APIs require keys or GPU infrastructure.</text>
</svg>"""


def save_animated_svg_media(svg: str) -> str:
    STATIC_GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"video-{uuid.uuid4().hex}.svg"
    path = STATIC_GENERATED_DIR / filename
    path.write_text(svg, encoding="utf-8")
    return f"http://localhost:8000/static/generated/{filename}"


def save_image_bytes(data: bytes, mime_type: str = "image/png") -> str:
    STATIC_GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    extension = "jpg" if "jpeg" in mime_type else "webp" if "webp" in mime_type else "png"
    filename = f"gemini-{uuid.uuid4().hex}.{extension}"
    path = STATIC_GENERATED_DIR / filename
    path.write_bytes(data)
    return f"http://localhost:8000/static/generated/{filename}"


async def generate_gemini_image(prompt: str) -> str:
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=400, detail="Gemini image generation requires GEMINI_API_KEY in backend .env.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    async with httpx.AsyncClient(timeout=90.0) as client:
        res = await client.post(url, json=payload)
    if res.status_code != 200:
        detail = res.text[:300]
        raise HTTPException(status_code=502, detail=f"Gemini image generation failed: {detail}")
    data = res.json()
    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    for part in parts:
        inline_data = part.get("inlineData") or part.get("inline_data")
        if inline_data and inline_data.get("data"):
            image_bytes = base64.b64decode(inline_data["data"])
            return save_image_bytes(image_bytes, inline_data.get("mimeType") or inline_data.get("mime_type") or "image/png")
    raise HTTPException(status_code=502, detail="Gemini did not return image data. Try a clearer image prompt.")


@router.post("/generate")
async def generate_image(payload: dict, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token_payload = decode_access_token(credentials.credentials)
    prompt = str(payload.get("prompt", "")).strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Please enter an image prompt")
    media_type = str(payload.get("media_type", "image")).lower()
    enhance_prompt = bool(payload.get("enhance_prompt", True))
    refined_prompt = await refine_visual_prompt(prompt, media_type, enhance_prompt)
    if media_type == "video":
        model_key = str(payload.get("model", "animated-svg")).lower()
        if model_key not in VIDEO_MODELS:
            raise HTTPException(status_code=400, detail="Unsupported video model")
        model_config = VIDEO_MODELS[model_key]
        if model_config.get("endpoint") == "svg":
            media_url = save_animated_svg_media(build_animated_prompt_svg(prompt, refined_prompt))
            record = GeneratedImage(user_id=token_payload.get("user_id"), prompt=refined_prompt, image_url=media_url)
            db.add(record)
            db.commit()
            return {
                "image_url": media_url,
                "media_url": media_url,
                "media_type": media_type,
                "model": model_key,
                "prompt": prompt,
                "refined_prompt": refined_prompt,
                "id": record.id,
            }
        if model_config.get("requires_key") and not SEEDREAM_API_KEY:
            raise HTTPException(
                status_code=400,
                detail=f"{model_config['label']} video requires SEEDREAM_API_KEY in backend .env. Use Animated SVG video, or add the key and restart the backend."
            )
        params = {**VIDEO_MODELS[model_key]["params"]}
        if SEEDREAM_API_KEY:
            params["key"] = SEEDREAM_API_KEY
        url = with_query(f"https://gen.pollinations.ai/video/{quote(refined_prompt, safe='')}", params)
    else:
        media_type = "image"
        model_key = str(payload.get("model", "flux")).lower()
        if model_key not in IMAGE_MODELS:
            raise HTTPException(status_code=400, detail="Unsupported image model")
        model_config = IMAGE_MODELS[model_key]
        if model_config["endpoint"] == "svg":
            roadmap = await build_roadmap_data(prompt, enhance_prompt)
            refined_prompt = json.dumps(roadmap, ensure_ascii=False)
            media_url = save_svg_media(build_roadmap_svg(roadmap))
            record = GeneratedImage(user_id=token_payload.get("user_id"), prompt=f"{roadmap['topic']} roadmap", image_url=media_url)
            db.add(record)
            db.commit()
            return {
                "image_url": media_url,
                "media_url": media_url,
                "media_type": media_type,
                "model": model_key,
                "prompt": prompt,
                "refined_prompt": refined_prompt,
                "id": record.id,
            }
        if model_config["endpoint"] == "gemini":
            media_url = await generate_gemini_image(refined_prompt)
            record = GeneratedImage(user_id=token_payload.get("user_id"), prompt=refined_prompt, image_url=media_url)
            db.add(record)
            db.commit()
            return {
                "image_url": media_url,
                "media_url": media_url,
                "media_type": media_type,
                "model": model_key,
                "prompt": prompt,
                "refined_prompt": refined_prompt,
                "id": record.id,
            }
        if model_config.get("requires_key") and not SEEDREAM_API_KEY:
            raise HTTPException(
                status_code=400,
                detail=f"{model_config['label']} requires SEEDREAM_API_KEY in backend .env. Add the key and restart the backend, or use FLUX / GPT Image / Fast image."
            )
        params = {"width": "1024", "height": "1024", "nologo": "true", **model_config["params"]}
        if SEEDREAM_API_KEY:
            params["key"] = SEEDREAM_API_KEY
        if model_config["endpoint"] == "gen":
            url = with_query(f"https://gen.pollinations.ai/image/{quote(refined_prompt, safe='')}", params)
        else:
            url = with_query(f"https://image.pollinations.ai/prompt/{quote(refined_prompt, safe='')}", params)
    request_headers = {"Authorization": f"Bearer {SEEDREAM_API_KEY}"} if SEEDREAM_API_KEY else {}
    async with httpx.AsyncClient(timeout=60.0) as client:
        res = await client.get(url, headers=request_headers)
        if res.status_code != 200:
            if media_type == "video":
                raise HTTPException(status_code=502, detail="Video generation is unavailable from the hosted provider. Add SEEDREAM_API_KEY or try the image models.")
            if res.status_code == 401:
                raise HTTPException(status_code=502, detail="Seedream rejected SEEDREAM_API_KEY. Check that the key is valid.")
            raise HTTPException(status_code=500, detail="Image generation failed")
    media_url = str(res.url)
    record = GeneratedImage(user_id=token_payload.get("user_id"), prompt=refined_prompt, image_url=media_url)
    db.add(record)
    db.commit()
    return {
        "image_url": media_url,
        "media_url": media_url,
        "media_type": media_type,
        "model": model_key,
        "prompt": prompt,
        "refined_prompt": refined_prompt,
        "id": record.id,
    }


@router.get("/history")
def history(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload = decode_access_token(credentials.credentials)
    return db.query(GeneratedImage).filter(GeneratedImage.user_id == payload.get("user_id")).order_by(GeneratedImage.created_at.desc()).all()


@router.delete("/{image_id}")
def delete_image(image_id: int, credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    payload = decode_access_token(credentials.credentials)
    record = db.query(GeneratedImage).filter(
        GeneratedImage.id == image_id,
        GeneratedImage.user_id == payload.get("user_id"),
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Image not found")
    db.delete(record)
    db.commit()
    return {"message": "Image deleted"}

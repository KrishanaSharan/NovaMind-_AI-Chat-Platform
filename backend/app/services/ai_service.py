import httpx
from fastapi import HTTPException
from app.config import GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, OLLAMA_BASE_URL


async def get_ai_response(provider: str, model: str, prompt: str):
    provider = provider.lower()
    if provider == "gemini":
        if not GEMINI_API_KEY:
            raise HTTPException(status_code=503, detail="Gemini is not configured on this server.")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(url, json=payload)
            if res.status_code != 200:
                raise HTTPException(status_code=502, detail="Gemini could not complete this request. Check the API key, model access, and quota.")
            data = res.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]

    if provider == "groq":
        if not GROQ_API_KEY:
            raise HTTPException(status_code=503, detail="Groq is not configured on this server.")
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
        payload = {"model": model, "messages": [{"role": "user", "content": prompt}]}
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(url, headers=headers, json=payload)
            if res.status_code != 200:
                raise HTTPException(status_code=502, detail="Groq could not complete this request. Check the API key, model access, and quota.")
            data = res.json()
            return data["choices"][0]["message"]["content"]

    if provider == "openrouter":
        if not OPENROUTER_API_KEY:
            raise HTTPException(status_code=503, detail="OpenRouter is not configured on this server.")
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}", "HTTP-Referer": "http://localhost", "X-Title": "AI Chat Platform"}
        payload = {"model": model, "messages": [{"role": "user", "content": prompt}]}
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(url, headers=headers, json=payload)
            if res.status_code != 200:
                raise HTTPException(status_code=502, detail="OpenRouter could not complete this request. Check the API key, model access, and quota.")
            data = res.json()
            return data["choices"][0]["message"]["content"]

    if provider == "ollama":
        url = f"{OLLAMA_BASE_URL}/api/generate"
        payload = {"model": model, "prompt": prompt, "stream": False}
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                res = await client.post(url, json=payload)
        except httpx.ConnectError:
            raise HTTPException(status_code=503, detail="Ollama is not running. Start Ollama, then run: ollama pull mistral")
        except httpx.TimeoutException:
            raise HTTPException(status_code=504, detail="Ollama Mistral took too long to answer. Try a smaller PDF or ask a shorter question.")
        if res.status_code != 200:
            raise HTTPException(status_code=502, detail="Ollama could not run Mistral. Run: ollama pull mistral")
        try:
            data = res.json()
            return data["response"]
        except Exception:
            raise HTTPException(status_code=502, detail="Ollama returned an unexpected response.")

    raise HTTPException(status_code=400, detail="Unsupported AI provider.")

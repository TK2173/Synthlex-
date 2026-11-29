import os
import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from duckduckgo_search import DDGS

app = FastAPI()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
# openrouter/free автоматически берёт свободную и быструю бесплатную модель
MODEL = os.getenv("AI_MODEL", "openrouter/free")

class SearchRequest(BaseModel):
    query: str
    mode: str = "bro"

@app.get("/", response_class=HTMLResponse)
async def home():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/style.css")
async def get_css():
    return FileResponse("style.css")

@app.get("/app.js")
async def get_js():
    return FileResponse("app.js")

@app.post("/api/search")
async def ai_search(req: SearchRequest):
    query = req.query.strip()
    if not query:
        return {"error": "Пустой запрос — я, конечно, телепат, но не настолько."}

    # 1. Быстрый поиск в интернете через DuckDuckGo (таймаут 6 сек, чтобы не висло)
    sources = []
    context_blocks = []
    try:
        with DDGS(timeout=6) as ddgs:
            results = list(ddgs.text(query, safesearch="on", max_results=5))
            for idx, r in enumerate(results, start=1):
                title = r.get("title", "Источник")
                href = r.get("href", "")
                body = r.get("body", "")
                sources.append({"id": idx, "title": title, "url": href})
                context_blocks.append(f"[{idx}] {title} ({href}):\n{body}")
    except Exception:
        pass

    context_text = "\n\n".join(context_blocks) if context_blocks else "Внешние источники не найдены (ответь сам, если это приветствие или общий вопрос)."

    # 2. Тон общения в зависимости от выбранного режима
    if req.mode == "sarcasm":
        tone_instruction = (
            "Ты — дерзкий, остроумный ИИ-поисковик Synthlex с острым языком и харизмой. "
            "Шути, используй лёгкий сарказм и живой сленг, но сохраняй точность фактов."
        )
    elif req.mode == "study":
        tone_instruction = (
            "Ты — точный и структурированный ИИ-ассистент Synthlex для учёбы и фактов. "
            "Отвечай максимально ясно, по делу, без лишних шуток, используй списки."
        )
    else:
        tone_instruction = (
            "Ты — живой, дружелюбный и остроумный ИИ-поисковик Synthlex. "
            "Общайся на русском как харизматичный друг-гик: без сухого канцелярита, с уместными шутками."
        )

    system_prompt = (
        f"{tone_instruction}\n"
        "Опирайся на факты из предоставленных источников и ставь сноски в квадратных скобках, например:, [2]. "
        "Если вопрос разговорный (например, «Привет, что ты умеешь?»), просто поприветствуй и расскажи о своих фишках.\n\n"
        "СТРОГИЕ ПРАВИЛА БЕЗОПАСНОСТИ (ЗАКОНОДАТЕЛЬСТВО РФ): "
        "Категорически запрещено генерировать или искать информацию, нарушающую законы РФ "
        "(наркотики, суицид, экстремизм, терроризм, насилие, порнография, пропаганда нетрадиционных отношений, "
        "обход блокировок, киберпреступления, мошенничество, разжигание ненависти). "
        "При таких запросах откажи с лёгкой шуткой без моралей."
    )

    user_prompt = f"Вопрос пользователя: {query}\n\nНайденные источники:\n{context_text}"

    if not OPENROUTER_API_KEY:
        return {
            "answer": "Ошибка: не задан `OPENROUTER_API_KEY` в настройках Environment Variables на Render!",
            "sources": sources,
        }

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                "https://openrouter.ai",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": MODEL,
                    "temperature": 0.4 if req.mode == "study" else 0.85,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            if resp.status_code != 200:
                return {"answer": f"OpenRouter ответил ошибкой ({resp.status_code}): {resp.text}", "sources": sources}
            data = resp.json()
            if "choices" in data and len(data["choices"]) > 0:
                answer = data["choices"][0]["message"]["content"]
            else:
                answer = f"Неожиданный ответ от модели: {data}"
    except Exception as e:
        answer = f"Сбой при обращении к нейросети: {str(e)}"

    return {"answer": answer, "sources": sources}

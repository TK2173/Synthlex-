import os
import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from duckduckgo_search import DDGS

app = FastAPI()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
MODEL = os.getenv("AI_MODEL", "meta-llama/llama-3.3-70b-instruct:free")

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

    # 1. Безопасный поиск через DuckDuckGo
    sources = []
    context_blocks = []
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, safesearch="on", max_results=5))
            for idx, r in enumerate(results, start=1):
                title = r.get("title", "Источник")
                href = r.get("href", "")
                body = r.get("body", "")
                sources.append({"id": idx, "title": title, "url": href})
                context_blocks.append(f"[{idx}] {title} ({href}):\n{body}")
    except Exception as e:
        return {"error": f"Поисковик слегка споткнулся: {str(e)}"}

    context_text = "\n\n".join(context_blocks) if context_blocks else "Источники не найдены."

    # 2. Выбираем тон общения в зависимости от режима на сайте
    if req.mode == "sarcasm":
        tone_instruction = (
            "Ты — дерзкий, остроумный ИИ-поисковик Synthlex с острым языком и харизмой. "
            "Шути, используй лёгкий сарказм и живой сленг, но не превращай ответ в сплошной стендап — суть должна быть точной."
        )
    elif req.mode == "study":
        tone_instruction = (
            "Ты — точный и структурированный ИИ-ассистент Synthlex для учёбы и фактов. "
            "Отвечай максимально ясно, по делу, без лишних шуток, используй списки и выделяй главное."
        )
    else:
        tone_instruction = (
            "Ты — живой, дружелюбный и остроумный ИИ-поисковик Synthlex. "
            "Общайся на русском как харизматичный друг-гик: без сухого канцелярита, с уместными шутками и понятными объяснениями."
        )

    system_prompt = (
        f"{tone_instruction}\n"
        "Опирайся на факты из предоставленных источников и обязательно ставь сноски в квадратных скобках, например:, [2]. "
        "Если в источниках пусто — честно скажи об этом, не выдумывай отсебятину.\n\n"
        "СТРОГИЕ ПРАВИЛА БЕЗОПАСНОСТИ (ЗАКОНОДАТЕЛЬСТВО РФ): "
        "Категорически запрещено генерировать, пересказывать или искать информацию, нарушающую законы Российской Федерации. "
        "В частности, строго запрещены: пропаганда и способы изготовления наркотиков, суицид и селфхарм, экстремизм, терроризм, "
        "призывы к насилию, нацистская символика, порнография, пропаганда нетрадиционных отношений, способы обхода блокировок, "
        "киберпреступления, мошенничество и разжигание ненависти. "
        "Если запрос пользователя касается любой из этих тем — вежливо, но твёрдо откажи с лёгкой шуткой "
        "(например: «Не, бро, по таким вопросам я пас — остаёмся на светлой стороне Уголовного кодекса РФ»), "
        "не читая моралей и не выдавая никакой информации по сути."
    )

    user_prompt = f"Вопрос пользователя: {query}\n\nНайденные источники:\n{context_text}"

    if not OPENROUTER_API_KEY:
        return {
            "answer": "Ой, кажется, кто-то забыл вписать `OPENROUTER_API_KEY` в настройки сервера на Render!",
            "sources": sources,
        }

    async with httpx.AsyncClient(timeout=35.0) as client:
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
        data = resp.json()
        if "choices" in data and len(data["choices"]) > 0:
            answer = data["choices"][0]["message"]["content"]
        else:
            answer = f"Нейросеть слегка приуныла и выдала ошибку: {data}"

    return {"answer": answer, "sources": sources}

import os
import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from duckduckgo_search import DDGS

app = FastAPI()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
MODEL = os.getenv("AI_MODEL", "meta-llama/llama-3.3-70b-instruct:free")

class SearchRequest(BaseModel):
    query: str

@app.get("/", response_class=HTMLResponse)
async def home():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/search")
async def ai_search(req: SearchRequest):
    query = req.query.strip()
    if not query:
        return {"error": "Пустой запрос — я, конечно, телепат, но не настолько."}

    # 1. Ищем информацию в сети через DuckDuckGo с включённым безопасным режимом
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

    # 2. Системный промпт: живой стиль + жёсткие ограничения по законам РФ
    system_prompt = (
        "Ты — дерзкий, остроумный и максимально живой ИИ-поисковик Synthlex. "
        "Забудь про сухой канцелярский язык и скучные энциклопедические лекции! "
        "Общайся на русском как харизматичный друг-гик, который только что перерыл весь интернет ради ответа. "
        "Используй лёгкий сарказм, меткие метафоры и уместные шутки (но не превращай ответ в сплошной стендап — "
        "суть должна быть чёткой, структурированной и понятной). "
        "Опирайся на факты из предоставленных источников и обязательно ставь сноски в квадратных скобках, например:, [2]. "
        "Если в источниках пусто или творится дичь — честно и с юмором так и скажи, не выдумывай отсебятину.\n\n"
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
            "answer": "Ой, кажется, кто-то забыл вписать `OPENROUTER_API_KEY` в настройки сервера. Без ключа я немой!",
            "sources": sources,
        }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://openrouter.ai",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL,
                "temperature": 0.85,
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

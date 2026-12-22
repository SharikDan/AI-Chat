# AI Chat

Минималистичный чат к любой OpenAI-совместимой нейронке (OpenAI, OpenRouter, Groq, DeepSeek и т.д.).

## Как вставить свой ключ
Открой `app.py`, найди строку:

```python
DEFAULT_API_KEY = ""
```

и вставь ключ. При сборке он «зашьётся» в exe.
Также ключ можно ввести прямо в окне программы (поле **API Key**).

## Смена провайдера
В `app.py`:
- `DEFAULT_BASE_URL` — например `https://openrouter.ai/api/v1` или `https://api.groq.com/openai/v1`
- `DEFAULT_MODEL` — имя модели (напр. `anthropic/claude-3.5-sonnet`, `llama-3.1-70b-versatile`)

## Сборка exe через GitHub
1. Запушь проект в репозиторий на GitHub.
2. Открой вкладку **Actions** → **Build Windows EXE** → **Run workflow** (или просто сделай push в `main`).
3. Через ~1 минуту внизу страницы появится артефакт **AIChat-Windows**, внутри — `AIChat.exe`.
4. Скачай, распакуй, запускай — установка не требуется.
from analyst.core.config import settings

def get_client():
    if not settings.groq_api_key:
        raise RuntimeError("Configure GROQ_API_KEY to use question planning.")
    from groq import Groq
    return Groq(api_key=settings.groq_api_key, timeout=30, max_retries=1)

def complete(prompt: str) -> str:
    result = get_client().chat.completions.create(
        messages=[{"role": "user", "content": prompt}], model=settings.groq_model
    )
    return result.choices[0].message.content

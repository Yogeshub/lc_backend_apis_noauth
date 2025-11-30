# app/utils/llm_client.py
import os
import httpx
import litellm

if os.getenv("DISABLE_SSL_VERIFY", "false").lower() == "true":
    litellm.client_session = httpx.Client(verify=False)

def get_llm():
    from crewai import LLM
    return LLM(
        model=os.getenv("LLM_MODEL", "groq/llama-3.3-70b-versatile"),
        temperature=float(os.getenv("LLM_TEMPERATURE", "0.1")),
        api_key=os.getenv("GROQ_API_KEY")
    )

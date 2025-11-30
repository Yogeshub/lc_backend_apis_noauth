# app/agents/lc_extractor_agent.py
import json
from crewai import Agent, Task, Crew
from app.utils.llm_client import get_llm

def extract_lc_details(lc_text: str):
    llm = get_llm()
    extractor = Agent(
        role="LC Extractor",
        goal="Extract key fields from LC doc, return strict JSON",
        llm=llm,
        allow_delegation=False,
        verbose=False,
    )
    task = Task(
        description=f"""
Extract the most important fields from the following Letter of Credit (LC) document and return ONLY a valid JSON object.
Document:
{lc_text}
""",
        expected_output="Valid JSON object",
        agent=extractor,
    )
    crew = Crew(agents=[extractor], tasks=[task], verbose=False)
    result = crew.kickoff()

    try:
        return json.loads(str(result).strip())
    except Exception:
        # fallback: return raw output
        return {"raw_output": str(result)}

# app/agents/document_extractor_agent.py
import json
from crewai import Agent, Task, Crew
from app.utils.llm_client import get_llm

def extract_document_details(doc_text: str):
    llm = get_llm()
    extractor = Agent(
        role="Document Extractor",
        goal="Extract structured fields from supporting documents",
        llm=llm,
        allow_delegation=False,
        verbose=False,
    )
    task = Task(
        description=f"""
Extract key fields from the following supporting document. Return a JSON object.
Document:
{doc_text}
""",
        expected_output="Valid JSON object",
        agent=extractor,
    )
    crew = Crew(agents=[extractor], tasks=[task], verbose=False)
    result = crew.kickoff()
    try:
        return json.loads(str(result).strip())
    except Exception:
        return {"raw_output": str(result)}

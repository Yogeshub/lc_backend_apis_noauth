# app/agents/discrepancy_agent.py
import json
import pandas as pd
from crewai import Agent, Task, Crew
from app.utils.llm_client import get_llm

def run_discrepancy_check(lc_data: dict, doc_results: list):
    llm = get_llm()
    checker = Agent(
        role="Discrepancy Checker",
        goal="Compare LC fields with supporting docs and flag matches/mismatches",
        llm=llm,
        allow_delegation=False,
        verbose=False,
    )

    tables = []
    for doc in doc_results:
        doc_text = json.dumps(doc.get("data", {}))
        instructions = f"""
Compare LC data: {json.dumps(lc_data)} with Document data: {doc_text}.
Return JSON array of rows: [{{"Field":"...", "LC Value":"...", "Document Value":"...", "Status":"..."}}]
"""
        task = Task(description=instructions, expected_output="JSON array", agent=checker)
        crew = Crew(agents=[checker], tasks=[task], verbose=False)
        result = crew.kickoff()
        try:
            rows = json.loads(str(result).strip())
        except Exception:
            # fallback simple rule-based
            rows = []
            for field, lc_val in lc_data.items():
                doc_val = doc.get("data", {}).get(field, "")
                status = "❌ Mismatch"
                if str(lc_val).strip().lower() == str(doc_val).strip().lower():
                    status = "✅ Match"
                rows.append({"Field": field, "LC Value": lc_val, "Document Value": doc_val, "Status": status})
        tables.append({"file": doc.get("file_name"), "table": pd.DataFrame(rows)})
    return tables

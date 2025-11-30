# app/agents/compliance_agent.py
import json
import shutil
from pathlib import Path
from crewai import Agent, Task, Crew
from app.utils.llm_client import get_llm

def run_compliance_check(lc_data, discrepancy_tables, ucp_db, lc_file_path, supporting_file_paths, processed_dir: Path):
    llm = get_llm()
    compliance_agent = Agent(
        role="Compliance Officer",
        goal="Evaluate LC against UCP 600 and provide JSON summary",
        llm=llm,
        allow_delegation=False,
        verbose=False,
    )

    # retrieve relevant ucp chunks
    query = json.dumps(lc_data)
    ucp_chunks = ucp_db.similarity_search(query, k=3) if ucp_db else []
    ucp_context = "\n\n".join([doc.page_content for doc in ucp_chunks])

    task_desc = f"""
Review LC details: {json.dumps(lc_data)}
Relevant UCP chunks: {ucp_context}
Return JSON: {{ "overall_status": "Accepted|Rejected", "ucp compliance issues": [...], "recommendation":"..." }}
"""
    task = Task(description=task_desc, expected_output="JSON", agent=compliance_agent)
    crew = Crew(agents=[compliance_agent], tasks=[task], verbose=False)
    result = crew.kickoff()

    try:
        compliance_result = json.loads(str(result).strip())
    except Exception:
        compliance_result = {"raw_output": str(result)}

    # create audit log (simplified)
    audit_log = {"lc": lc_data, "result": compliance_result}

    # move files to processed if accepted
    if compliance_result.get("overall_status") == "Accepted":
        for p in [lc_file_path] + supporting_file_paths:
            try:
                if p:
                    src = Path(p)
                    dst = processed_dir / src.name
                    shutil.copy(str(src), str(dst))
            except Exception:
                pass

    return compliance_result, audit_log

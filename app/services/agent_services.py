# app/services/agent_services.py
import os, json
from crewai import Agent, Task, Crew, LLM
from app.tools.pdf_reader import read_pdf_text
from app.tools.ucp_loader import load_ucp_db_from_dir

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

def run_lc_extractor(lc_text: str):
    extractor = Agent(
        role="LC Extractor",
        goal="Extract key fields from a Letter of Credit (LC) document",
        backstory="Expert in trade finance, return only JSON",
        llm=LLM(model="groq/llama-3.3-70b-versatile", temperature=0.1, api_key=GROQ_API_KEY),
        allow_delegation=False,
        verbose=False,
    )
    task = Task(description=lc_text, expected_output="JSON", agent=extractor)
    crew = Crew(agents=[extractor], tasks=[task], verbose=False)
    result = crew.kickoff()
    try:
        return json.loads(str(result).strip())
    except:
        return {"raw_output": str(result)}

def run_doc_extractor(doc_text: str):
    extractor = Agent(
        role="Document Extractor",
        goal="Extract structured fields from PDF",
        backstory="Expert in trade finance",
        llm=LLM(model="groq/llama-3.3-70b-versatile", temperature=0.1, api_key=GROQ_API_KEY),
        allow_delegation=False,
        verbose=False,
    )
    task = Task(description=doc_text, expected_output="JSON", agent=extractor)
    crew = Crew(agents=[extractor], tasks=[task], verbose=False)
    result = crew.kickoff()
    try:
        return json.loads(str(result).strip())
    except:
        return {"raw_output": str(result)}

def run_discrepancy_check(lc_data: dict, doc_results: list):
    # simplified: compare LC fields with doc fields
    tables = []
    for doc in doc_results:
        rows = []
        for field, lc_val in lc_data.items():
            doc_val = doc["data"].get(field, "")
            status = "✅ Match" if str(lc_val).strip().lower() == str(doc_val).strip().lower() else "❌ Mismatch"
            rows.append({"Field": field, "LC Value": lc_val, "Document Value": doc_val, "Status": status})
        tables.append({"file": doc["file_name"], "table": rows})
    return tables


# def run_compliance_check(lc_data: dict, discrepancy_tables: list, ucp_dir: str = None, lc_file_path: str = None, supporting_file_paths: list = []):
#     # simplified: return status
#     overall_status = "Accepted" if all(
#         all(row["Status"] == "✅ Match" for row in table["table"])
#         for table in discrepancy_tables
#     ) else "Rejected"
#     return {"overall_status": overall_status, "discrepancy_tables": discrepancy_tables}


def run_compliance_check(lc_data: dict, discrepancy_tables: list, ucp_persist_dir: str, lc_file_path: str, supporting_file_paths: list[str]):
    # load ucp vector db if present
    ucp_context = ""
    try:
        if ucp_persist_dir and os.path.exists(ucp_persist_dir):
            ucp_db = load_ucp_db_from_dir(ucp_persist_dir)
            retrieved = ucp_db.similarity_search(json.dumps(lc_data), k=3)
            ucp_context = "\n\n".join([doc.page_content for doc in retrieved])
    except Exception:
        ucp_context = ""

    llm_obj = LLM(model="groq/llama-3.3-70b-versatile", temperature=0.1, api_key=GROQ_API_KEY)

    compliance_agent = Agent(
        role="Compliance Officer",
        goal="Ensure a trade finance transaction is fully compliant with UCP 600 regulations.",
        backstory="You are a compliance expert reviewing trade finance transactions against UCP 600 rules.",
        llm=llm_obj,
        tools=[],
        allow_delegation=False,
        verbose=False,
    )

    task_text = f"""
Review LC details and discrepancy tables. Relevant UCP context:
{ucp_context}

LC Data:
{json.dumps(lc_data)}

Discrepancy tables: {json.dumps(discrepancy_tables)}

Return a JSON object with:
{{"overall_status":"Accepted" | "Rejected", "ucp compliance issues":[...], "recommendation":"string"}}
"""
    task = Task(description=task_text, expected_output="JSON object", agent=compliance_agent)
    crew = Crew(agents=[compliance_agent], tasks=[task], verbose=False)
    result = crew.kickoff()
    try:
        parsed = json.loads(str(result).strip())
    except Exception:
        parsed = {"raw_output": str(result)}
    # Move/copy files if accepted (caller can handle)
    return parsed

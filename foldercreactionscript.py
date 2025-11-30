from pathlib import Path

# Base project directory
base_dir = Path("backend")

# Directories to create
dirs = [
    base_dir / "app",
    base_dir / "app" / "agents",
    base_dir / "app" / "tools",
    base_dir / "app" / "utils",
    base_dir / "storage",
]

# Files to create
files = [
    base_dir / "app" / "main.py",
    base_dir / "app" / "database.py",
    base_dir / "app" / "models.py",
    base_dir / "app" / "schemas.py",
    base_dir / "app" / "crud.py",

    base_dir / "app" / "agents" / "__init__.py",
    base_dir / "app" / "agents" / "lc_extractor_agent.py",
    base_dir / "app" / "agents" / "document_extractor_agent.py",
    base_dir / "app" / "agents" / "discrepancy_agent.py",
    base_dir / "app" / "agents" / "compliance_agent.py",

    base_dir / "app" / "tools" / "pdf_reader.py",
    base_dir / "app" / "tools" / "ucp_loader.py",

    base_dir / "app" / "utils" / "file_utils.py",
    base_dir / "app" / "utils" / "llm_client.py",

    base_dir / "lc.db",   # SQLite DB file placeholder
]

def create_structure():
    # Create directories
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    # Create files (empty if not exist)
    for f in files:
        f.touch(exist_ok=True)

    print(f"Project structure created under: {base_dir.resolve()}")

if __name__ == "__main__":
    create_structure()

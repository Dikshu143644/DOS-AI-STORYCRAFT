# DOS AI STORYCRAFT — User & Developer Guide

## Quick Start

### 1. Install Dependencies
> Note on Windows 11 systems with Application Control policies blocking `pip.exe`: use `python -m pip`.

```powershell
python -m pip install -r requirements.txt
```

### 2. Inspect System & Adapters
```powershell
python -m dos_storycraft.cli status
python -m dos_storycraft.cli agents
python -m dos_storycraft.cli skills
python -m dos_storycraft.cli workflows
```

### 3. Produce a Video from a Natural-Language Brief
```powershell
python -m dos_storycraft.cli produce `
  --title "Kitten in the Moonlight" `
  --brief "Create a 30-second emotional animated story about a kitten that loses its mother and finds a new family." `
  --duration 30 `
  --quality preview
```

### 4. Run the 3 Mandatory Studio Demonstrations (30s each)
```powershell
python demos/run_demos.py
```

### 5. Launch the DOS Studio OS Dashboard
```powershell
python -m dos_storycraft.cli dashboard --port 8765
```
Then open `http://127.0.0.1:8765`.

### 6. Run Automated Tests
```powershell
pytest -v
```

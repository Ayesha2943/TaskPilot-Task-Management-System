# ProofHire AI

**Evidence-based resume and GitHub skill matching.**
Most resume matchers compare a resume to a job description and stop. ProofHire AI also checks whether a candidate's public GitHub repositories contain evidence for the skills they claim.

<img width="1280" height="1500" alt="app-result" src="https://github.com/user-attachments/assets/6741da0a-5134-46fe-a1b9-152bc6629d75" />


## What it does
- Reads a text-based **PDF resume** and extracts skills from a fixed skill list.
- Reads a **job description** and splits skills into mandatory and preferred.
- Optionally analyses a **public GitHub profile** (with the user's permission) for evidence of each skill.
- Produces an **explainable match score**, a skill table and a list of skill gaps.

## How the score works
`Score = 0.40 x similarity + 0.30 x mandatory coverage + 0.20 x GitHub evidence + 0.10 x preferred coverage`

| Component | Meaning |
|---|---|
| Similarity | Text similarity between resume and job: TF-IDF by default, MiniLM embeddings if enabled |
| Mandatory coverage | Share of required skills found on the resume |
| GitHub evidence | Repositories that use the skill: README mention only is weaker, language or `requirements.txt` is stronger |
| Preferred coverage | Share of nice-to-have skills found on the resume |

If GitHub is not analysed, that component is left out and the other weights are rescaled. **The weights are starting guesses and have not been validated.**

## Architecture
<img width="1221" height="526" alt="architecture" src="https://github.com/user-attachments/assets/075fabd4-4cb6-41de-b160-31bbdf9ee180" />


```
frontend/   Streamlit interface
backend/    FastAPI endpoints (/health, /resume, /match)
ai_engine/  PDF parsing, skill extraction, GitHub analysis, matching
tests/      Automated tests (pytest)
```

## Run it locally
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
python -m uvicorn backend.main:app --reload
```
In a second terminal:
```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run frontend/app.py
```
Open `http://localhost:8501`. API docs are at `http://127.0.0.1:8000/docs`.

Optional settings, set in the backend terminal:
- `$env:GITHUB_TOKEN = "..."` raises the GitHub rate limit from 60 to 5,000 requests per hour. Use a fine-grained token with public-repository access only, and never commit it.
- `$env:USE_EMBEDDINGS = "1"` switches similarity to MiniLM (needs `pip install sentence-transformers`).

## Privacy and security
- Only PDF files up to 5 MB are accepted, and nothing is stored on disk or in a database.
- GitHub analysis needs explicit permission, reads only public data and never runs repository code.
- Secrets come from environment variables, not from the code.

## Known limitations
These were found by testing, and they are the next things to improve.
- **Skills come from a fixed list.** A finance job description (tested with a fund-operations role) initially returned no skills, so the list had to be extended. Other fields need their own skills.
- Negations such as "no experience in Java" still count as a mention.
- "Would be of benefit" style wording is not yet recognised as preferred.
- The GitHub analysis reads languages, README files and the root `requirements.txt` of up to 10 recent non-fork repositories. It does not read source code, and evidence is not proof of ability or authorship.
- Scanned (image-only) PDFs are not supported.
- The score has not been evaluated against labelled data, so it should not be used to make hiring decisions.

## Roadmap
- [ ] Labelled evaluation set with precision, recall and F1 for skill extraction
- [ ] Compare TF-IDF against MiniLM embeddings
- [ ] Learning roadmap and interview questions from skill gaps (LLM)
- [ ] Database, RAG career assistant and recruiter dashboard
- [ ] Docker, CI with GitHub Actions and deployment

## Tech stack
Python, FastAPI, Streamlit, scikit-learn, pypdf, pandas, pytest. Optional: sentence-transformers.

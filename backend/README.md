# SAARTHI Backend

FastAPI + PostgreSQL 17 backend foundation for **SAARTHI** (Chhatrapati Sambhajinagar, Maharashtra, India).

## Setup

1. Create and activate a virtual environment inside `backend/`:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Create `.env` from `.env.example` and enter your PostgreSQL credentials:
   ```powershell
   Copy-Item .env.example .env
   ```

3. Ensure the `saarthi` database and dedicated user exist in PostgreSQL 17, then run migrations:
   ```powershell
   alembic upgrade head
   ```

4. Start the API server:
   ```powershell
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

5. Open interactive Swagger docs at `http://127.0.0.1:8000/docs`.

6. Run tests:
   ```powershell
   pytest
   ```

# AgencyDesk

AgencyDesk is a multi-tenant client & project management platform built for agency-client work. 

## Tech Stack
- **Backend**: FastAPI (Python), SQLAlchemy, asyncpg
- **Database**: PostgreSQL
- **Frontend**: React (Vite + TypeScript), Tailwind CSS v4, React Router, React Query

## Setup Instructions

### 1. Database
Ensure you have Docker installed, then start the PostgreSQL database:
```bash
docker run --name agencydesk-db -e POSTGRES_USER=agencydesk -e POSTGRES_PASSWORD=agencydesk -e POSTGRES_DB=agencydesk -p 5433:5432 -d postgres:15-alpine
```
*(Note: Using port 5433 locally to avoid conflicts with existing postgres installations)*

### 2. Backend Setup
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt # (or install manually as per the env)

# Apply migrations
alembic upgrade head

# Run the seed script (populates Tenants, Users, Projects, Tasks)
python seed.py

# Run the verification script (proves RLS and visibility rules)
python verify.py

# Start the server
uvicorn app.main:app --reload
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

## Testing Edge Cases
You can verify the strict isolation rules by running the `backend/verify.py` script. It programmatically logs in as different users and tests:
- Tenant A cannot access Tenant B's data (enforced by PostgreSQL Row-Level Security).
- Client users cannot see internal tasks.
- A single email can belong to multiple tenants with different roles.

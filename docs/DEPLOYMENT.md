# Deployment Guide

## Option 1: Docker Compose (Recommended)

```bash
cp .env.example .env
# Update JWT_SECRET_KEY and POSTGRES_PASSWORD in .env
docker compose up --build -d
```

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000`
- Swagger Docs: `http://localhost:8000/docs`

## Option 2: Manual Local Development

### Backend
```bash
cd backend
pip install -r requirements-dev.txt
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Production Checklist
- Set `APP_ENV=production` and `DEBUG=false`.
- Use a 32+ byte random `JWT_SECRET_KEY`.
- Configure `DATABASE_URL` to managed PostgreSQL 16.
- Restrict `CORS_ORIGINS` to your production frontend domain.

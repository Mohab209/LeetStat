# LeetStat

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square) ![React](https://img.shields.io/badge/React-20232A?style=flat-square) ![TypeScript](https://img.shields.io/badge/TypeScript-555555?style=flat-square) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-555555?style=flat-square)

A bilingual (Arabic and English) practice platform for statistics problems, with AI-generated questions, code execution in Python or R, and a per-user skill profile called StatDNA.

**Live:** https://leetstat-tau.vercel.app

## Features

- Problems across nine topics, from descriptive statistics to Bayesian statistics and time series.
- Three answer types: multiple choice, fill in the value, and code (Python or R).
- AI feedback on your written solution steps.
- StatDNA: scores per topic, recommended problems and a daily challenge.
- Accounts, dark and light themes, Arabic and English interface.

## Tech stack

| Layer | Tools |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, TanStack Query, Zustand |
| Backend | FastAPI, SQLAlchemy (async), PostgreSQL |
| AI | Groq, Cerebras, OpenRouter |
| Deployment | Vercel (frontend), Railway with Docker (backend) |

## Project structure

```text
backend/app/routers    auth, problems, submissions, dna
backend/app/services   AI generation, grading, code runner, recommender, StatDNA
frontend/src           pages, components, stores, translations
```

## Run locally

Needs Python 3.12, Node.js and PostgreSQL.

```bash
# backend
cd backend
pip install -r requirements.txt
cp .env.example .env          # set DATABASE_URL, SECRET_KEY and the AI keys
uvicorn app.main:app --reload

# frontend, in a second terminal
cd frontend
npm install
npm run dev
```

The frontend runs on http://localhost:5173 and proxies `/api` to the backend; the API docs are at http://localhost:8000/docs. Code questions in R need `Rscript` installed. The code runner relies on Unix resource limits.

---

**Mohab Ahmed** · Junior Data Analyst | Data Analysis Instructor | PL-300

[LinkedIn](https://www.linkedin.com/in/mohabhigazy) · [More projects](https://github.com/Mohab209)

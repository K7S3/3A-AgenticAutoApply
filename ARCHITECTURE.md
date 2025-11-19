# 3A (AgenticAutoApply) Architecture

## System Overview

3A is a local, Docker-based job search and auto-apply agent that helps users discover jobs, tailor resumes, and automatically apply to positions across multiple platforms.

## Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            USER BROWSER                                  │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ HTTP
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         FRONTEND (React + Vite)                          │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┬──────────┐  │
│  │  Home    │  Jobs    │  Job     │ Profile  │ Settings │  Logs    │  │
│  │ Dashboard│  Table   │ Detail   │  Page    │  Page    │  Page    │  │
│  └──────────┴──────────┴──────────┴──────────┴──────────┴──────────┘  │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │ REST API (JSON)
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          API (FastAPI)                                   │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │  Routes: /users, /jobs, /apply, /resumes, /settings, /logs      │  │
│  └───────────────────────────┬──────────────────────────────────────┘  │
│                              │                                          │
│  ┌───────────────────────────▼──────────────────────────────────────┐  │
│  │                    Services Layer                                 │  │
│  │  ┌─────────────┬─────────────┬─────────────┬─────────────────┐  │  │
│  │  │ LLM Router  │  Resume     │   Job       │   Platform      │  │  │
│  │  │ (OpenAI +   │  Tailoring  │ Discovery   │   Detection     │  │  │
│  │  │ Anthropic)  │             │             │                 │  │  │
│  │  └─────────────┴─────────────┴─────────────┴─────────────────┘  │  │
│  │  ┌──────────────────────────────────────────────────────────┐   │  │
│  │  │         Platform Scrapers (Playwright-based)             │   │  │
│  │  │  LinkedIn | Greenhouse | Workday | Indeed | Eightfold    │   │  │
│  │  └──────────────────────────────────────────────────────────┘   │  │
│  │  ┌──────────────────────────────────────────────────────────┐   │  │
│  │  │         Auto-Apply Strategies (Platform-specific)        │   │  │
│  │  │  LinkedIn | Greenhouse | Workday | Indeed | Eightfold    │   │  │
│  │  └──────────────────────────────────────────────────────────┘   │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└────────────────┬──────────────────────────────┬─────────────────────────┘
                 │                              │
                 │ Async Tasks                  │ DB Queries
                 ▼                              ▼
┌─────────────────────────────┐  ┌─────────────────────────────────────┐
│   CELERY WORKERS            │  │      POSTGRESQL DATABASE            │
│  ┌──────────────────────┐   │  │  ┌────────────────────────────┐   │
│  │ Job Discovery Tasks  │   │  │  │ Tables:                    │   │
│  │ - Search jobs        │   │  │  │  - users                   │   │
│  │ - Crawl platforms    │   │  │  │  - resumes                 │   │
│  └──────────────────────┘   │  │  │  - jobs                    │   │
│  ┌──────────────────────┐   │  │  │  - job_status              │   │
│  │ Auto-Apply Tasks     │   │  │  │  - job_logs                │   │
│  │ - Fill forms         │   │  │  │  - job_screenshots         │   │
│  │ - Upload resumes     │   │  │  │  - job_board_credentials   │   │
│  │ - Submit apps        │   │  │  │  - llm_answer_cache        │   │
│  └──────────────────────┘   │  │  └────────────────────────────┘   │
└────────────┬────────────────┘  └─────────────────────────────────────┘
             │ Task Queue
             ▼
┌─────────────────────────────┐
│        REDIS                │
│  - Celery message broker    │
│  - Task result backend      │
│  - Rate limiting            │
└─────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                     EXTERNAL SERVICES                                    │
│  ┌──────────────┬──────────────┬─────────────────────────────────────┐ │
│  │ OpenAI API   │ Anthropic    │  Job Platforms                      │ │
│  │ (gpt-4o-mini)│ (Claude      │  (LinkedIn, Greenhouse, etc.)       │ │
│  │              │  Haiku)      │                                     │ │
│  └──────────────┴──────────────┴─────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Job Discovery Flow
```
User clicks "Discover Jobs"
    ↓
Frontend → API → Celery Task: discover_jobs_for_user(user_id)
    ↓
Celery spawns parallel tasks for each platform
    ↓
Each platform scraper:
  - Logs in (if credentials exist)
  - Searches jobs based on user preferences
  - Parses job listings
  - Extracts: title, company, location, description, URL
  - Stores in DB as Job records with status="discovered"
    ↓
Job records visible in frontend Jobs Table
```

### 2. Resume Tailoring Flow
```
User selects job → clicks "Tailor Resume"
    ↓
Frontend sends: job_id, base_resume_id
    ↓
API:
  - Fetches job description
  - Fetches resume text
  - Calls LLM (cheap model: gpt-4o-mini or Claude Haiku)
  - LLM analyzes JD, suggests tailored resume
    ↓
Frontend displays side-by-side comparison
User can download tailored version
```

### 3. Auto-Apply Flow
```
User clicks "Auto-Apply" on a job
    ↓
Frontend → API → Celery Task: auto_apply_to_job(job_id, user_id)
    ↓
Apply Orchestrator:
  1. Detects platform (LinkedIn, Greenhouse, etc.)
  2. Loads appropriate ApplyStrategy
  3. Checks for credentials, logs in if needed
  4. Navigates to job URL
  5. Detects form fields
  6. Fills fields with user data
  7. For custom questions → calls LLM (checks cache first)
  8. Generates tailored resume → uploads
  9. Takes screenshots at key stages
  10. Submits application
  11. Updates job_status to "applied" or "failed"
  12. Logs all actions to job_logs
    ↓
Status updates visible in frontend
```

## Technology Stack

### Backend
- **Language**: Python 3.11
- **Framework**: FastAPI (async web framework)
- **ORM**: SQLAlchemy 2.0
- **Migrations**: Alembic
- **Task Queue**: Celery with Redis broker
- **Browser Automation**: Playwright (headless Chrome)
- **HTTP Client**: httpx (async)
- **Logging**: structlog (JSON structured logs)
- **Encryption**: cryptography.Fernet

### Frontend
- **Framework**: React 18 with TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **HTTP Client**: axios
- **State Management**: React Query (TanStack Query)
- **Routing**: React Router v6
- **UI Components**: Headless UI + custom components

### Infrastructure
- **Database**: PostgreSQL 15
- **Cache/Queue**: Redis 7
- **Containerization**: Docker + Docker Compose
- **Reverse Proxy**: Nginx (optional, for production)

### External APIs
- **OpenAI**: gpt-4o-mini (cost-optimized)
- **Anthropic**: Claude 3 Haiku (cost-optimized)

## Security Considerations

1. **Credential Encryption**
   - All job board credentials encrypted at rest using Fernet
   - Master key stored in environment variable
   - Passwords never logged

2. **API Security**
   - CORS configured for localhost development
   - Rate limiting on sensitive endpoints
   - Input validation with Pydantic

3. **Secrets Management**
   - All API keys in environment variables
   - .env file in .gitignore
   - .env.example provided as template

4. **Data Privacy**
   - All data stored locally
   - No external data transmission except to LLM APIs and job platforms
   - User controls all credentials

## Scalability & Performance

### Current (MVP) Design
- Single-user local deployment
- Concurrent job discovery (multiple platforms in parallel)
- Concurrent auto-apply (rate-limited per domain)
- PostgreSQL adequate for 10,000s of jobs

### Future Scalability
- Multi-user support (already scoped by user_id)
- Horizontal scaling of Celery workers
- Redis cluster for distributed task queue
- Vector database for semantic job search
- Prometheus + Grafana for monitoring

## Extensibility Points

### Adding New Job Platform
1. Create new scraper in `backend/app/services/platforms/`
   - Inherit from `BaseJobBoardScraper`
   - Implement `search_jobs()` and `parse_job_page()`

2. Create new apply strategy in `backend/app/services/apply_strategies/`
   - Inherit from `BaseApplyStrategy`
   - Implement `supports()` and `auto_apply()`

3. Register in platform detection logic

### Adding New LLM Provider
1. Create client in `backend/app/services/llm/`
   - Inherit from `BaseLLMClient`
   - Implement `complete()` and `chat()`

2. Register in LLM router

## Limitations & Known Issues

1. **Anti-Bot Detection**
   - Some platforms have sophisticated bot detection
   - May require CAPTCHA solving (not implemented in MVP)
   - Playwright stealth mode helps but not foolproof

2. **Form Selector Fragility**
   - Websites change HTML structure frequently
   - Hard-coded selectors may break
   - Fallback to keyword-based heuristics implemented

3. **Rate Limiting**
   - Aggressive crawling may trigger rate limits
   - Implement delays and respect robots.txt
   - Consider using residential proxies for production

4. **LinkedIn Restrictions**
   - LinkedIn actively blocks automation
   - Easy Apply may have daily limits
   - Consider manual intervention mode

5. **Legal & ToS Compliance**
   - Users must ensure compliance with platform ToS
   - Some platforms explicitly prohibit automation
   - Use at your own risk

## Future Enhancements

1. **Semantic Job Search**
   - Embed job descriptions with sentence-transformers
   - Store in vector DB (Qdrant, Weaviate)
   - Search by similarity to user's ideal job description

2. **Smart Job Filtering**
   - ML model to predict job fit score
   - Auto-skip jobs below threshold
   - Learn from user feedback (thumbs up/down)

3. **CAPTCHA Solving**
   - Integration with 2Captcha or similar service
   - Manual intervention UI for unsolvable CAPTCHAs

4. **Advanced Analytics**
   - Application success rate by platform
   - Best times to apply
   - Keyword optimization suggestions

5. **Interview Preparation**
   - Extract common interview questions from job descriptions
   - Generate personalized prep materials with LLM

6. **Follow-Up Automation**
   - Track application status
   - Send follow-up emails automatically
   - Parse rejection/interview invitation emails

7. **Multi-Modal Resume**
   - Parse PDF resumes with vision models
   - Maintain LaTeX source for programmatic edits
   - Generate multiple themed versions

8. **Mobile App**
   - React Native companion app
   - Push notifications for new jobs
   - Quick approve/reject interface

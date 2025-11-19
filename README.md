# 3A - AgenticAutoApply

**A local, Docker-based job search and auto-apply agent with LLM-powered resume tailoring.**

3A (AgenticAutoApply) is a comprehensive job search automation system that:
- Discovers jobs across multiple platforms (LinkedIn, Greenhouse, etc.)
- Tailors your resume to match job descriptions using AI
- Automatically applies to jobs with intelligent form filling
- Tracks all applications with detailed logs and screenshots
- Runs entirely locally with Docker for privacy and control

---

## 🚀 Quick Start

### Prerequisites

- **Docker Desktop** (or Docker + Docker Compose)
- **OpenAI API Key** and/or **Anthropic API Key**
- At least 4GB RAM and 10GB disk space

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd 3A-AgenticAutoApply
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your API keys:
   ```bash
   OPENAI_API_KEY=sk-...
   ANTHROPIC_API_KEY=sk-ant-...
   ```

3. **Start the application**
   ```bash
   docker compose up -d
   ```

4. **Access the application**
   - **Frontend**: http://localhost:5173
   - **API**: http://localhost:8000
   - **API Docs**: http://localhost:8000/docs

5. **Create your first user** (via API or directly in UI)
   ```bash
   curl -X POST http://localhost:8000/api/v1/users \
     -H "Content-Type: application/json" \
     -d '{
       "email": "your@email.com",
       "name": "Your Name",
       "phone": "123-456-7890",
       "location": "San Francisco, CA",
       "preferences": {
         "roles": ["Software Engineer", "Data Scientist"],
         "keywords": ["python", "machine learning"],
         "locations": ["San Francisco", "Remote"],
         "remote_preference": "remote_only"
       }
     }'
   ```

---

## 📋 Features

### ✅ Implemented (MVP)

1. **Job Discovery**
   - LinkedIn job scraper (basic)
   - Greenhouse ATS scraper
   - Extensible platform architecture

2. **Resume Tailoring**
   - AI-powered resume customization
   - Job description analysis
   - Cover letter generation
   - Profile summary generation

3. **Auto-Apply Engine**
   - Greenhouse auto-apply (functional)
   - Form field detection and filling
   - LLM-powered question answering
   - Screenshot capture on errors
   - Detailed logging

4. **Dashboard & UI**
   - Job listing and filtering
   - Job detail view with logs and screenshots
   - Profile and resume management
   - Application status tracking

5. **Cost Optimization**
   - Answer caching to reduce LLM API calls
   - Smart model selection (cheap vs premium)
   - Configurable LLM routing

### 🚧 Planned Enhancements

- **More Platforms**: Indeed, Workday, Eightfold, Lever
- **LinkedIn Auto-Apply**: Enhanced with CAPTCHA handling
- **Semantic Job Search**: Vector embeddings for job matching
- **Interview Prep**: Auto-generate interview questions from JDs
- **Email Integration**: Parse rejection/interview invitations
- **Advanced Analytics**: Success rates, best times to apply
- **Mobile App**: React Native companion

---

## 🏗️ Architecture

```
┌─────────────────┐
│  React Frontend │
│   (Vite + TS)   │
└────────┬────────┘
         │ REST API
         ▼
┌─────────────────┐     ┌──────────┐
│  FastAPI        │────▶│PostgreSQL│
│  Backend        │     └──────────┘
└────────┬────────┘
         │ Celery Tasks
         ▼
┌─────────────────┐     ┌─────────┐
│ Celery Workers  │────▶│  Redis  │
│ (Playwright)    │     └─────────┘
└─────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  External Services              │
│  • OpenAI (gpt-4o-mini)        │
│  • Anthropic (Claude Haiku)    │
│  • Job Platforms                │
└─────────────────────────────────┘
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed documentation.

---

## 📁 Project Structure

```
3A-AgenticAutoApply/
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI routes
│   │   ├── core/             # Config, logging, security
│   │   ├── db/               # Database models & session
│   │   ├── services/
│   │   │   ├── llm/          # LLM client abstraction
│   │   │   ├── resumes/      # Resume tailoring
│   │   │   ├── jobs/         # Job discovery & orchestration
│   │   │   ├── platforms/    # Platform-specific scrapers
│   │   │   └── apply_strategies/ # Auto-apply implementations
│   │   └── workers/          # Celery tasks
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   └── lib/              # API client
│   └── package.json
├── docker-compose.yml
├── Dockerfile.api
├── Dockerfile.frontend
├── .env.example
├── ARCHITECTURE.md
└── README.md
```

---

## 🔧 Configuration

### Environment Variables

All configuration is done via `.env` file. Key settings:

**LLM Settings**
- `OPENAI_API_KEY`: OpenAI API key (required)
- `ANTHROPIC_API_KEY`: Anthropic API key (optional)
- `DEFAULT_LLM_PROVIDER`: "openai" or "anthropic"
- `OPENAI_DEFAULT_MODEL`: Default to "gpt-4o-mini" for cost optimization

**Browser Automation**
- `BROWSER_HEADLESS`: Run browsers headless (default: true)
- `BROWSER_TIMEOUT`: Page load timeout in ms (default: 30000)
- `SCREENSHOT_ON_ERROR`: Capture screenshots on errors (default: true)

**Rate Limiting**
- `RATE_LIMIT_PER_DOMAIN`: Max concurrent requests per domain (default: 5)
- `REQUEST_DELAY_MS`: Delay between requests to same domain (default: 1000)

See `.env.example` for all available options.

### User Preferences

Configure job search preferences in the user profile:

```json
{
  "roles": ["Software Engineer", "Full Stack Developer"],
  "keywords": ["python", "react", "docker"],
  "locations": ["San Francisco", "Remote"],
  "remote_preference": "remote_only",
  "experience_level": "mid",
  "job_types": ["full_time"],
  "salary_min": 100000,
  "salary_max": 200000
}
```

---

## 🚦 Usage

### Via Web UI

1. **Create Profile**: Go to Profile page, fill in your details
2. **Upload Resume**: Upload one or more resumes (PDF/DOCX)
3. **Set Preferences**: Configure job search criteria
4. **Discover Jobs**: Click "Discover New Jobs" on Home page
5. **Review Jobs**: Go to Jobs page, filter and review discovered jobs
6. **Auto-Apply**: Click "Auto-Apply" on any job to start automatic application
7. **Track Status**: Monitor application status, logs, and screenshots

### Via API

**Trigger Job Discovery**
```bash
curl -X POST "http://localhost:8000/api/v1/jobs/discover?user_id=1"
```

**List Jobs**
```bash
curl "http://localhost:8000/api/v1/jobs?user_id=1&status=discovered&limit=20"
```

**Auto-Apply to Job**
```bash
curl -X POST http://localhost:8000/api/v1/apply \
  -H "Content-Type: application/json" \
  -d '{"job_id": 123, "user_id": 1}'
```

**Tailor Resume for Job**
```bash
curl -X POST "http://localhost:8000/api/v1/apply/tailor-resume?job_id=123&resume_id=1"
```

---

## 🛡️ Security & Privacy

### Data Storage

- **All data stored locally** in Docker volumes
- No external data transmission except to LLM APIs and job platforms
- Database not exposed to internet (only accessible via Docker network)

### Credentials Encryption

- Job site passwords encrypted at rest using Fernet symmetric encryption
- Master encryption key in environment variable (`CREDENTIALS_SECRET_KEY`)
- **Never commit the master key to version control**

### Legal Compliance

⚠️ **Important**: Automated job applications may violate platform Terms of Service.

- **LinkedIn**: Actively blocks automation, use at your own risk
- **Greenhouse**: More tolerant but check individual company policies
- **Indeed, Workday**: May have anti-bot measures

**Recommendations**:
1. Use "semi-automatic" mode where agent fills forms but user clicks submit
2. Respect robots.txt and rate limits
3. Add delays between applications
4. Use residential proxies for production
5. Consult legal counsel for commercial use

---

## 🐛 Troubleshooting

### Common Issues

**1. Docker containers won't start**
```bash
# Check logs
docker compose logs api
docker compose logs db

# Restart services
docker compose down
docker compose up -d
```

**2. Database connection errors**
```bash
# Ensure DB is healthy
docker compose ps

# Reset database
docker compose down -v
docker compose up -d
```

**3. Playwright/Browser errors**
```bash
# Rebuild API container with Playwright
docker compose build api
docker compose up -d api worker
```

**4. LLM API errors**
```bash
# Verify API keys in .env
cat .env | grep API_KEY

# Check API quotas and billing
```

**5. Frontend can't connect to API**
- Ensure API is running: http://localhost:8000/health
- Check CORS settings in `backend/app/core/config.py`
- Verify proxy config in `frontend/vite.config.ts`

### Debug Mode

Enable debug logging:
```bash
# In .env
DEBUG=True
LOG_LEVEL=DEBUG
DB_ECHO=True
```

View logs:
```bash
docker compose logs -f api
docker compose logs -f worker
```

---

## 🧪 Development

### Local Development (without Docker)

**Backend**
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
uvicorn app.main:app --reload
```

**Frontend**
```bash
cd frontend
npm install
npm run dev
```

**Celery Worker**
```bash
cd backend
celery -A app.workers.celery_app worker --loglevel=info
```

### Adding a New Job Platform

1. Create scraper in `backend/app/services/platforms/`
2. Create apply strategy in `backend/app/services/apply_strategies/`
3. Register in discovery service and orchestrator

---

## 💰 Cost Optimization

### LLM API Costs

Default setup uses cost-optimized models:
- **OpenAI**: gpt-4o-mini (~$0.15/$0.60 per 1M tokens)
- **Anthropic**: Claude 3 Haiku (~$0.25/$1.25 per 1M tokens)

**Estimated costs for 100 applications**: ~$2.50

---

## ⚠️ Disclaimer

This software is provided for **educational and research purposes only**.

- Automated job applications may violate platform Terms of Service
- Users are responsible for compliance with all applicable laws and ToS
- The authors assume no liability for misuse or consequences of using this software
- Use responsibly and ethically

**By using this software, you acknowledge and accept these risks.**

---

**Happy job hunting! 🎯**

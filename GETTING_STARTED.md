# Getting Started with TaskMaster AI Agent

This guide will help you set up and start using TaskMaster AI Agent quickly.

## Quick Start (5 minutes)

### 1. Prerequisites

Make sure you have:
- Docker and Docker Compose installed
- An OpenAI API key (or Anthropic API key)

### 2. Setup

```bash
# Clone the repository
git clone <repository-url>
cd taskmaster-ai-agent

# Copy environment file
cp .env.example .env

# Edit .env and add your API key
nano .env  # or use your preferred editor
```

Add your API key to `.env`:
```env
OPENAI_API_KEY=sk-your-key-here
# OR
ANTHROPIC_API_KEY=sk-ant-your-key-here
LLM_PROVIDER=openai  # or anthropic
```

### 3. Start the Application

```bash
# Start all services
docker-compose up -d

# Check if services are running
docker-compose ps

# View logs
docker-compose logs -f api
```

### 4. Initialize Demo Data

```bash
# Create demo users and sample data
docker-compose exec api python scripts/init_demo_data.py
```

### 5. Access the Application

- **API Documentation**: http://localhost:8000/docs
- **API**: http://localhost:8000
- **Health Check**: http://localhost:8000/health

## First Steps

### 1. Login with Demo Account

Using curl:
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=demo&password=demo123"
```

Or use the interactive API docs at http://localhost:8000/docs

Save the `access_token` from the response.

### 2. Chat with the AI Agent

```bash
export TOKEN="your-access-token-here"

curl -X POST http://localhost:8000/api/v1/agent/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What are my current projects?"
  }'
```

### 3. Explore the API

Visit http://localhost:8000/docs to:
- Browse all available endpoints
- Try out API calls interactively
- View request/response schemas

## Common Tasks

### Create a Project

```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My New Project",
    "description": "Project description"
  }'
```

### Create a Task

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Implement feature X",
    "description": "Detailed description",
    "project_id": 1,
    "priority": "high",
    "status": "todo"
  }'
```

### Ask the AI Agent

The AI agent can help you with natural language commands:

```bash
# Create tasks
"Create a task to implement user authentication in project 1"

# Query information
"What tasks are assigned to me?"
"Show me all high priority tasks"

# Update tasks
"Mark task 5 as completed"
"Change the priority of task 3 to urgent"

# Get insights
"Give me a summary of project 1"
"What tasks need attention?"
```

## Interactive Agent Testing

Test the agent interactively:

```bash
# Interactive chat
docker-compose exec api python scripts/test_agent.py

# Demo conversation
docker-compose exec api python scripts/test_agent.py --demo
```

## Development Setup

If you want to develop locally without Docker:

### 1. Install Python Dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Start PostgreSQL and Redis

```bash
# Using Docker
docker run -d -p 5432:5432 \
  -e POSTGRES_USER=taskmaster \
  -e POSTGRES_PASSWORD=taskmaster123 \
  -e POSTGRES_DB=taskmaster \
  postgres:15

docker run -d -p 6379:6379 redis:7-alpine
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with local database URLs
```

### 4. Initialize Database

```bash
# Create tables
python -c "import asyncio; from app.database import init_db; asyncio.run(init_db())"

# Add demo data
python scripts/init_demo_data.py
```

### 5. Run the Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Checking Your Setup

Run the setup check script:

```bash
# With Docker
docker-compose exec api python scripts/check_setup.py

# Local development
python scripts/check_setup.py
```

This will verify:
- Environment variables
- Database connection
- Redis connection
- LLM provider connection
- Required dependencies

## Testing

Run the test suite:

```bash
# With Docker
docker-compose exec api pytest

# With coverage report
docker-compose exec api pytest --cov=app --cov-report=html

# Local development
pytest
pytest --cov=app --cov-report=html
```

## Troubleshooting

### Services Not Starting

```bash
# Check logs
docker-compose logs

# Restart services
docker-compose restart

# Rebuild if needed
docker-compose down
docker-compose build
docker-compose up -d
```

### Database Connection Issues

```bash
# Check if database is accessible
docker-compose exec db pg_isready

# Check connection from API
docker-compose exec api python -c "from app.database import engine; print(engine)"
```

### Agent Not Responding

1. Check API key is set correctly in `.env`
2. Verify LLM provider setting matches your API key
3. Check logs for error messages:
   ```bash
   docker-compose logs api
   ```

### Port Already in Use

If port 8000 is already in use, change it in `docker-compose.yml`:

```yaml
api:
  ports:
    - "8001:8000"  # Change 8001 to any available port
```

## Next Steps

1. **Explore the API**: Visit http://localhost:8000/docs
2. **Chat with the Agent**: Use the interactive docs or curl
3. **Create Your Own Data**: Add your projects and tasks
4. **Customize**: Modify prompts in `app/agent/prompts.py`
5. **Extend**: Add new agent tools in `app/agent/tools.py`

## Demo Credentials

The demo data script creates these users:

| Email | Username | Password | Role |
|-------|----------|----------|------|
| admin@taskmaster.ai | admin | admin123 | Admin |
| demo@taskmaster.ai | demo | demo123 | User |
| john@taskmaster.ai | john | john123 | User |

## Useful Commands

```bash
# View all logs
docker-compose logs -f

# View API logs only
docker-compose logs -f api

# Restart a service
docker-compose restart api

# Access database
docker-compose exec db psql -U taskmaster

# Access Redis CLI
docker-compose exec redis redis-cli

# Run Python in container
docker-compose exec api python

# Open a shell in container
docker-compose exec api bash
```

## Getting Help

- Check the [README.md](README.md) for detailed documentation
- Review [DEPLOYMENT.md](DEPLOYMENT.md) for production setup
- Open an issue on GitHub for bugs or questions
- Check API docs at `/docs` for endpoint details

## Learn More

- **LangChain**: https://python.langchain.com/
- **FastAPI**: https://fastapi.tiangolo.com/
- **OpenAI**: https://platform.openai.com/docs
- **Anthropic**: https://docs.anthropic.com/

Happy coding! 🚀

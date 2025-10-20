# TaskMaster AI Agent

A production-ready LangChain-based AI agent application for intelligent task management with real-time collaboration features.

## 🌟 Features

### Core Functionality
- **Conversational AI Agent**: Powered by LangChain with OpenAI GPT-4 or Anthropic Claude
- **Task Management**: Complete CRUD operations for projects and tasks
- **Kanban Boards**: Visual task organization and tracking
- **Team Collaboration**: Multi-user support with role-based permissions
- **Real-time Notifications**: Keep team members updated
- **JWT Authentication**: Secure user authentication and authorization

### AI Capabilities
- **Natural Language Interface**: Interact with tasks using conversational AI
- **RAG (Retrieval Augmented Generation)**: Context-aware responses using Chroma vector database
- **Memory Management**: Conversation history with Redis caching
- **Tool Integration**: Agent can create, update, and manage tasks automatically
- **Streaming Responses**: Real-time AI responses with SSE

### Technical Features
- **FastAPI Backend**: High-performance async API
- **PostgreSQL Database**: Robust data persistence
- **Redis Caching**: Fast memory and session management
- **Docker Support**: Easy deployment with Docker Compose
- **Comprehensive Tests**: Unit and integration tests with pytest
- **OpenAPI Documentation**: Auto-generated API docs

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose (recommended)
- OR: Python 3.9+, PostgreSQL, Redis (for local development)

### Option 1: Docker Deployment (Recommended)

1. **Clone the repository**
```bash
git clone <repository-url>
cd taskmaster-ai-agent
```

2. **Configure environment**
```bash
cp .env.example .env
# Edit .env and add your API keys:
# - OPENAI_API_KEY or ANTHROPIC_API_KEY
# - SECRET_KEY (generate a secure random key)
```

3. **Start the application**
```bash
docker-compose up -d
```

4. **Access the application**
- API: http://localhost:8000
- Interactive Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Option 2: Local Development

1. **Install dependencies**
```bash
pip install -r requirements.txt
```

2. **Start PostgreSQL and Redis**
```bash
# Using Docker
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=taskmaster123 -e POSTGRES_USER=taskmaster -e POSTGRES_DB=taskmaster postgres:15
docker run -d -p 6379:6379 redis:7-alpine
```

3. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your settings
```

4. **Run the application**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📚 API Usage

### Authentication

**Register a new user:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "johndoe",
    "full_name": "John Doe",
    "password": "securepassword123"
  }'
```

**Login:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=johndoe&password=securepassword123"
```

### Projects

**Create a project:**
```bash
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Website Redesign",
    "description": "Complete redesign of company website"
  }'
```

**List projects:**
```bash
curl -X GET http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Tasks

**Create a task:**
```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Design homepage mockup",
    "description": "Create initial design concepts",
    "project_id": 1,
    "priority": "high",
    "status": "todo"
  }'
```

**Get Kanban board:**
```bash
curl -X GET http://localhost:8000/api/v1/tasks/projects/1/kanban \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### AI Agent

**Chat with the agent:**
```bash
curl -X POST http://localhost:8000/api/v1/agent/chat \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Create a task to implement user authentication",
    "session_id": "optional-session-id"
  }'
```

**Chat with streaming:**
```bash
curl -X POST http://localhost:8000/api/v1/agent/chat/stream \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What are my current tasks?"
  }'
```

## 🤖 AI Agent Capabilities

The TaskMaster AI agent can:

1. **Create Projects and Tasks**
   - "Create a project called 'Mobile App Development'"
   - "Add a task to implement user authentication in project 1"

2. **Manage Tasks**
   - "Update task 5 to in progress status"
   - "Mark task 3 as high priority"
   - "Change the deadline of task 7 to next Friday"

3. **Query Information**
   - "What are my current tasks?"
   - "Show me all tasks in project 2"
   - "Which tasks are overdue?"

4. **Provide Insights**
   - "Give me a summary of project 1"
   - "What tasks need attention?"
   - "How is the team progressing?"

5. **Send Notifications**
   - "Notify user 2 about the deadline change"
   - "Send a reminder about the upcoming demo"

## 🏗️ Architecture

```
taskmaster-ai-agent/
├── app/
│   ├── agent/              # LangChain agent implementation
│   │   ├── agent.py        # Main agent class
│   │   ├── tools.py        # Agent tools for task management
│   │   ├── prompts.py      # Prompt templates
│   │   ├── memory.py       # Memory management
│   │   └── vector_store.py # RAG vector store
│   ├── routers/            # API endpoints
│   │   ├── auth.py         # Authentication
│   │   ├── projects.py     # Project management
│   │   ├── tasks.py        # Task management
│   │   └── agent.py        # AI agent endpoints
│   ├── models.py           # Database models
│   ├── schemas.py          # Pydantic schemas
│   ├── database.py         # Database configuration
│   ├── auth.py             # Authentication utilities
│   ├── config.py           # Application settings
│   └── main.py             # FastAPI application
├── tests/                  # Test suite
├── docker-compose.yml      # Docker orchestration
├── Dockerfile              # Container definition
└── requirements.txt        # Python dependencies
```

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_auth.py

# Run with verbose output
pytest -v
```

## 🔧 Configuration

Key environment variables in `.env`:

```env
# Database
DATABASE_URL=postgresql+asyncpg://taskmaster:taskmaster123@db:5432/taskmaster

# Redis
REDIS_URL=redis://redis:6379/0

# Security
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=30

# LLM Provider (openai or anthropic)
LLM_PROVIDER=openai
OPENAI_API_KEY=your-openai-key
OPENAI_MODEL=gpt-4-turbo-preview

# Or for Anthropic
ANTHROPIC_API_KEY=your-anthropic-key
ANTHROPIC_MODEL=claude-3-sonnet-20240229

# Agent Configuration
AGENT_MAX_ITERATIONS=10
CONVERSATION_MEMORY_WINDOW=10
```

## 📊 Database Schema

The application uses the following main models:

- **User**: User accounts and authentication
- **Project**: Project containers for tasks
- **Task**: Individual tasks with status, priority, and assignments
- **Comment**: Task comments for collaboration
- **Notification**: User notifications
- **ConversationHistory**: AI agent conversation logs

## 🚀 Deployment

### Production Deployment

1. **Update environment variables**
   - Set strong `SECRET_KEY`
   - Configure production database
   - Set `ENVIRONMENT=production`
   - Configure CORS origins

2. **Use production database**
   ```env
   DATABASE_URL=postgresql+asyncpg://user:pass@prod-host:5432/dbname
   ```

3. **Deploy with Docker**
   ```bash
   docker-compose -f docker-compose.yml up -d
   ```

4. **Setup reverse proxy** (nginx/traefik) with SSL

### Scaling Considerations

- Use managed PostgreSQL (AWS RDS, Google Cloud SQL)
- Use managed Redis (AWS ElastiCache, Redis Cloud)
- Deploy API with Kubernetes or ECS
- Use CDN for static assets
- Implement rate limiting
- Setup monitoring (Prometheus, Grafana)

## 🔒 Security

- JWT-based authentication
- Password hashing with bcrypt
- SQL injection protection with SQLAlchemy
- CORS configuration
- Input validation with Pydantic
- Environment-based secrets

## 📝 API Documentation

Interactive API documentation is available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Run tests and ensure they pass
6. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
- Create an issue in the GitHub repository
- Check existing documentation
- Review API documentation at `/docs`

## 🙏 Acknowledgments

Built with:
- [FastAPI](https://fastapi.tiangolo.com/)
- [LangChain](https://www.langchain.com/)
- [OpenAI](https://openai.com/) / [Anthropic](https://www.anthropic.com/)
- [SQLAlchemy](https://www.sqlalchemy.org/)
- [Chroma](https://www.trychroma.com/)
- [Redis](https://redis.io/)
- [PostgreSQL](https://www.postgresql.org/)

---

**TaskMaster AI Agent** - Intelligent Task Management Powered by AI 🚀

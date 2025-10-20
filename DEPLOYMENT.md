# Deployment Guide

This guide covers deploying TaskMaster AI Agent to various production environments.

## Table of Contents

1. [Docker Deployment](#docker-deployment)
2. [Cloud Deployment](#cloud-deployment)
3. [Configuration](#configuration)
4. [Database Setup](#database-setup)
5. [Monitoring](#monitoring)
6. [Troubleshooting](#troubleshooting)

## Docker Deployment

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+

### Quick Start

1. **Clone and configure**
```bash
git clone <repository>
cd taskmaster-ai-agent
cp .env.example .env
# Edit .env with production settings
```

2. **Build and start**
```bash
docker-compose up -d
```

3. **Check status**
```bash
docker-compose ps
docker-compose logs -f api
```

### Production Docker Compose

Create `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  db:
    image: postgres:15-alpine
    restart: always
    environment:
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
      POSTGRES_DB: ${DB_NAME}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - app-network

  redis:
    image: redis:7-alpine
    restart: always
    command: redis-server --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    networks:
      - app-network

  api:
    build: .
    restart: always
    env_file: .env
    environment:
      - ENVIRONMENT=production
      - DEBUG=false
    volumes:
      - ./data:/app/data
    depends_on:
      - db
      - redis
    networks:
      - app-network
      - nginx-network

  nginx:
    image: nginx:alpine
    restart: always
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - api
    networks:
      - nginx-network

volumes:
  postgres_data:
  redis_data:

networks:
  app-network:
    driver: bridge
  nginx-network:
    driver: bridge
```

## Cloud Deployment

### AWS Deployment

#### Using ECS Fargate

1. **Create ECR repository**
```bash
aws ecr create-repository --repository-name taskmaster-ai
```

2. **Build and push image**
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com
docker build -t taskmaster-ai .
docker tag taskmaster-ai:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/taskmaster-ai:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/taskmaster-ai:latest
```

3. **Create ECS task definition**
```json
{
  "family": "taskmaster-ai",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "containerDefinitions": [
    {
      "name": "taskmaster-api",
      "image": "<account-id>.dkr.ecr.us-east-1.amazonaws.com/taskmaster-ai:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "ENVIRONMENT", "value": "production"}
      ],
      "secrets": [
        {
          "name": "DATABASE_URL",
          "valueFrom": "arn:aws:secretsmanager:..."
        }
      ]
    }
  ]
}
```

4. **Create ECS service with load balancer**

#### Using RDS and ElastiCache

```bash
# Create RDS PostgreSQL instance
aws rds create-db-instance \
  --db-instance-identifier taskmaster-db \
  --db-instance-class db.t3.micro \
  --engine postgres \
  --master-username admin \
  --master-user-password <password> \
  --allocated-storage 20

# Create ElastiCache Redis cluster
aws elasticache create-cache-cluster \
  --cache-cluster-id taskmaster-redis \
  --cache-node-type cache.t3.micro \
  --engine redis \
  --num-cache-nodes 1
```

### Google Cloud Platform

```bash
# Build and push to GCR
gcloud builds submit --tag gcr.io/PROJECT_ID/taskmaster-ai

# Deploy to Cloud Run
gcloud run deploy taskmaster-ai \
  --image gcr.io/PROJECT_ID/taskmaster-ai \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars ENVIRONMENT=production
```

### Heroku

```bash
# Login and create app
heroku login
heroku create taskmaster-ai

# Add PostgreSQL and Redis
heroku addons:create heroku-postgresql:hobby-dev
heroku addons:create heroku-redis:hobby-dev

# Set environment variables
heroku config:set OPENAI_API_KEY=your-key
heroku config:set SECRET_KEY=your-secret

# Deploy
git push heroku main
```

## Configuration

### Environment Variables

**Required:**
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `SECRET_KEY`: JWT signing key (min 32 characters)
- `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`: LLM provider key

**Optional:**
- `ENVIRONMENT`: production/staging/development
- `DEBUG`: false for production
- `LOG_LEVEL`: INFO/WARNING/ERROR
- `AGENT_MAX_ITERATIONS`: Default 10
- `CONVERSATION_MEMORY_WINDOW`: Default 10

### Security Checklist

- [ ] Change default SECRET_KEY
- [ ] Use strong database passwords
- [ ] Enable SSL/TLS for database
- [ ] Configure CORS origins properly
- [ ] Enable rate limiting
- [ ] Use HTTPS only
- [ ] Implement API key rotation
- [ ] Enable database backups
- [ ] Setup monitoring and alerts
- [ ] Use environment secrets management

## Database Setup

### Production Database

1. **Use managed database service**
   - AWS RDS PostgreSQL
   - Google Cloud SQL
   - Azure Database for PostgreSQL

2. **Enable backups**
```bash
# AWS RDS
aws rds modify-db-instance \
  --db-instance-identifier taskmaster-db \
  --backup-retention-period 7 \
  --preferred-backup-window "03:00-04:00"
```

3. **Setup connection pooling**

Update DATABASE_URL:
```
postgresql+asyncpg://user:pass@host:5432/db?pool_size=20&max_overflow=30
```

### Migrations

```bash
# Generate migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Monitoring

### Health Checks

```bash
# API health
curl https://your-domain.com/health

# Agent health
curl https://your-domain.com/api/v1/agent/health
```

### Logging

Configure structured logging:

```python
# In production
LOG_LEVEL=WARNING
LOG_FORMAT=json
```

### Metrics

Add Prometheus metrics:

```python
from prometheus_client import Counter, Histogram

request_count = Counter('http_requests_total', 'Total HTTP requests')
request_duration = Histogram('http_request_duration_seconds', 'HTTP request duration')
```

### Monitoring Stack

Deploy monitoring with Docker:

```yaml
services:
  prometheus:
    image: prom/prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
```

## Troubleshooting

### Common Issues

**Database connection errors:**
```bash
# Check database is accessible
pg_isready -h host -p 5432

# Check connection from container
docker-compose exec api python -c "from app.database import engine; print(engine)"
```

**Redis connection errors:**
```bash
# Test Redis
redis-cli -h host -p 6379 ping

# Check from container
docker-compose exec api python -c "import redis; r=redis.from_url('redis://host:6379'); r.ping()"
```

**Agent errors:**
```bash
# Check API keys
docker-compose exec api python -c "from app.config import settings; print(settings.openai_api_key[:10])"

# Test LLM connection
docker-compose exec api python -c "from langchain_openai import ChatOpenAI; llm=ChatOpenAI(); print(llm.invoke('test'))"
```

### Performance Optimization

1. **Database indexes**
```sql
CREATE INDEX idx_tasks_project_id ON tasks(project_id);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_conversation_session ON conversation_history(session_id, user_id);
```

2. **Redis caching**
- Enable Redis persistence
- Configure memory limits
- Use Redis clustering for scale

3. **Application optimization**
- Enable uvicorn workers
- Use gunicorn with uvicorn workers
- Implement rate limiting
- Add response caching

### Backup and Recovery

**Database backups:**
```bash
# Backup
pg_dump -h host -U user dbname > backup.sql

# Restore
psql -h host -U user dbname < backup.sql
```

**Vector store backups:**
```bash
# Backup Chroma data
tar -czf chroma-backup.tar.gz data/chroma/

# Restore
tar -xzf chroma-backup.tar.gz
```

## SSL/TLS Configuration

### Using Let's Encrypt with Nginx

```bash
# Install certbot
apt-get install certbot python3-certbot-nginx

# Get certificate
certbot --nginx -d yourdomain.com

# Auto-renewal
certbot renew --dry-run
```

### Nginx SSL Configuration

```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    location / {
        proxy_pass http://api:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Support

For deployment issues:
1. Check application logs
2. Verify environment variables
3. Test database and Redis connections
4. Review API documentation
5. Open an issue on GitHub

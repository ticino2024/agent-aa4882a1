"""Script to check if the setup is correct."""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

import asyncio
from app.config import settings


def check_environment():
    """Check environment variables."""
    print("🔍 Checking Environment Variables...")
    print("-" * 50)
    
    issues = []
    warnings = []
    
    # Required settings
    if not settings.secret_key or settings.secret_key == "change-this-secret-key":
        issues.append("❌ SECRET_KEY is not set or using default value")
    else:
        print("✓ SECRET_KEY is configured")
    
    # LLM Provider
    if settings.llm_provider == "openai":
        if not settings.openai_api_key or settings.openai_api_key == "":
            issues.append("❌ OPENAI_API_KEY is not set")
        else:
            print("✓ OPENAI_API_KEY is configured")
    elif settings.llm_provider == "anthropic":
        if not settings.anthropic_api_key or settings.anthropic_api_key == "":
            issues.append("❌ ANTHROPIC_API_KEY is not set")
        else:
            print("✓ ANTHROPIC_API_KEY is configured")
    
    # Database
    if "localhost" in settings.database_url and settings.environment == "production":
        warnings.append("⚠️  Using localhost database in production")
    else:
        print("✓ DATABASE_URL is configured")
    
    # Redis
    if "localhost" in settings.redis_url and settings.environment == "production":
        warnings.append("⚠️  Using localhost Redis in production")
    else:
        print("✓ REDIS_URL is configured")
    
    print()
    return issues, warnings


async def check_database():
    """Check database connection."""
    print("🔍 Checking Database Connection...")
    print("-" * 50)
    
    try:
        from sqlalchemy.ext.asyncio import create_async_engine
        engine = create_async_engine(settings.database_url, echo=False)
        
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        
        print("✓ Database connection successful")
        await engine.dispose()
        return []
    except Exception as e:
        return [f"❌ Database connection failed: {e}"]


async def check_redis():
    """Check Redis connection."""
    print("🔍 Checking Redis Connection...")
    print("-" * 50)
    
    try:
        import redis.asyncio as aioredis
        
        redis_client = await aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True
        )
        await redis_client.ping()
        await redis_client.close()
        
        print("✓ Redis connection successful")
        return []
    except Exception as e:
        return [f"❌ Redis connection failed: {e}"]


async def check_llm():
    """Check LLM provider."""
    print("🔍 Checking LLM Provider...")
    print("-" * 50)
    
    try:
        if settings.llm_provider == "openai":
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                openai_api_key=settings.openai_api_key,
                model=settings.openai_model,
                max_tokens=10
            )
            response = await llm.ainvoke("Test")
            print(f"✓ OpenAI connection successful (model: {settings.openai_model})")
        elif settings.llm_provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            llm = ChatAnthropic(
                anthropic_api_key=settings.anthropic_api_key,
                model=settings.anthropic_model,
                max_tokens=10
            )
            response = await llm.ainvoke("Test")
            print(f"✓ Anthropic connection successful (model: {settings.anthropic_model})")
        
        return []
    except Exception as e:
        return [f"❌ LLM provider check failed: {e}"]


def check_dependencies():
    """Check if all dependencies are installed."""
    print("🔍 Checking Dependencies...")
    print("-" * 50)
    
    required_packages = [
        "fastapi",
        "uvicorn",
        "sqlalchemy",
        "langchain",
        "chromadb",
        "redis",
        "jose",
        "passlib",
    ]
    
    issues = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"✓ {package}")
        except ImportError:
            issues.append(f"❌ {package} is not installed")
    
    print()
    return issues


async def main():
    """Run all checks."""
    print("\n" + "="*50)
    print("TaskMaster AI Agent - Setup Check")
    print("="*50 + "\n")
    
    all_issues = []
    all_warnings = []
    
    # Check environment
    issues, warnings = check_environment()
    all_issues.extend(issues)
    all_warnings.extend(warnings)
    
    # Check dependencies
    print()
    dep_issues = check_dependencies()
    all_issues.extend(dep_issues)
    
    # Check database
    print()
    db_issues = await check_database()
    all_issues.extend(db_issues)
    
    # Check Redis
    print()
    redis_issues = await check_redis()
    all_issues.extend(redis_issues)
    
    # Check LLM
    print()
    llm_issues = await check_llm()
    all_issues.extend(llm_issues)
    
    # Summary
    print("\n" + "="*50)
    print("Summary")
    print("="*50)
    
    if all_issues:
        print("\n⚠️  Issues Found:")
        for issue in all_issues:
            print(f"  {issue}")
    
    if all_warnings:
        print("\n⚠️  Warnings:")
        for warning in all_warnings:
            print(f"  {warning}")
    
    if not all_issues and not all_warnings:
        print("\n✅ All checks passed! Your setup is ready.")
    elif not all_issues:
        print("\n✅ Setup is functional with some warnings.")
    else:
        print("\n❌ Please fix the issues above before running the application.")
        sys.exit(1)
    
    print()


if __name__ == "__main__":
    asyncio.run(main())

"""Script to initialize demo data for testing."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.auth import get_password_hash
from app.config import settings
from app.models import Base, User, Project, Task, TaskStatus, TaskPriority


async def init_demo_data():
    """Initialize demo data in the database."""
    print("Initializing demo data...")
    
    # Create engine and session
    engine = create_async_engine(settings.database_url, echo=True)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ Database tables created")
    
    # Create session
    async with SessionLocal() as session:
        # Create demo users
        admin_user = User(
            email="admin@taskmaster.ai",
            username="admin",
            full_name="Admin User",
            hashed_password=get_password_hash("admin123"),
            is_active=True,
            is_superuser=True,
        )
        
        demo_user = User(
            email="demo@taskmaster.ai",
            username="demo",
            full_name="Demo User",
            hashed_password=get_password_hash("demo123"),
            is_active=True,
        )
        
        john_user = User(
            email="john@taskmaster.ai",
            username="john",
            full_name="John Doe",
            hashed_password=get_password_hash("john123"),
            is_active=True,
        )
        
        session.add_all([admin_user, demo_user, john_user])
        await session.flush()
        print("✓ Demo users created")
        
        # Create demo projects
        project1 = Project(
            name="Website Redesign",
            description="Complete redesign of company website with modern UI/UX",
            owner_id=admin_user.id,
        )
        project1.members.append(demo_user)
        project1.members.append(john_user)
        
        project2 = Project(
            name="Mobile App Development",
            description="Build native mobile app for iOS and Android",
            owner_id=demo_user.id,
        )
        project2.members.append(john_user)
        
        project3 = Project(
            name="API Integration",
            description="Integrate third-party APIs and services",
            owner_id=admin_user.id,
        )
        
        session.add_all([project1, project2, project3])
        await session.flush()
        print("✓ Demo projects created")
        
        # Create demo tasks for project 1
        tasks_project1 = [
            Task(
                title="Design homepage mockup",
                description="Create modern homepage design with hero section",
                status=TaskStatus.DONE,
                priority=TaskPriority.HIGH,
                project_id=project1.id,
                creator_id=admin_user.id,
            ),
            Task(
                title="Implement navigation menu",
                description="Responsive navigation with mobile hamburger menu",
                status=TaskStatus.IN_PROGRESS,
                priority=TaskPriority.HIGH,
                project_id=project1.id,
                creator_id=admin_user.id,
            ),
            Task(
                title="Setup color scheme",
                description="Define primary and secondary colors",
                status=TaskStatus.DONE,
                priority=TaskPriority.MEDIUM,
                project_id=project1.id,
                creator_id=demo_user.id,
            ),
            Task(
                title="Create contact form",
                description="Build contact form with validation",
                status=TaskStatus.TODO,
                priority=TaskPriority.MEDIUM,
                project_id=project1.id,
                creator_id=admin_user.id,
            ),
        ]
        
        # Assign tasks
        tasks_project1[1].assignees.append(demo_user)
        tasks_project1[3].assignees.append(john_user)
        
        # Create demo tasks for project 2
        tasks_project2 = [
            Task(
                title="Setup React Native project",
                description="Initialize React Native with TypeScript",
                status=TaskStatus.DONE,
                priority=TaskPriority.URGENT,
                project_id=project2.id,
                creator_id=demo_user.id,
            ),
            Task(
                title="Implement user authentication",
                description="Add login and registration screens",
                status=TaskStatus.IN_PROGRESS,
                priority=TaskPriority.HIGH,
                project_id=project2.id,
                creator_id=demo_user.id,
            ),
            Task(
                title="Design app icons",
                description="Create app icons for iOS and Android",
                status=TaskStatus.TODO,
                priority=TaskPriority.LOW,
                project_id=project2.id,
                creator_id=demo_user.id,
            ),
        ]
        
        tasks_project2[1].assignees.append(john_user)
        
        session.add_all(tasks_project1 + tasks_project2)
        await session.commit()
        print("✓ Demo tasks created")
    
    await engine.dispose()
    
    print("\n" + "="*50)
    print("Demo data initialized successfully!")
    print("="*50)
    print("\nDemo Users:")
    print("  - admin@taskmaster.ai / admin123 (Admin)")
    print("  - demo@taskmaster.ai / demo123 (Regular User)")
    print("  - john@taskmaster.ai / john123 (Regular User)")
    print("\nProjects: 3")
    print("Tasks: 7")
    print("\nYou can now login and test the application!")


if __name__ == "__main__":
    asyncio.run(init_demo_data())

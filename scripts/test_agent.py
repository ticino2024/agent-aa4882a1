"""Script to test the AI agent interactively."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select

from app.agent import TaskMasterAgent
from app.config import settings
from app.models import User


async def test_agent():
    """Test the AI agent interactively."""
    print("TaskMaster AI Agent - Interactive Test")
    print("=" * 50)
    
    # Get username
    username = input("\nEnter username (default: demo): ").strip() or "demo"
    
    # Create engine and session
    engine = create_async_engine(settings.database_url, echo=False)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with SessionLocal() as session:
        # Get user
        result = await session.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        
        if not user:
            print(f"Error: User '{username}' not found")
            print("Run 'python scripts/init_demo_data.py' to create demo users")
            return
        
        print(f"\nLogged in as: {user.full_name} ({user.username})")
        print("\nInitializing AI agent...")
        
        # Create agent
        agent = TaskMasterAgent(db=session, user=user)
        await agent.initialize()
        
        print("✓ Agent initialized")
        print("\nYou can now chat with the agent. Type 'exit' to quit.")
        print("-" * 50)
        
        # Interactive loop
        while True:
            try:
                user_input = input("\nYou: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['exit', 'quit', 'q']:
                    print("\nGoodbye!")
                    break
                
                if user_input.lower() == 'clear':
                    await agent.clear_history()
                    print("✓ Conversation history cleared")
                    continue
                
                # Get response
                print("\nAgent: ", end="", flush=True)
                response = await agent.chat(user_input)
                print(response)
                
            except KeyboardInterrupt:
                print("\n\nInterrupted. Exiting...")
                break
            except Exception as e:
                print(f"\nError: {e}")
        
        # Cleanup
        await agent.cleanup()
    
    await engine.dispose()


async def demo_conversation():
    """Run a demo conversation."""
    print("TaskMaster AI Agent - Demo Conversation")
    print("=" * 50)
    
    engine = create_async_engine(settings.database_url, echo=False)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with SessionLocal() as session:
        result = await session.execute(select(User).where(User.username == "demo"))
        user = result.scalar_one_or_none()
        
        if not user:
            print("Error: Demo user not found. Run init_demo_data.py first.")
            return
        
        agent = TaskMasterAgent(db=session, user=user)
        await agent.initialize()
        
        demo_messages = [
            "Hello! What can you help me with?",
            "What are my current projects?",
            "Show me the tasks in project 1",
            "Create a new task to implement user settings in project 1",
            "What tasks are assigned to me?",
        ]
        
        for message in demo_messages:
            print(f"\n{'='*50}")
            print(f"User: {message}")
            print("-" * 50)
            response = await agent.chat(message)
            print(f"Agent: {response}")
            await asyncio.sleep(1)
        
        await agent.cleanup()
    
    await engine.dispose()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test the AI agent")
    parser.add_argument("--demo", action="store_true", help="Run demo conversation")
    args = parser.parse_args()
    
    if args.demo:
        asyncio.run(demo_conversation())
    else:
        asyncio.run(test_agent())

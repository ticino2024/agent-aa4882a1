"""AI Agent endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent import TaskMasterAgent
from app.auth import get_current_user
from app.database import get_db
from app.models import User
from app.schemas import AgentMessage, AgentResponse

router = APIRouter(prefix="/agent", tags=["AI Agent"])


@router.post("/chat", response_model=AgentResponse)
async def chat_with_agent(
    message: AgentMessage,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Chat with the AI agent (non-streaming)."""
    try:
        # Initialize agent
        agent = TaskMasterAgent(
            db=db,
            user=current_user,
            session_id=message.session_id
        )
        
        await agent.initialize()
        
        # Get response
        response = await agent.chat(message.message, context=message.context)
        
        # Cleanup
        await agent.cleanup()
        
        return AgentResponse(
            response=response,
            session_id=agent.get_session_id(),
            metadata={"message_count": len(agent.memory_manager.memory.chat_memory.messages)}
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {str(e)}"
        )


@router.post("/chat/stream")
async def chat_with_agent_stream(
    message: AgentMessage,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Chat with the AI agent (streaming response)."""
    
    async def event_generator():
        """Generate SSE events."""
        agent = None
        try:
            # Initialize agent
            agent = TaskMasterAgent(
                db=db,
                user=current_user,
                session_id=message.session_id
            )
            
            await agent.initialize()
            
            # Stream response
            async for chunk in agent.stream_chat(message.message, context=message.context):
                yield f"data: {chunk}\n\n"
            
            # Send final metadata
            yield f"data: [SESSION_ID:{agent.get_session_id()}]\n\n"
            yield "data: [DONE]\n\n"
        
        except Exception as e:
            yield f"data: [ERROR:{str(e)}]\n\n"
        
        finally:
            if agent:
                await agent.cleanup()
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.delete("/chat/{session_id}")
async def clear_conversation(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Clear conversation history for a session."""
    try:
        agent = TaskMasterAgent(
            db=db,
            user=current_user,
            session_id=session_id
        )
        
        await agent.initialize()
        await agent.clear_history()
        await agent.cleanup()
        
        return {"message": "Conversation history cleared"}
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error clearing conversation: {str(e)}"
        )


@router.get("/health")
async def agent_health_check():
    """Check if agent services are available."""
    from app.config import settings
    
    health = {
        "status": "healthy",
        "llm_provider": settings.llm_provider,
        "model": settings.openai_model if settings.llm_provider == "openai" else settings.anthropic_model,
        "vector_store": "chroma",
        "memory_backend": "redis"
    }
    
    return health

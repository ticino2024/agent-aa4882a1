"""Main LangChain agent implementation."""

import uuid
from datetime import datetime
from typing import AsyncIterator, Optional, Dict, Any

from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.memory import ConversationMemoryManager
from app.agent.prompts import AGENT_PROMPT
from app.agent.tools import get_agent_tools
from app.agent.vector_store import vector_store_manager
from app.config import settings
from app.models import User


class TaskMasterAgent:
    """LangChain-based AI agent for task management."""
    
    def __init__(self, db: AsyncSession, user: User, session_id: Optional[str] = None):
        """Initialize the agent."""
        self.db = db
        self.user = user
        self.session_id = session_id or str(uuid.uuid4())
        self.llm = None
        self.agent_executor = None
        self.memory_manager = None
    
    async def initialize(self):
        """Initialize agent components."""
        # Initialize LLM
        if settings.llm_provider == "openai":
            self.llm = ChatOpenAI(
                model=settings.openai_model,
                temperature=settings.openai_temperature,
                openai_api_key=settings.openai_api_key,
                streaming=True,
            )
        elif settings.llm_provider == "anthropic":
            self.llm = ChatAnthropic(
                model=settings.anthropic_model,
                anthropic_api_key=settings.anthropic_api_key,
                streaming=True,
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")
        
        # Initialize memory
        self.memory_manager = ConversationMemoryManager(
            self.db,
            self.user,
            self.session_id
        )
        await self.memory_manager.connect_redis()
        await self.memory_manager.load_memory()
        
        # Initialize vector store
        try:
            await vector_store_manager.initialize()
        except Exception as e:
            print(f"Warning: Vector store initialization failed: {e}")
        
        # Get tools
        tools = get_agent_tools(self.db, self.user)
        
        # Create formatted prompt with current context
        current_time = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        user_info = f"Username: {self.user.username}, Email: {self.user.email}"
        
        formatted_prompt = AGENT_PROMPT.partial(
            current_time=current_time,
            user_info=user_info
        )
        
        # Create agent
        agent = create_openai_tools_agent(
            llm=self.llm,
            tools=tools,
            prompt=formatted_prompt
        )
        
        # Create agent executor
        self.agent_executor = AgentExecutor(
            agent=agent,
            tools=tools,
            memory=self.memory_manager.get_memory(),
            verbose=True,
            max_iterations=settings.agent_max_iterations,
            max_execution_time=settings.agent_max_execution_time,
            handle_parsing_errors=True,
            return_intermediate_steps=True,
        )
    
    async def chat(self, message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Process a chat message and return response."""
        if not self.agent_executor:
            await self.initialize()
        
        # Save user message
        await self.memory_manager.save_message("human", message)
        
        # Enhance query with RAG if available
        enhanced_input = message
        if vector_store_manager.vector_store:
            try:
                relevant_docs = await vector_store_manager.similarity_search(message, k=3)
                if relevant_docs:
                    context_text = "\n".join([doc.page_content for doc in relevant_docs])
                    enhanced_input = f"{message}\n\nRelevant context:\n{context_text}"
            except Exception as e:
                print(f"RAG retrieval error: {e}")
        
        # Run agent
        try:
            result = await self.agent_executor.ainvoke({
                "input": enhanced_input,
                **(context or {})
            })
            
            response = result["output"]
            
            # Save assistant response
            await self.memory_manager.save_message("ai", response)
            
            return response
        
        except Exception as e:
            error_message = f"I encountered an error: {str(e)}. Please try rephrasing your request."
            await self.memory_manager.save_message("ai", error_message)
            return error_message
    
    async def stream_chat(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AsyncIterator[str]:
        """Stream chat response."""
        if not self.agent_executor:
            await self.initialize()
        
        # Save user message
        await self.memory_manager.save_message("human", message)
        
        # Enhance query with RAG if available
        enhanced_input = message
        if vector_store_manager.vector_store:
            try:
                relevant_docs = await vector_store_manager.similarity_search(message, k=3)
                if relevant_docs:
                    context_text = "\n".join([doc.page_content for doc in relevant_docs])
                    enhanced_input = f"{message}\n\nRelevant context:\n{context_text}"
            except Exception as e:
                print(f"RAG retrieval error: {e}")
        
        full_response = ""
        
        try:
            # Stream response
            async for chunk in self.agent_executor.astream({
                "input": enhanced_input,
                **(context or {})
            }):
                if "output" in chunk:
                    content = chunk["output"]
                    full_response += content
                    yield content
            
            # Save complete response
            if full_response:
                await self.memory_manager.save_message("ai", full_response)
        
        except Exception as e:
            error_message = f"Error: {str(e)}"
            await self.memory_manager.save_message("ai", error_message)
            yield error_message
    
    async def clear_history(self):
        """Clear conversation history."""
        if self.memory_manager:
            await self.memory_manager.clear_memory()
    
    async def cleanup(self):
        """Cleanup resources."""
        if self.memory_manager:
            await self.memory_manager.close_redis()
    
    def get_session_id(self) -> str:
        """Get current session ID."""
        return self.session_id

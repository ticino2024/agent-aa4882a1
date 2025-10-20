"""Vector store management for RAG functionality."""

import os
from typing import List, Optional

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain.schema import Document

from app.config import settings


class VectorStoreManager:
    """Manages vector store for RAG operations."""
    
    def __init__(self):
        """Initialize vector store manager."""
        self.embeddings = None
        self.vector_store = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
    
    async def initialize(self):
        """Initialize embeddings and vector store."""
        # Initialize embeddings based on provider
        if settings.llm_provider == "openai" and settings.openai_api_key:
            self.embeddings = OpenAIEmbeddings(
                openai_api_key=settings.openai_api_key
            )
        else:
            # Fallback to OpenAI if no valid provider
            self.embeddings = OpenAIEmbeddings(
                openai_api_key=settings.openai_api_key
            )
        
        # Create persist directory if it doesn't exist
        os.makedirs(settings.chroma_persist_dir, exist_ok=True)
        
        # Initialize Chroma vector store
        self.vector_store = Chroma(
            collection_name=settings.chroma_collection_name,
            embedding_function=self.embeddings,
            persist_directory=settings.chroma_persist_dir,
        )
    
    async def add_documents(self, documents: List[Document]) -> List[str]:
        """Add documents to the vector store."""
        if not self.vector_store:
            await self.initialize()
        
        # Split documents into chunks
        chunks = self.text_splitter.split_documents(documents)
        
        # Add to vector store
        ids = self.vector_store.add_documents(chunks)
        
        return ids
    
    async def add_texts(self, texts: List[str], metadatas: Optional[List[dict]] = None) -> List[str]:
        """Add texts to the vector store."""
        if not self.vector_store:
            await self.initialize()
        
        # Split texts into chunks
        documents = [Document(page_content=text, metadata=metadata or {}) 
                    for text, metadata in zip(texts, metadatas or [{}] * len(texts))]
        
        chunks = self.text_splitter.split_documents(documents)
        
        # Add to vector store
        ids = self.vector_store.add_documents(chunks)
        
        return ids
    
    async def similarity_search(
        self,
        query: str,
        k: int = 4,
        filter: Optional[dict] = None
    ) -> List[Document]:
        """Perform similarity search."""
        if not self.vector_store:
            await self.initialize()
        
        results = self.vector_store.similarity_search(
            query,
            k=k,
            filter=filter
        )
        
        return results
    
    async def similarity_search_with_score(
        self,
        query: str,
        k: int = 4,
        filter: Optional[dict] = None
    ) -> List[tuple[Document, float]]:
        """Perform similarity search with relevance scores."""
        if not self.vector_store:
            await self.initialize()
        
        results = self.vector_store.similarity_search_with_score(
            query,
            k=k,
            filter=filter
        )
        
        return results
    
    def get_retriever(self, **kwargs):
        """Get a retriever for RAG chains."""
        if not self.vector_store:
            raise RuntimeError("Vector store not initialized")
        
        return self.vector_store.as_retriever(**kwargs)
    
    async def delete_collection(self):
        """Delete the entire collection."""
        if self.vector_store:
            self.vector_store.delete_collection()
    
    async def index_task_knowledge(self, tasks: List[dict]):
        """Index task information for RAG."""
        documents = []
        for task in tasks:
            content = f"""
            Task: {task.get('title', '')}
            Description: {task.get('description', '')}
            Status: {task.get('status', '')}
            Priority: {task.get('priority', '')}
            Project: {task.get('project_name', '')}
            """
            metadata = {
                "task_id": task.get("id"),
                "type": "task",
                "project_id": task.get("project_id"),
            }
            documents.append(Document(page_content=content, metadata=metadata))
        
        if documents:
            await self.add_documents(documents)
    
    async def index_project_knowledge(self, projects: List[dict]):
        """Index project information for RAG."""
        documents = []
        for project in projects:
            content = f"""
            Project: {project.get('name', '')}
            Description: {project.get('description', '')}
            Status: {'Active' if project.get('is_active') else 'Inactive'}
            """
            metadata = {
                "project_id": project.get("id"),
                "type": "project",
            }
            documents.append(Document(page_content=content, metadata=metadata))
        
        if documents:
            await self.add_documents(documents)


# Global vector store instance
vector_store_manager = VectorStoreManager()

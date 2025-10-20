"""LangChain tools for task management operations."""

from datetime import datetime
from typing import List, Optional, Dict, Any

from langchain.tools import BaseTool, tool
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Project, Task, User, TaskStatus, TaskPriority, Notification


class CreateProjectInput(BaseModel):
    """Input schema for create_project tool."""
    name: str = Field(description="Name of the project")
    description: Optional[str] = Field(None, description="Project description")


class CreateTaskInput(BaseModel):
    """Input schema for create_task tool."""
    title: str = Field(description="Title of the task")
    project_id: int = Field(description="ID of the project this task belongs to")
    description: Optional[str] = Field(None, description="Task description")
    priority: str = Field(default="medium", description="Task priority: low, medium, high, urgent")
    deadline: Optional[str] = Field(None, description="Task deadline in ISO format or natural language")
    assignee_ids: Optional[List[int]] = Field(None, description="List of user IDs to assign")


class UpdateTaskInput(BaseModel):
    """Input schema for update_task tool."""
    task_id: int = Field(description="ID of the task to update")
    title: Optional[str] = Field(None, description="New title")
    description: Optional[str] = Field(None, description="New description")
    status: Optional[str] = Field(None, description="New status: todo, in_progress, in_review, done, blocked")
    priority: Optional[str] = Field(None, description="New priority: low, medium, high, urgent")
    deadline: Optional[str] = Field(None, description="New deadline")


class GetProjectTasksInput(BaseModel):
    """Input schema for get_project_tasks tool."""
    project_id: int = Field(description="ID of the project")
    status: Optional[str] = Field(None, description="Filter by status")


class SearchTasksInput(BaseModel):
    """Input schema for search_tasks tool."""
    query: str = Field(description="Search query")
    project_id: Optional[int] = Field(None, description="Filter by project ID")


class TaskManagementTools:
    """Collection of tools for task management operations."""
    
    def __init__(self, db: AsyncSession, current_user: User):
        """Initialize tools with database session and current user."""
        self.db = db
        self.current_user = current_user
    
    async def create_project_impl(self, name: str, description: Optional[str] = None) -> str:
        """Create a new project."""
        try:
            project = Project(
                name=name,
                description=description,
                owner_id=self.current_user.id
            )
            self.db.add(project)
            await self.db.commit()
            await self.db.refresh(project)
            return f"Successfully created project '{name}' with ID {project.id}"
        except Exception as e:
            await self.db.rollback()
            return f"Error creating project: {str(e)}"
    
    async def create_task_impl(
        self,
        title: str,
        project_id: int,
        description: Optional[str] = None,
        priority: str = "medium",
        deadline: Optional[str] = None,
        assignee_ids: Optional[List[int]] = None
    ) -> str:
        """Create a new task."""
        try:
            # Verify project exists and user has access
            result = await self.db.execute(
                select(Project).where(Project.id == project_id)
            )
            project = result.scalar_one_or_none()
            
            if not project:
                return f"Error: Project with ID {project_id} not found"
            
            # Parse priority
            try:
                task_priority = TaskPriority(priority.lower())
            except ValueError:
                task_priority = TaskPriority.MEDIUM
            
            # Create task
            task = Task(
                title=title,
                description=description,
                project_id=project_id,
                creator_id=self.current_user.id,
                priority=task_priority,
                status=TaskStatus.TODO
            )
            
            # Handle deadline
            if deadline:
                try:
                    task.deadline = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
                except Exception:
                    pass  # Skip invalid deadline
            
            self.db.add(task)
            await self.db.flush()
            
            # Assign users
            if assignee_ids:
                for user_id in assignee_ids:
                    result = await self.db.execute(select(User).where(User.id == user_id))
                    user = result.scalar_one_or_none()
                    if user:
                        task.assignees.append(user)
            
            await self.db.commit()
            await self.db.refresh(task)
            
            return f"Successfully created task '{title}' with ID {task.id} in project '{project.name}'"
        except Exception as e:
            await self.db.rollback()
            return f"Error creating task: {str(e)}"
    
    async def update_task_impl(
        self,
        task_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        deadline: Optional[str] = None
    ) -> str:
        """Update an existing task."""
        try:
            result = await self.db.execute(select(Task).where(Task.id == task_id))
            task = result.scalar_one_or_none()
            
            if not task:
                return f"Error: Task with ID {task_id} not found"
            
            # Update fields
            if title:
                task.title = title
            if description:
                task.description = description
            if status:
                try:
                    task.status = TaskStatus(status.lower())
                except ValueError:
                    pass
            if priority:
                try:
                    task.priority = TaskPriority(priority.lower())
                except ValueError:
                    pass
            if deadline:
                try:
                    task.deadline = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
                except Exception:
                    pass
            
            task.updated_at = datetime.utcnow()
            await self.db.commit()
            
            return f"Successfully updated task '{task.title}' (ID: {task_id})"
        except Exception as e:
            await self.db.rollback()
            return f"Error updating task: {str(e)}"
    
    async def get_project_tasks_impl(
        self,
        project_id: int,
        status: Optional[str] = None
    ) -> str:
        """Get all tasks for a project."""
        try:
            query = select(Task).where(Task.project_id == project_id)
            
            if status:
                try:
                    task_status = TaskStatus(status.lower())
                    query = query.where(Task.status == task_status)
                except ValueError:
                    pass
            
            query = query.options(selectinload(Task.assignees))
            result = await self.db.execute(query)
            tasks = result.scalars().all()
            
            if not tasks:
                return f"No tasks found for project ID {project_id}"
            
            task_list = []
            for task in tasks:
                assignees = [a.username for a in task.assignees]
                task_info = (
                    f"- [{task.id}] {task.title} "
                    f"(Status: {task.status.value}, Priority: {task.priority.value}"
                )
                if assignees:
                    task_info += f", Assigned to: {', '.join(assignees)}"
                if task.deadline:
                    task_info += f", Deadline: {task.deadline.strftime('%Y-%m-%d')}"
                task_info += ")"
                task_list.append(task_info)
            
            return f"Tasks for project ID {project_id}:\n" + "\n".join(task_list)
        except Exception as e:
            return f"Error retrieving tasks: {str(e)}"
    
    async def get_my_tasks_impl(self) -> str:
        """Get tasks assigned to the current user."""
        try:
            query = (
                select(Task)
                .join(Task.assignees)
                .where(User.id == self.current_user.id)
                .options(selectinload(Task.project))
            )
            result = await self.db.execute(query)
            tasks = result.scalars().all()
            
            if not tasks:
                return "You have no assigned tasks"
            
            task_list = []
            for task in tasks:
                task_info = (
                    f"- [{task.id}] {task.title} in '{task.project.name}' "
                    f"(Status: {task.status.value}, Priority: {task.priority.value}"
                )
                if task.deadline:
                    task_info += f", Deadline: {task.deadline.strftime('%Y-%m-%d')}"
                task_info += ")"
                task_list.append(task_info)
            
            return "Your assigned tasks:\n" + "\n".join(task_list)
        except Exception as e:
            return f"Error retrieving your tasks: {str(e)}"
    
    async def list_projects_impl(self) -> str:
        """List all projects the user has access to."""
        try:
            query = select(Project).where(
                (Project.owner_id == self.current_user.id) | 
                (Project.members.any(User.id == self.current_user.id))
            )
            result = await self.db.execute(query)
            projects = result.scalars().all()
            
            if not projects:
                return "You have no projects"
            
            project_list = []
            for project in projects:
                # Count tasks
                task_result = await self.db.execute(
                    select(func.count(Task.id)).where(Task.project_id == project.id)
                )
                task_count = task_result.scalar()
                
                project_info = f"- [{project.id}] {project.name} ({task_count} tasks)"
                if project.description:
                    project_info += f" - {project.description}"
                project_list.append(project_info)
            
            return "Your projects:\n" + "\n".join(project_list)
        except Exception as e:
            return f"Error retrieving projects: {str(e)}"
    
    async def send_notification_impl(self, user_id: int, title: str, message: str) -> str:
        """Send a notification to a user."""
        try:
            notification = Notification(
                user_id=user_id,
                title=title,
                message=message
            )
            self.db.add(notification)
            await self.db.commit()
            return f"Notification sent to user ID {user_id}"
        except Exception as e:
            await self.db.rollback()
            return f"Error sending notification: {str(e)}"


def get_agent_tools(db: AsyncSession, current_user: User) -> List[BaseTool]:
    """Get all agent tools with database and user context."""
    tools_instance = TaskManagementTools(db, current_user)
    
    # Create tool wrappers
    @tool("create_project")
    async def create_project(name: str, description: str = None) -> str:
        """Create a new project. Useful for organizing tasks into projects."""
        return await tools_instance.create_project_impl(name, description)
    
    @tool("create_task")
    async def create_task(
        title: str,
        project_id: int,
        description: str = None,
        priority: str = "medium",
        deadline: str = None,
        assignee_ids: List[int] = None
    ) -> str:
        """Create a new task in a project. Specify title and project_id at minimum."""
        return await tools_instance.create_task_impl(
            title, project_id, description, priority, deadline, assignee_ids
        )
    
    @tool("update_task")
    async def update_task(
        task_id: int,
        title: str = None,
        description: str = None,
        status: str = None,
        priority: str = None,
        deadline: str = None
    ) -> str:
        """Update an existing task. Provide task_id and fields to update."""
        return await tools_instance.update_task_impl(
            task_id, title, description, status, priority, deadline
        )
    
    @tool("get_project_tasks")
    async def get_project_tasks(project_id: int, status: str = None) -> str:
        """Get all tasks for a specific project. Optionally filter by status."""
        return await tools_instance.get_project_tasks_impl(project_id, status)
    
    @tool("get_my_tasks")
    async def get_my_tasks() -> str:
        """Get all tasks assigned to the current user."""
        return await tools_instance.get_my_tasks_impl()
    
    @tool("list_projects")
    async def list_projects() -> str:
        """List all projects the user has access to."""
        return await tools_instance.list_projects_impl()
    
    @tool("send_notification")
    async def send_notification(user_id: int, title: str, message: str) -> str:
        """Send a notification to a specific user."""
        return await tools_instance.send_notification_impl(user_id, title, message)
    
    return [
        create_project,
        create_task,
        update_task,
        get_project_tasks,
        get_my_tasks,
        list_projects,
        send_notification,
    ]

"""Task management endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Project, Task, User, TaskStatus
from app.schemas import (
    TaskCreate,
    TaskResponse,
    TaskDetailResponse,
    TaskUpdate,
    KanbanBoard,
    KanbanColumn,
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post("", response_model=TaskDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new task."""
    # Verify project exists and user has access
    result = await db.execute(
        select(Project).where(Project.id == task_data.project_id)
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check access
    if project.owner_id != current_user.id and current_user not in project.members:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Create task
    task = Task(
        title=task_data.title,
        description=task_data.description,
        status=task_data.status,
        priority=task_data.priority,
        project_id=task_data.project_id,
        creator_id=current_user.id,
        deadline=task_data.deadline,
    )
    
    db.add(task)
    await db.flush()
    
    # Add assignees
    if task_data.assignee_ids:
        for user_id in task_data.assignee_ids:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            if user:
                task.assignees.append(user)
    
    await db.commit()
    await db.refresh(task, ["assignees"])
    
    return task


@router.get("", response_model=List[TaskDetailResponse])
async def list_tasks(
    project_id: Optional[int] = Query(None),
    status: Optional[TaskStatus] = Query(None),
    assigned_to_me: bool = Query(False),
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List tasks with optional filters."""
    query = select(Task).options(selectinload(Task.assignees))
    
    # Filter by project
    if project_id:
        query = query.where(Task.project_id == project_id)
    
    # Filter by status
    if status:
        query = query.where(Task.status == status)
    
    # Filter by assigned to current user
    if assigned_to_me:
        query = query.join(Task.assignees).where(User.id == current_user.id)
    
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    tasks = result.scalars().all()
    
    return tasks


@router.get("/{task_id}", response_model=TaskDetailResponse)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific task."""
    query = (
        select(Task)
        .where(Task.id == task_id)
        .options(selectinload(Task.assignees), selectinload(Task.project))
    )
    
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check access through project
    if (task.project.owner_id != current_user.id and 
        current_user not in task.project.members):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    return task


@router.put("/{task_id}", response_model=TaskDetailResponse)
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a task."""
    query = (
        select(Task)
        .where(Task.id == task_id)
        .options(selectinload(Task.assignees), selectinload(Task.project))
    )
    
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check access
    if (task.project.owner_id != current_user.id and 
        current_user not in task.project.members):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Update fields
    update_data = task_data.model_dump(exclude_unset=True, exclude={"assignee_ids"})
    for field, value in update_data.items():
        setattr(task, field, value)
    
    # Update assignees if provided
    if task_data.assignee_ids is not None:
        task.assignees.clear()
        for user_id in task_data.assignee_ids:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            if user:
                task.assignees.append(user)
    
    await db.commit()
    await db.refresh(task, ["assignees"])
    
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a task."""
    query = select(Task).where(Task.id == task_id).options(selectinload(Task.project))
    
    result = await db.execute(query)
    task = result.scalar_one_or_none()
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check access
    if (task.project.owner_id != current_user.id and 
        task.creator_id != current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only project owner or task creator can delete task"
        )
    
    await db.delete(task)
    await db.commit()


@router.get("/projects/{project_id}/kanban", response_model=KanbanBoard)
async def get_kanban_board(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get kanban board view for a project."""
    # Verify project access
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    if project.owner_id != current_user.id and current_user not in project.members:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Get all tasks for the project
    query = (
        select(Task)
        .where(Task.project_id == project_id)
        .order_by(Task.position, Task.created_at)
    )
    
    result = await db.execute(query)
    all_tasks = result.scalars().all()
    
    # Group tasks by status
    columns = []
    for status in TaskStatus:
        tasks = [task for task in all_tasks if task.status == status]
        columns.append(KanbanColumn(
            status=status,
            tasks=[TaskResponse.model_validate(task) for task in tasks]
        ))
    
    return KanbanBoard(project_id=project_id, columns=columns)

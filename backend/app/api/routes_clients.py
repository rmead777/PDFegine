"""API routes for Client management."""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import get_db, get_client
from app.models import Client, ClientSettings
from app.schemas import (
    ClientCreate,
    ClientUpdate,
    ClientResponse,
    ClientSettingsResponse,
    ClientSettingsUpdate,
)

router = APIRouter(prefix="/clients", tags=["clients"])


@router.post("/", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(
    client_data: ClientCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new client."""
    existing = await db.execute(
        select(Client).where(Client.name == client_data.name)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Client with name '{client_data.name}' already exists"
        )

    client = Client(**client_data.model_dump())
    db.add(client)
    await db.flush()
    await db.refresh(client)
    return client


@router.get("/", response_model=List[ClientResponse])
async def list_clients(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """List all clients."""
    result = await db.execute(
        select(Client)
        .order_by(Client.name)
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/{client_id}", response_model=ClientResponse)
async def get_client_by_id(
    client: Client = Depends(get_client)
):
    """Get a client by ID."""
    return client


@router.put("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_data: ClientUpdate,
    client: Client = Depends(get_client),
    db: AsyncSession = Depends(get_db)
):
    """Update a client."""
    update_data = client_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(client, field, value)
    await db.flush()
    await db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_client(
    client: Client = Depends(get_client),
    db: AsyncSession = Depends(get_db)
):
    """Delete a client."""
    await db.delete(client)
    await db.flush()


@router.get("/{client_id}/settings", response_model=ClientSettingsResponse)
async def get_client_settings(
    client_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get client settings."""
    result = await db.execute(
        select(ClientSettings).where(ClientSettings.client_id == client_id)
    )
    settings = result.scalar_one_or_none()
    if not settings:
        settings = ClientSettings(client_id=client_id, settings_json={})
        db.add(settings)
        await db.flush()
        await db.refresh(settings)
    return settings


@router.put("/{client_id}/settings", response_model=ClientSettingsResponse)
async def update_client_settings(
    client_id: UUID,
    settings_data: ClientSettingsUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update client settings."""
    result = await db.execute(
        select(ClientSettings).where(ClientSettings.client_id == client_id)
    )
    settings = result.scalar_one_or_none()
    if not settings:
        settings = ClientSettings(
            client_id=client_id,
            settings_json=settings_data.settings_json
        )
        db.add(settings)
    else:
        settings.settings_json = settings_data.settings_json
    await db.flush()
    await db.refresh(settings)
    return settings

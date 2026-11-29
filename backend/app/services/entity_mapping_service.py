"""
Entity mapping service - Bridge external provider IDs to internal IDs.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_
from app.db.models import EntityMapping
from app.schemas.base import EntityMappingBase, EntityMappingRead
from typing import List, Optional
from uuid import UUID


class EntityMappingService:
    """Service for entity mapping operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, mapping_data: EntityMappingBase) -> EntityMappingRead:
        """Create a new entity mapping."""
        db_mapping = EntityMapping(
            entity_type=mapping_data.entity_type,
            internal_id=mapping_data.internal_id,
            provider_name=mapping_data.provider_name,
            external_id=mapping_data.external_id,
            external_name=mapping_data.external_name,
            is_active=mapping_data.is_active,
        )
        self.session.add(db_mapping)
        await self.session.flush()
        return EntityMappingRead.model_validate(db_mapping)

    async def get_internal_id(
        self,
        entity_type: str,
        provider_name: str,
        external_id: str,
    ) -> Optional[UUID]:
        """Get internal ID from provider ID."""
        result = await self.session.execute(
            select(EntityMapping).where(
                and_(
                    EntityMapping.entity_type == entity_type,
                    EntityMapping.provider_name == provider_name,
                    EntityMapping.external_id == external_id,
                    EntityMapping.is_active == True,
                )
            )
        )
        mapping = result.scalar_one_or_none()
        return mapping.internal_id if mapping else None

    async def get_external_id(
        self,
        entity_type: str,
        internal_id: UUID,
        provider_name: str,
    ) -> Optional[str]:
        """Get external ID from internal ID."""
        result = await self.session.execute(
            select(EntityMapping).where(
                and_(
                    EntityMapping.entity_type == entity_type,
                    EntityMapping.internal_id == internal_id,
                    EntityMapping.provider_name == provider_name,
                    EntityMapping.is_active == True,
                )
            )
        )
        mapping = result.scalar_one_or_none()
        return mapping.external_id if mapping else None

    async def list_by_internal_id(self, entity_type: str, internal_id: UUID) -> List[EntityMappingRead]:
        """List all mappings for an internal ID (across all providers)."""
        result = await self.session.execute(
            select(EntityMapping).where(
                and_(
                    EntityMapping.entity_type == entity_type,
                    EntityMapping.internal_id == internal_id,
                )
            )
        )
        mappings = result.scalars().all()
        return [EntityMappingRead.model_validate(m) for m in mappings]

    async def list_by_provider(self, entity_type: str, provider_name: str) -> List[EntityMappingRead]:
        """List all mappings for a specific provider."""
        result = await self.session.execute(
            select(EntityMapping).where(
                and_(
                    EntityMapping.entity_type == entity_type,
                    EntityMapping.provider_name == provider_name,
                )
            )
        )
        mappings = result.scalars().all()
        return [EntityMappingRead.model_validate(m) for m in mappings]

    async def link_or_update(
        self,
        entity_type: str,
        internal_id: UUID,
        provider_name: str,
        external_id: str,
        external_name: Optional[str] = None,
    ) -> EntityMappingRead:
        """
        Link or update entity mapping.
        If mapping exists, update it. Otherwise, create new.
        """
        result = await self.session.execute(
            select(EntityMapping).where(
                and_(
                    EntityMapping.entity_type == entity_type,
                    EntityMapping.provider_name == provider_name,
                    EntityMapping.external_id == external_id,
                )
            )
        )
        mapping = result.scalar_one_or_none()

        if mapping:
            # Update existing mapping
            mapping.internal_id = internal_id
            mapping.external_name = external_name or mapping.external_name
            mapping.is_active = True
        else:
            # Create new mapping
            mapping = EntityMapping(
                entity_type=entity_type,
                internal_id=internal_id,
                provider_name=provider_name,
                external_id=external_id,
                external_name=external_name,
                is_active=True,
            )
            self.session.add(mapping)

        await self.session.flush()
        return EntityMappingRead.model_validate(mapping)

    async def deactivate(
        self,
        entity_type: str,
        provider_name: str,
        external_id: str,
    ) -> bool:
        """Deactivate a mapping."""
        result = await self.session.execute(
            select(EntityMapping).where(
                and_(
                    EntityMapping.entity_type == entity_type,
                    EntityMapping.provider_name == provider_name,
                    EntityMapping.external_id == external_id,
                )
            )
        )
        mapping = result.scalar_one_or_none()
        if not mapping:
            return False

        mapping.is_active = False
        await self.session.flush()
        return True

    async def commit(self):
        """Commit changes to database."""
        await self.session.commit()

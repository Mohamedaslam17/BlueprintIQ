"""
BlueprintIQ Data Model Review (DMR) Model Service
Responsible for data model submission, structural validation, immutable versioning,
retrieval, and converting generated proposals to canonical DataModelInput.

Guarantees:
- Pure Project A persistence (Zero Project B connection)
- Strict project-tenant isolation by project_id
- Structural validation before persistence
- Immutable auto-incrementing version history (V1 -> V2)
- Proper tagging of GENERATED_PROPOSAL as PROPOSED
"""

import datetime
import uuid
import logging
from typing import Dict, List, Any, Optional, Union

from database import SessionLocal
from models.db_models import (
    DBProject, DBDataModel, DBDataModelEntity, DBAuditEvent
)
from models.data_model_input import (
    DataModelInput, EntityInput, AttributeInput, RelationshipInput, validate_model_structure
)
from services.project_service import get_project

logger = logging.getLogger("blueprintiq.dmr_model_service")


def _get_utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class DataModelService:
    """
    Manages lifecycle, persistence, and versioning of data models for review.
    """

    @staticmethod
    def submit_data_model(
        project_id: str,
        model_data: Union[DataModelInput, Dict[str, Any]],
        created_by: str = "Data Architect"
    ) -> Dict[str, Any]:
        """
        Validates, versions, and persists a canonical data model into Project A.

        Args:
            project_id: Project identifier in Platform DB.
            model_data: DataModelInput instance or raw dictionary.
            created_by: Submitter name or role.

        Returns:
            Dict representation of the persisted model.

        Raises:
            ValueError: If project not found or structural validation fails.
        """
        # 1. Project Verification & Isolation
        project = get_project(project_id)
        if not project:
            raise ValueError(f"Project '{project_id}' not found.")

        # 2. Parse into DataModelInput
        if isinstance(model_data, dict):
            # Ensure project_id is aligned
            model_data["project_id"] = project_id
            model_input = DataModelInput(**model_data)
        elif isinstance(model_data, DataModelInput):
            model_input = model_data
            model_input.project_id = project_id
        else:
            raise ValueError("model_data must be a DataModelInput instance or dictionary.")

        # 3. Structural Validation
        validate_model_structure(model_input)

        now = _get_utc_now()

        with SessionLocal() as db:
            # 4. Determine next sequential version for this project
            existing_models = db.query(DBDataModel).filter(
                DBDataModel.project_id == project_id
            ).all()

            max_version = 0
            for m in existing_models:
                if m.model_version and m.model_version > max_version:
                    max_version = m.model_version

            new_version = max_version + 1
            model_input.model_version = new_version
            if not model_input.created_at:
                model_input.created_at = now

            # 5. Supersede previous active models for this project
            for m in existing_models:
                if m.is_active:
                    m.is_active = False
                    if m.status in ["PROPOSED", "UNDER_REVIEW", "ACTIVE"]:
                        m.status = "SUPERSEDED"
                    m.updated_at = now

            # 6. Create new DBDataModel record
            # Use model_dump() for Pydantic v2 or dict() fallback
            definition_dict = model_input.model_dump() if hasattr(model_input, "model_dump") else model_input.dict()

            db_model = DBDataModel(
                model_id=model_input.model_id,
                project_id=project_id,
                model_name=model_input.model_name,
                model_version=new_version,
                model_type=model_input.model_type,
                description=model_input.description,
                source_format=model_input.source_format,
                status=model_input.status or "PROPOSED",
                model_definition=definition_dict,
                is_active=True,
                created_by=created_by or model_input.created_by or "Data Architect",
                created_at=now,
                updated_at=now
            )
            db.add(db_model)

            # 7. Sync DBDataModelEntity records for query convenience
            # Remove prior entity mappings for this project to maintain 1:1 view with active model
            db.query(DBDataModelEntity).filter(
                DBDataModelEntity.project_id == project_id
            ).delete()

            for entity in model_input.entities:
                entity_dict = entity.model_dump() if hasattr(entity, "model_dump") else entity.dict()
                attributes_list = entity_dict.get("attributes", [])

                # Find relationships relevant to this entity
                entity_relationships = [
                    (r.model_dump() if hasattr(r, "model_dump") else r.dict())
                    for r in model_input.relationships
                    if r.from_entity in [entity.entity_id, entity.entity_name]
                    or r.to_entity in [entity.entity_id, entity.entity_name]
                ]

                db_entity = DBDataModelEntity(
                    entity_id=entity.entity_id,
                    project_id=project_id,
                    entity_name=entity.entity_name,
                    entity_type=entity.entity_type,
                    primary_key=",".join(entity.primary_key) if entity.primary_key else None,
                    grain=entity.grain,
                    business_description=entity.description or entity.business_purpose,
                    scd_type=entity.scd_type,
                    relationships_json=entity_relationships,
                    attributes_json=attributes_list
                )
                db.add(db_entity)

            # 8. Record Audit Event
            audit_event = DBAuditEvent(
                event_id=f"evt_model_submit_{uuid.uuid4().hex[:8]}",
                project_id=project_id,
                phase="DATA_MODEL_REVIEW",
                entity_type="DATA_MODEL",
                entity_id=model_input.model_id,
                event_type="MODEL_SUBMITTED",
                action="SUBMIT_DATA_MODEL",
                title=f"Data Model Submitted (v{new_version})",
                description=f"Data Model '{model_input.model_name}' version {new_version} submitted by {created_by or 'Data Architect'}.",
                actor=created_by or "Data Architect",
                metadata_json={
                    "model_id": model_input.model_id,
                    "model_name": model_input.model_name,
                    "model_version": new_version,
                    "model_type": model_input.model_type,
                    "total_entities": len(model_input.entities),
                    "total_relationships": len(model_input.relationships)
                },
                timestamp=now
            )
            db.add(audit_event)

            db.commit()

            return {
                "model_id": db_model.model_id,
                "project_id": db_model.project_id,
                "model_name": db_model.model_name,
                "model_version": db_model.model_version,
                "model_type": db_model.model_type,
                "description": db_model.description,
                "source_format": db_model.source_format,
                "status": db_model.status,
                "is_active": db_model.is_active,
                "created_by": db_model.created_by,
                "created_at": db_model.created_at,
                "entities_count": len(model_input.entities),
                "relationships_count": len(model_input.relationships),
                "model_definition": definition_dict
            }

    @staticmethod
    def get_active_model_for_review(project_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves the currently active data model for a project.
        """
        with SessionLocal() as db:
            active_model = db.query(DBDataModel).filter(
                DBDataModel.project_id == project_id,
                DBDataModel.is_active == True
            ).order_by(DBDataModel.model_version.desc()).first()

            if not active_model:
                return None

            return {
                "model_id": active_model.model_id,
                "project_id": active_model.project_id,
                "model_name": active_model.model_name,
                "model_version": active_model.model_version,
                "model_type": active_model.model_type,
                "description": active_model.description,
                "source_format": active_model.source_format,
                "status": active_model.status,
                "is_active": active_model.is_active,
                "created_by": active_model.created_by,
                "created_at": active_model.created_at,
                "updated_at": active_model.updated_at,
                "model_definition": active_model.model_definition
            }

    @staticmethod
    def get_model_by_version(project_id: str, version: int) -> Optional[Dict[str, Any]]:
        """
        Retrieves a specific historical version of a data model for a project.
        """
        with SessionLocal() as db:
            model_record = db.query(DBDataModel).filter(
                DBDataModel.project_id == project_id,
                DBDataModel.model_version == version
            ).first()

            if not model_record:
                return None

            return {
                "model_id": model_record.model_id,
                "project_id": model_record.project_id,
                "model_name": model_record.model_name,
                "model_version": model_record.model_version,
                "model_type": model_record.model_type,
                "description": model_record.description,
                "source_format": model_record.source_format,
                "status": model_record.status,
                "is_active": model_record.is_active,
                "created_by": model_record.created_by,
                "created_at": model_record.created_at,
                "updated_at": model_record.updated_at,
                "model_definition": model_record.model_definition
            }

    @staticmethod
    def get_model_versions(project_id: str) -> List[Dict[str, Any]]:
        """
        Retrieves the version history of all data models for a project.
        """
        with SessionLocal() as db:
            records = db.query(DBDataModel).filter(
                DBDataModel.project_id == project_id
            ).order_by(DBDataModel.model_version.desc()).all()

            return [
                {
                    "model_id": r.model_id,
                    "project_id": r.project_id,
                    "model_name": r.model_name,
                    "model_version": r.model_version,
                    "model_type": r.model_type,
                    "description": r.description,
                    "source_format": r.source_format,
                    "status": r.status,
                    "is_active": r.is_active,
                    "created_by": r.created_by,
                    "created_at": r.created_at,
                    "updated_at": r.updated_at
                }
                for r in records
            ]

    @staticmethod
    def convert_generated_proposal_to_canonical(
        generated_pdm: Dict[str, Any],
        project_id: str,
        project_name: Optional[str] = None,
        created_by: str = "BlueprintIQ Proposal Engine"
    ) -> DataModelInput:
        """
        Converts the system-generated star schema proposal (e.g. from DimensionalModelingEngine)
        into a canonical DataModelInput with model_type='GENERATED_PROPOSAL' and status='PROPOSED'.

        Args:
            generated_pdm: Output dictionary containing physical/logical data model structure.
            project_id: Target project identifier.
            project_name: Project name for model title.
            created_by: Engine name.

        Returns:
            DataModelInput instance ready for submission.
        """
        p_name = project_name or project_id
        model_id = f"model_gen_{project_id}"
        model_name = f"{p_name} Proposed Dimensional Model"

        pdm_tables = generated_pdm.get("tables", [])
        entities_list: List[EntityInput] = []
        relationships_list: List[RelationshipInput] = []

        for t_idx, tbl in enumerate(pdm_tables):
            t_name = tbl.get("table_name", f"table_{t_idx}")
            t_id = tbl.get("entity_id") or f"ent_{t_name.lower()}"
            t_type = tbl.get("type", tbl.get("entity_type", "DIMENSION")).upper()
            if "FACT" in t_name.upper() or t_type == "FACT":
                t_type = "FACT"
            elif "BRIDGE" in t_name.upper():
                t_type = "BRIDGE"
            elif "OUTRIGGER" in t_name.upper():
                t_type = "OUTRIGGER"
            else:
                t_type = "DIMENSION"

            # Parse columns into attributes
            raw_columns = tbl.get("columns", [])
            attributes: List[AttributeInput] = []
            pk_cols = tbl.get("primary_key", [])
            if isinstance(pk_cols, str):
                pk_cols = [pk_cols]

            for c_idx, col in enumerate(raw_columns):
                c_name = col.get("name", col.get("column_name", f"col_{c_idx}"))
                c_id = f"attr_{t_name.lower()}_{c_name.lower()}"
                c_type = col.get("type", col.get("data_type", "VARCHAR(255)"))
                c_null = col.get("nullable", col.get("is_nullable", True))
                if isinstance(c_null, str):
                    c_null = c_null.upper() in ["YES", "TRUE", "1", "Y"]

                role = "ATTRIBUTE"
                if c_name in pk_cols or col.get("is_primary_key"):
                    role = "PRIMARY_KEY"
                elif col.get("is_foreign_key") or c_name.endswith("_id") or c_name.endswith("_key"):
                    role = "FOREIGN_KEY"
                elif c_type.upper().startswith(("INT", "NUMERIC", "DECIMAL", "FLOAT", "DOUBLE")) and t_type == "FACT":
                    role = "MEASURE"

                attributes.append(AttributeInput(
                    attribute_id=c_id,
                    attribute_name=c_name,
                    data_type=c_type,
                    nullable=c_null,
                    description=col.get("description"),
                    role=role,
                    source_reference=col.get("source_reference") or col.get("source_column")
                ))

            # Foreign keys / relationships
            fks = tbl.get("foreign_keys", [])
            for fk_idx, fk in enumerate(fks):
                fk_col = fk.get("column", fk.get("column_name"))
                ref_tbl = fk.get("references_table", fk.get("foreign_table"))
                ref_col = fk.get("references_column", fk.get("foreign_column", fk_col))

                if fk_col and ref_tbl:
                    rel_id = f"rel_{t_name}_{ref_tbl}_{fk_idx}"
                    relationships_list.append(RelationshipInput(
                        relationship_id=rel_id,
                        from_entity=t_id,
                        from_attributes=[f"attr_{t_name.lower()}_{fk_col.lower()}"],
                        to_entity=f"ent_{ref_tbl.lower()}",
                        to_attributes=[f"attr_{ref_tbl.lower()}_{(ref_col or fk_col).lower()}"],
                        relationship_type="ONE_TO_MANY",
                        description=f"Foreign key link from {t_name}.{fk_col} to {ref_tbl}.{ref_col or fk_col}"
                    ))

            entities_list.append(EntityInput(
                entity_id=t_id,
                entity_name=t_name,
                entity_type=t_type,
                description=tbl.get("description", tbl.get("table_description")),
                grain=tbl.get("grain", tbl.get("granularity", {}).get("statement") if isinstance(tbl.get("granularity"), dict) else None),
                primary_key=[f"attr_{t_name.lower()}_{pk.lower()}" for pk in pk_cols] if pk_cols else [],
                surrogate_key=f"attr_{t_name.lower()}_{pk_cols[0].lower()}" if pk_cols else None,
                attributes=attributes
            ))

        # Adjust relationship entity and attribute IDs if needed to match defined entities
        valid_entity_map = {e.entity_id: e for e in entities_list}
        valid_name_map = {e.entity_name: e for e in entities_list}
        cleaned_relationships: List[RelationshipInput] = []

        for rel in relationships_list:
            # Check if to_entity matches by name
            target_entity = valid_entity_map.get(rel.to_entity) or valid_name_map.get(rel.to_entity)
            from_entity = valid_entity_map.get(rel.from_entity) or valid_name_map.get(rel.from_entity)

            if target_entity and from_entity:
                target_attr_map = {a.attribute_id: a.attribute_id for a in target_entity.attributes}
                target_attr_map.update({a.attribute_name: a.attribute_id for a in target_entity.attributes})

                from_attr_map = {a.attribute_id: a.attribute_id for a in from_entity.attributes}
                from_attr_map.update({a.attribute_name: a.attribute_id for a in from_entity.attributes})

                clean_from_attrs = [from_attr_map.get(fa, fa) for fa in rel.from_attributes if fa in from_attr_map]
                clean_to_attrs = [target_attr_map.get(ta, ta) for ta in rel.to_attributes if ta in target_attr_map]

                if clean_from_attrs and clean_to_attrs and len(clean_from_attrs) == len(clean_to_attrs):
                    cleaned_relationships.append(RelationshipInput(
                        relationship_id=rel.relationship_id,
                        from_entity=from_entity.entity_id,
                        from_attributes=clean_from_attrs,
                        to_entity=target_entity.entity_id,
                        to_attributes=clean_to_attrs,
                        relationship_type=rel.relationship_type,
                        description=rel.description
                    ))

        return DataModelInput(
            model_id=model_id,
            project_id=project_id,
            model_name=model_name,
            model_version=1,
            model_type="GENERATED_PROPOSAL",
            description=f"Kimball Star Schema Proposal derived deterministically from approved SSA source context for project '{p_name}'.",
            source_format="GENERATED",
            status="PROPOSED",
            entities=entities_list,
            relationships=cleaned_relationships,
            created_by=created_by,
            created_at=_get_utc_now()
        )

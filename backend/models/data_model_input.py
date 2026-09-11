"""
BlueprintIQ Canonical Data Model Input Models & Structural Validator
Defines the canonical schema representation for Existing, Proposed, and Generated Data Models,
along with strict structural validation rules.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class AttributeInput(BaseModel):
    """
    Canonical attribute definition within an entity.
    """
    attribute_id: str = Field(..., description="Unique attribute identifier within the entity")
    attribute_name: str = Field(..., description="Physical or logical attribute name")
    data_type: str = Field(..., description="Data type (e.g. VARCHAR(100), INTEGER, TIMESTAMP, NUMERIC(18,2))")
    nullable: bool = Field(True, description="Whether the attribute allows NULL values")
    description: Optional[str] = Field(None, description="Functional or business description of the attribute")
    role: Optional[str] = Field(None, description="Attribute role (PRIMARY_KEY, FOREIGN_KEY, SURROGATE_KEY, BUSINESS_KEY, MEASURE, ATTRIBUTE)")
    source_reference: Optional[str] = Field(None, description="Source table and column reference (e.g. source_table.column_name)")
    business_definition: Optional[str] = Field(None, description="Business definition or business terminology mapping")


class EntityInput(BaseModel):
    """
    Canonical entity/table definition within a data model.
    """
    entity_id: str = Field(..., description="Unique entity identifier within the model")
    entity_name: str = Field(..., description="Entity or table name")
    entity_type: str = Field(..., description="Entity type: FACT, DIMENSION, BRIDGE, OUTRIGGER, STAGING, HUB, SATELLITE, LINK")
    description: Optional[str] = Field(None, description="Detailed description of the entity")
    grain: Optional[str] = Field(None, description="Granularity statement (e.g., 'One row per transaction event')")
    business_purpose: Optional[str] = Field(None, description="Business justification and purpose")
    primary_key: Optional[List[str]] = Field(default_factory=list, description="Primary key attribute names or IDs")
    business_keys: Optional[List[str]] = Field(default_factory=list, description="Business/natural key attributes")
    surrogate_key: Optional[str] = Field(None, description="Surrogate key attribute name or ID")
    unique_keys: Optional[List[List[str]]] = Field(default_factory=list, description="Alternative unique composite key sets")
    scd_type: Optional[str] = Field(None, description="Slowly Changing Dimension type: TYPE_0, TYPE_1, TYPE_2, TYPE_3, TYPE_6")
    measures: Optional[List[str]] = Field(default_factory=list, description="Numeric fact/measure attribute names")
    attributes: List[AttributeInput] = Field(..., description="List of attributes in this entity")


class RelationshipInput(BaseModel):
    """
    Canonical relationship/foreign key link between two entities.
    """
    relationship_id: str = Field(..., description="Unique relationship identifier")
    from_entity: str = Field(..., description="Child/referencing entity ID or name (e.g. Fact table)")
    from_attributes: List[str] = Field(..., description="Foreign key attributes in the from_entity")
    to_entity: str = Field(..., description="Parent/referenced entity ID or name (e.g. Dimension table)")
    to_attributes: List[str] = Field(..., description="Primary/referenced key attributes in the to_entity")
    relationship_type: str = Field("ONE_TO_MANY", description="Relationship type: ONE_TO_ONE, ONE_TO_MANY, MANY_TO_MANY")
    cardinality: Optional[str] = Field(None, description="Detailed cardinality string e.g. 1:N, N:1, 1:1, M:N")
    optionality: Optional[str] = Field(None, description="Optionality e.g. MANDATORY, OPTIONAL")
    description: Optional[str] = Field(None, description="Functional description of the relationship")


class DataModelInput(BaseModel):
    """
    Canonical root container for a complete Data Model (Existing, Proposed, or Generated Proposal).
    """
    model_id: str = Field(..., description="Unique data model identifier")
    project_id: str = Field(..., description="Target project ID in Platform DB (Project A)")
    model_name: str = Field(..., description="Descriptive name of the data model")
    model_version: int = Field(1, description="Sequential version number")
    model_type: str = Field("PROPOSED", description="Model category: EXISTING | PROPOSED | GENERATED_PROPOSAL")
    description: Optional[str] = Field(None, description="Model overview and architectural notes")
    source_format: str = Field("JSON", description="Original format: JSON | DDL | GENERATED")
    status: str = Field("PROPOSED", description="Lifecycle status: DRAFT | PROPOSED | UNDER_REVIEW | ACTIVE | SUPERSEDED")
    entities: List[EntityInput] = Field(..., description="List of entities in the data model")
    relationships: List[RelationshipInput] = Field(default_factory=list, description="List of relationships between entities")
    created_by: Optional[str] = Field("Data Architect", description="Actor or tool that created this model")
    created_at: Optional[str] = Field(None, description="ISO timestamp of creation")


def validate_model_structure(model: DataModelInput) -> Dict[str, Any]:
    """
    Performs structural validation on a DataModelInput instance.

    Validation Rules:
    1. Required non-empty string fields: model_id, project_id, model_name.
    2. Entity IDs must be unique within the model.
    3. Attribute IDs must be unique within each entity.
    4. Entities must contain at least one attribute.
    5. Relationships:
       - from_entity and to_entity must reference existing entities (by entity_id or entity_name).
       - from_attributes must exist on from_entity.
       - to_attributes must exist on to_entity.
       - len(from_attributes) must equal len(to_attributes).

    Raises:
        ValueError: If any structural validation rule is violated.

    Returns:
        Dict with validation summary.
    """
    if not model.model_id or not model.model_id.strip():
        raise ValueError("model_id is required and cannot be empty.")
    if not model.project_id or not model.project_id.strip():
        raise ValueError("project_id is required and cannot be empty.")
    if not model.model_name or not model.model_name.strip():
        raise ValueError("model_name is required and cannot be empty.")

    # Validate entity uniqueness and build lookup maps
    entity_ids = set()
    entity_names = set()
    entity_attr_map: Dict[str, set] = {}

    for idx, entity in enumerate(model.entities):
        e_id = (entity.entity_id or "").strip()
        e_name = (entity.entity_name or "").strip()

        if not e_id:
            raise ValueError(f"Entity at index {idx} has an empty entity_id.")
        if not e_name:
            raise ValueError(f"Entity '{e_id}' has an empty entity_name.")

        if e_id in entity_ids:
            raise ValueError(f"Duplicate entity_id found: '{e_id}'. Entity IDs must be unique within the model.")
        entity_ids.add(e_id)
        entity_names.add(e_name)

        if not entity.attributes or len(entity.attributes) == 0:
            raise ValueError(f"Entity '{e_name}' ({e_id}) must contain at least one attribute.")

        # Check attribute uniqueness within entity
        attr_ids = set()
        attr_names = set()
        for a_idx, attr in enumerate(entity.attributes):
            a_id = (attr.attribute_id or "").strip()
            a_name = (attr.attribute_name or "").strip()

            if not a_id:
                raise ValueError(f"Entity '{e_name}' has an attribute at index {a_idx} with empty attribute_id.")
            if not a_name:
                raise ValueError(f"Entity '{e_name}' has an attribute '{a_id}' with empty attribute_name.")

            if a_id in attr_ids:
                raise ValueError(f"Duplicate attribute_id '{a_id}' in entity '{e_name}'. Attribute IDs must be unique within an entity.")
            attr_ids.add(a_id)
            attr_names.add(a_name)

        # Store combined IDs and names for flexible relationship referencing
        all_attr_identifiers = attr_ids.union(attr_names)
        entity_attr_map[e_id] = all_attr_identifiers
        entity_attr_map[e_name] = all_attr_identifiers

    # Validate relationships referential integrity
    valid_entity_identifiers = entity_ids.union(entity_names)
    rel_ids = set()

    for r_idx, rel in enumerate(model.relationships):
        r_id = (rel.relationship_id or "").strip()
        if not r_id:
            raise ValueError(f"Relationship at index {r_idx} has an empty relationship_id.")
        if r_id in rel_ids:
            raise ValueError(f"Duplicate relationship_id found: '{r_id}'.")
        rel_ids.add(r_id)

        from_e = (rel.from_entity or "").strip()
        to_e = (rel.to_entity or "").strip()

        if from_e not in valid_entity_identifiers:
            raise ValueError(
                f"Relationship '{r_id}' references non-existent from_entity '{from_e}'. "
                f"Available entities: {sorted(list(entity_names))}"
            )
        if to_e not in valid_entity_identifiers:
            raise ValueError(
                f"Relationship '{r_id}' references non-existent to_entity '{to_e}'. "
                f"Available entities: {sorted(list(entity_names))}"
            )

        if not rel.from_attributes or len(rel.from_attributes) == 0:
            raise ValueError(f"Relationship '{r_id}' must specify at least one from_attribute.")
        if not rel.to_attributes or len(rel.to_attributes) == 0:
            raise ValueError(f"Relationship '{r_id}' must specify at least one to_attribute.")
        if len(rel.from_attributes) != len(rel.to_attributes):
            raise ValueError(
                f"Relationship '{r_id}' attribute count mismatch: "
                f"from_attributes has {len(rel.from_attributes)} items, to_attributes has {len(rel.to_attributes)} items."
            )

        # Check attributes exist on referencing entities
        from_attrs_allowed = entity_attr_map.get(from_e, set())
        for fa in rel.from_attributes:
            if fa not in from_attrs_allowed:
                raise ValueError(
                    f"Relationship '{r_id}' references attribute '{fa}' which does not exist in from_entity '{from_e}'."
                )

        to_attrs_allowed = entity_attr_map.get(to_e, set())
        for ta in rel.to_attributes:
            if ta not in to_attrs_allowed:
                raise ValueError(
                    f"Relationship '{r_id}' references attribute '{ta}' which does not exist in to_entity '{to_e}'."
                )

    return {
        "is_valid": True,
        "model_id": model.model_id,
        "project_id": model.project_id,
        "total_entities": len(model.entities),
        "total_relationships": len(model.relationships)
    }

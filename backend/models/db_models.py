from sqlalchemy import Column, String, Integer, JSON, Text
from database import Base

class DBProject(Base):
    __tablename__ = "projects"
    
    project_id = Column(String, primary_key=True, index=True)
    project_name = Column(String)
    domain = Column(String)
    description = Column(Text, nullable=True)
    status = Column(String)
    current_stage = Column(String)
    progress = Column(Integer)
    stages = Column(JSON)
    documents = Column(JSON)
    created_at = Column(String)
    updated_at = Column(String)

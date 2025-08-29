from sqlalchemy import Column, String, DateTime, Text, Float, Boolean, Integer, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.database import Base


class Recommendation(Base):
    __tablename__ = "recommendations"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Core recommendation data
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    product_id = Column(String(36), ForeignKey("products.id"), nullable=False)
    vendor_id = Column(String(36), ForeignKey("vendors.id"), nullable=False)
    
    # Recommendation metrics
    score = Column(Float)  # 0.0 to 1.0 confidence score
    reason = Column(Text)  # "Based on your preference for sativa and citrus flavors"
    algorithm_version = Column(String(20), default="v1.0")
    
    # User interaction
    accepted = Column(Boolean, default=None)  # None=not responded, True=clicked, False=rejected
    feedback = Column(Integer)  # 1-5 stars, or thumbs up/down as 1/0
    user_notes = Column(Text)  # Optional user feedback
    
    # Context data
    recommendation_context = Column(JSON)  # Session data, location, etc.
    presentation_format = Column(String(50))  # "chat", "list", "card"
    
    created_at = Column(DateTime, default=func.now())
    responded_at = Column(DateTime)  # When user gave feedback
    
    # Relationships
    user = relationship("User", back_populates="recommendations")
    product = relationship("Product", back_populates="recommendations")
    vendor = relationship("Vendor")
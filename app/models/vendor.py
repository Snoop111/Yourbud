from sqlalchemy import Column, String, DateTime, Text, Float, Boolean, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.database import Base


class Vendor(Base):
    __tablename__ = "vendors"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Basic information
    name = Column(String(200), nullable=False)
    slug = Column(String(200), unique=True)  # URL-friendly name
    
    # Location data
    location_lat = Column(Float)
    location_lng = Column(Float)
    address = Column(Text)
    city = Column(String(100))
    province = Column(String(100))
    postal_code = Column(String(10))
    
    # Contact information
    phone = Column(String(20))
    email = Column(String(100))
    website = Column(String(200))
    
    # Business details
    commission_rate = Column(Float, default=0.15)  # Default 15%
    integration_type = Column(String(50))  # "woocommerce", "api", "csv", "manual"
    woocommerce_url = Column(String(200))
    
    # Status
    active = Column(Boolean, default=True)
    verified = Column(Boolean, default=False)
    
    # Metadata
    description = Column(Text)
    logo_url = Column(String(500))
    operating_hours = Column(String(200))  # "Mon-Fri: 9-17, Sat: 9-15"
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    products = relationship("Product", back_populates="vendor")
    referrals = relationship("Referral", back_populates="vendor")
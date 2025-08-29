from sqlalchemy import Column, String, DateTime, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.database import Base


class Referral(Base):
    __tablename__ = "referrals"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Referral tracking
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    vendor_id = Column(String(36), ForeignKey("vendors.id"), nullable=False)
    referral_code = Column(String(20), unique=True, index=True)
    
    # Status tracking
    status = Column(String(20), default="pending")  # pending, clicked, purchased, completed, cancelled
    
    # Financial data
    commission_amount = Column(Float, default=0.0)
    order_value = Column(Float, default=0.0)
    commission_rate = Column(Float)  # Rate at time of referral
    
    # Order information (if available)
    vendor_order_id = Column(String(100))  # Store's internal order ID
    woocommerce_order_id = Column(String(50))
    order_details = Column(JSON)  # Products purchased, quantities, etc.
    
    # Timestamps
    created_at = Column(DateTime, default=func.now())
    clicked_at = Column(DateTime)  # When user clicked the referral
    purchased_at = Column(DateTime)  # When order was placed
    completed_at = Column(DateTime)  # When commission was paid
    
    # Relationships
    user = relationship("User", back_populates="referrals")
    vendor = relationship("Vendor", back_populates="referrals")
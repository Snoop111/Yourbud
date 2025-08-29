from sqlalchemy import Column, String, DateTime, Boolean, Text, Float, Integer, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from app.database import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    whatsapp_number = Column(String(20), unique=True, index=True)
    name = Column(String(100))
    email = Column(String(100))
    id_number = Column(String(20))
    address = Column(Text)
    member_status = Column(String(20), default="pending")  # pending, active, suspended
    member_since = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    preferences = relationship("UserPreferences", back_populates="user", uselist=False)
    conversations = relationship("Conversation", back_populates="user")
    recommendations = relationship("Recommendation", back_populates="user")
    referrals = relationship("Referral", back_populates="user")


class UserPreferences(Base):
    __tablename__ = "user_preferences"
    
    user_id = Column(String(36), ForeignKey("users.id"), primary_key=True)
    
    # Strain preferences  
    strain_type_preference = Column(JSON)  # {"sativa": 0.7, "indica": 0.3}
    flavor_profiles = Column(JSON)  # ["citrus", "earthy", "sweet"]
    effect_preferences = Column(JSON)  # ["relaxed", "creative", "energetic"]
    
    # Budget preferences
    price_range_min = Column(Float, default=0)
    price_range_max = Column(Float, default=1000)
    
    # Potency preferences
    potency_preference = Column(JSON)  # {"thc": "15-20%", "cbd": "low"}
    
    # Behavioral data
    avg_order_value = Column(Float, default=0)
    purchase_frequency = Column(String(20))  # "weekly", "bi-weekly", "monthly"
    price_sensitivity = Column(String(20), default="mid")  # "budget", "mid", "premium"
    
    # Purchase history summary
    favorite_strains = Column(JSON)  # ["Purple Haze", "White Widow"]
    total_orders = Column(Integer, default=0)
    
    # Engagement metrics
    bot_interactions = Column(Integer, default=0)
    recommendation_accepts = Column(Float, default=0.0)  # acceptance rate
    
    # Location preferences
    preferred_stores = Column(JSON)  # ["store1", "store2"]
    travel_radius = Column(Integer, default=10)  # km willing to travel
    last_location = Column(JSON)  # {"lat": -33.9249, "lng": 18.4241}
    
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="preferences")
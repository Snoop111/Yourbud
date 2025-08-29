from sqlalchemy import Column, String, DateTime, Text, Float, Integer, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.database import Base


class Product(Base):
    __tablename__ = "products"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Product identification
    name = Column(String(200), nullable=False)
    canonical_name = Column(String(200))  # Normalized strain name
    woocommerce_id = Column(String(50))  # WooCommerce product ID
    sku = Column(String(100))
    
    # Cannabis-specific data
    type = Column(String(50))  # "sativa", "indica", "hybrid"
    thc_percentage = Column(Float)
    cbd_percentage = Column(Float)
    terpenes = Column(JSON)  # {"myrcene": 0.5, "limonene": 0.3}
    effects = Column(JSON)  # ["euphoric", "creative", "energetic"]
    flavors = Column(JSON)  # ["citrus", "earthy", "sweet"]
    medical_uses = Column(JSON)  # ["stress", "depression", "pain"]
    genetics = Column(String(200))  # "Haze x Purple Thai"
    
    # Vendor information
    vendor_id = Column(String(36), ForeignKey("vendors.id"))
    price = Column(Float)
    stock_quantity = Column(Integer, default=0)
    
    # Metadata
    description = Column(Text)
    image_url = Column(String(500))
    is_active = Column(String(10), default="active")  # active, inactive, out_of_stock
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    vendor = relationship("Vendor", back_populates="products")
    recommendations = relationship("Recommendation", back_populates="product")
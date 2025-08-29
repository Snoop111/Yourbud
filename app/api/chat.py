from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.database import get_db
from app.models import User, Conversation, UserPreferences
from app.services.claude_mcp_service import claude_mcp_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatMessage(BaseModel):
    message: str
    user_id: Optional[str] = None
    whatsapp_number: Optional[str] = None
    location: Optional[Dict[str, float]] = None  # {"lat": -33.9249, "lng": 18.4241}


class ChatResponse(BaseModel):
    response: str
    user_id: str
    intent: Optional[str] = None
    recommendations: Optional[List[Dict[str, Any]]] = None


@router.post("/message", response_model=ChatResponse)
async def send_message(chat_message: ChatMessage, db: Session = Depends(get_db)):
    """
    Handle incoming chat messages from website widget or WhatsApp
    """
    try:
        # Find or create user
        user = None
        if chat_message.user_id:
            user = db.query(User).filter(User.id == chat_message.user_id).first()
        elif chat_message.whatsapp_number:
            user = db.query(User).filter(User.whatsapp_number == chat_message.whatsapp_number).first()
        
        if not user:
            # Create new user
            user = User(
                whatsapp_number=chat_message.whatsapp_number,
                member_status="trial"  # Allow trial access for website widget
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            
            # Create default preferences
            preferences = UserPreferences(user_id=user.id)
            db.add(preferences)
            db.commit()
        
        # Get conversation history (last 10 messages)
        recent_conversations = db.query(Conversation).filter(
            Conversation.user_id == user.id
        ).order_by(Conversation.timestamp.desc()).limit(10).all()
        
        # Build message history for Claude
        messages = []
        for conv in reversed(recent_conversations):
            if conv.message_content:
                messages.append({"role": "user", "content": conv.message_content})
            if conv.bot_response:
                messages.append({"role": "assistant", "content": conv.bot_response})
        
        # Add current message
        messages.append({"role": "user", "content": chat_message.message})
        
        # Get user preferences for context
        user_preferences = db.query(UserPreferences).filter(
            UserPreferences.user_id == user.id
        ).first()
        
        # Generate response using Claude with MCP tools
        claude_response = await claude_mcp_service.chat_with_tools(
            messages=messages,
            user_id=str(user.id),
            system_prompt=f"""You are YourBud AI, a cannabis recommendation assistant for South Africa.

You help users discover cannabis products based on their preferences, budget, and location.
You have access to WooCommerce tools to get real product information from the store.

User context:
- Member status: {user.member_status}
- Preferences: {user_preferences.__dict__ if user_preferences else "Not set"}
- Location: {chat_message.location}

When users ask about sleep/relaxation, use get_sleep_products.
When they ask about energy/creativity, use get_energy_products.
For general product queries, use get_products.

Always provide specific, helpful recommendations based on the actual products available in the store.
Include strain type, effects, THC levels, prices, and why you're recommending each product."""
        )
        
        # Determine intent (basic keyword matching for now)
        intent = detect_intent(chat_message.message)
        
        # Save conversation
        conversation = Conversation(
            user_id=user.id,
            message_type="user",
            message_content=chat_message.message,
            bot_response=claude_response["response"],
            intent=intent,
            timestamp=datetime.utcnow()
        )
        db.add(conversation)
        
        # Update user interaction count
        if user_preferences:
            user_preferences.bot_interactions += 1
        
        db.commit()
        
        # Get structured recommendations for API response
        recommendations = []
        if intent in ["recommendation", "product_search", "strain_info"]:
            recommendations = await claude_mcp_service.get_product_recommendations_with_tools(
                user_query=chat_message.message,
                user_preferences=user_preferences.__dict__ if user_preferences else {}
            )
        
        return ChatResponse(
            response=claude_response["response"],
            user_id=str(user.id),
            intent=intent,
            recommendations=recommendations
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat processing error: {str(e)}")


def detect_intent(message: str) -> str:
    """
    Basic intent detection based on keywords
    TODO: Replace with proper NLP/Claude-based intent detection
    """
    message_lower = message.lower()
    
    if any(word in message_lower for word in ["recommend", "suggestion", "what should", "help me find"]):
        return "recommendation"
    elif any(word in message_lower for word in ["sleep", "insomnia", "tired", "rest", "bedtime", "night"]):
        return "product_search"  # Will trigger sleep strain search
    elif any(word in message_lower for word in ["strain", "product", "weed", "cannabis"]):
        return "product_search"
    elif any(word in message_lower for word in ["price", "cost", "cheap", "expensive", "budget"]):
        return "pricing"
    elif any(word in message_lower for word in ["near", "location", "store", "shop", "dispensary"]):
        return "location"
    elif any(word in message_lower for word in ["effect", "feel", "high", "relax", "energy", "creative", "focus"]):
        return "strain_info"
    elif any(word in message_lower for word in ["order", "buy", "purchase"]):
        return "order"
    else:
        return "general"


@router.get("/history/{user_id}")
async def get_chat_history(user_id: str, db: Session = Depends(get_db)):
    """Get chat history for a user"""
    conversations = db.query(Conversation).filter(
        Conversation.user_id == user_id
    ).order_by(Conversation.timestamp.desc()).limit(50).all()
    
    return [
        {
            "message": conv.message_content,
            "response": conv.bot_response,
            "intent": conv.intent,
            "timestamp": conv.timestamp
        }
        for conv in reversed(conversations)
    ]
import asyncio
import json
import subprocess
from typing import List, Dict, Any, Optional
from anthropic import Anthropic
from app.config import settings


class ClaudeService:
    def __init__(self):
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        self.mcp_process = None
        
    async def start_mcp_server(self):
        """Start the WooCommerce MCP server"""
        try:
            # Start MCP server process
            self.mcp_process = await asyncio.create_subprocess_exec(
                "node", "./mcp-server/build/index.js",
                env={
                    "WOOCOMMERCE_URL": settings.yourbud_base_url,
                    "WOOCOMMERCE_CONSUMER_KEY": settings.woocommerce_consumer_key,
                    "WOOCOMMERCE_CONSUMER_SECRET": settings.woocommerce_consumer_secret
                },
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            return True
        except Exception as e:
            print(f"Failed to start MCP server: {e}")
            return False
    
    async def stop_mcp_server(self):
        """Stop the MCP server"""
        if self.mcp_process:
            self.mcp_process.terminate()
            await self.mcp_process.wait()
    
    async def chat_with_claude(
        self, 
        messages: List[Dict[str, str]], 
        user_id: str,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send messages to Claude with MCP tools available
        """
        try:
            # Default system prompt for cannabis recommendations
            if not system_prompt:
                system_prompt = """You are YourBud AI, a cannabis recommendation assistant for South Africa.
                
You help users discover cannabis products based on their preferences, budget, and location. 
You have access to WooCommerce tools to get product information and create orders.

Key capabilities:
- Personalized strain recommendations
- Location-based store suggestions  
- Budget-conscious product filtering
- Educational information about effects and flavors
- Order placement assistance

Always be helpful, knowledgeable, and compliant with South African cannabis laws.
Focus on harm reduction and responsible consumption."""

            # For now, we'll use basic Claude API without MCP tools
            # TODO: Integrate proper MCP client when available
            response = self.client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                system=system_prompt,
                messages=messages
            )
            
            return {
                "response": response.content[0].text,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
            }
            
        except Exception as e:
            print(f"Error calling Claude API: {e}")
            return {
                "response": "I'm sorry, I'm having trouble processing your request right now. Please try again later.",
                "error": str(e)
            }
    
    async def get_product_recommendations(
        self, 
        user_preferences: Dict[str, Any],
        location: Optional[Dict[str, float]] = None,
        budget_range: Optional[tuple] = None,
        intent: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get product recommendations using WooCommerce data
        """
        try:
            from app.services.woocommerce_service import woocommerce_service
            
            # Determine what type of products to recommend based on intent and user message
            if intent == "product_search" or "sleep" in str(user_preferences).lower():
                # Look for sleep-related products
                recommendations = await woocommerce_service.get_sleep_strains()
            elif "energy" in str(user_preferences).lower() or "creative" in str(user_preferences).lower():
                # Look for energy/creativity products
                recommendations = await woocommerce_service.get_energy_strains()
            else:
                # General recommendations
                products = await woocommerce_service.get_products(per_page=10)
                recommendations = [woocommerce_service.parse_product_data(p) for p in products[:5]]
            
            return recommendations
            
        except Exception as e:
            print(f"Error getting product recommendations: {e}")
            # Fallback to mock data
            return [
                {
                    "id": "1",
                    "name": "Purple Haze",
                    "type": "sativa",
                    "price": 60,
                    "effects": ["euphoric", "creative", "energetic"],
                    "flavors": ["citrus", "sweet"],
                    "description": "A classic sativa strain perfect for creativity and focus"
                }
            ]


# Global instance
claude_service = ClaudeService()
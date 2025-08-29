import asyncio
import json
from typing import List, Dict, Any, Optional
from anthropic import Anthropic
from app.config import settings
from app.services.mcp_client import mcp_client


class ClaudeMCPService:
    def __init__(self):
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        
    async def chat_with_tools(
        self, 
        messages: List[Dict[str, str]], 
        user_id: str,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Chat with Claude using MCP tools for WooCommerce integration
        """
        try:
            if not system_prompt:
                system_prompt = """You are YourBud AI, a cannabis recommendation assistant for South Africa.

You help users discover cannabis products based on their preferences, budget, and location.
You have access to WooCommerce tools to get real product information.

Available tools:
- get_products: Get a list of cannabis products from the store
- get_sleep_products: Get products specifically good for sleep (indica-dominant)
- get_energy_products: Get products good for energy and creativity (sativa-dominant)
- get_product: Get detailed information about a specific product

When users ask about:
- Sleep/relaxation: Use get_sleep_products
- Energy/creativity: Use get_energy_products  
- General products: Use get_products
- Specific strain: Use get_product if you have an ID

Always provide helpful, personalized recommendations based on the actual products available.
Focus on strain type (indica/sativa/hybrid), effects, THC levels, and price when making recommendations.
"""

            # Define the tools available to Claude
            tools = [
                {
                    "name": "get_products",
                    "description": "Get a list of cannabis products from the WooCommerce store",
                    "input_schema": {
                        "type": "object",
                        "properties": {
                            "filters": {
                                "type": "object",
                                "description": "Optional filters for products"
                            }
                        }
                    }
                },
                {
                    "name": "get_sleep_products", 
                    "description": "Get cannabis products specifically good for sleep and relaxation (indica-dominant strains)",
                    "input_schema": {
                        "type": "object",
                        "properties": {}
                    }
                },
                {
                    "name": "get_energy_products",
                    "description": "Get cannabis products good for energy, creativity, and focus (sativa-dominant strains)",
                    "input_schema": {
                        "type": "object", 
                        "properties": {}
                    }
                },
                {
                    "name": "get_product",
                    "description": "Get detailed information about a specific cannabis product by ID",
                    "input_schema": {
                        "type": "object",
                        "properties": {
                            "product_id": {
                                "type": "string",
                                "description": "The WooCommerce product ID"
                            }
                        },
                        "required": ["product_id"]
                    }
                }
            ]
            
            # Call Claude with tool support
            response = self.client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                system=system_prompt,
                messages=messages,
                tools=tools
            )
            
            # Handle tool calls
            if response.stop_reason == "tool_use":
                # Process tool calls
                tool_results = []
                for content_block in response.content:
                    if content_block.type == "tool_use":
                        tool_result = await self._execute_tool(content_block.name, content_block.input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": content_block.id,
                            "content": json.dumps(tool_result)
                        })
                
                # Continue conversation with tool results
                messages.append({
                    "role": "assistant", 
                    "content": response.content
                })
                messages.append({
                    "role": "user",
                    "content": tool_results
                })
                
                # Get final response
                final_response = self.client.messages.create(
                    model="claude-3-haiku-20240307",
                    max_tokens=1000,
                    system=system_prompt,
                    messages=messages,
                    tools=tools
                )
                
                return {
                    "response": final_response.content[0].text if final_response.content else "I'm having trouble processing that request.",
                    "usage": {
                        "input_tokens": response.usage.input_tokens + final_response.usage.input_tokens,
                        "output_tokens": response.usage.output_tokens + final_response.usage.output_tokens
                    },
                    "tool_calls": len(tool_results)
                }
            
            else:
                # No tool use, return direct response
                return {
                    "response": response.content[0].text if response.content else "I'm having trouble processing that request.",
                    "usage": {
                        "input_tokens": response.usage.input_tokens,
                        "output_tokens": response.usage.output_tokens
                    },
                    "tool_calls": 0
                }
                
        except Exception as e:
            print(f"Error in Claude MCP chat: {e}")
            return {
                "response": "I'm sorry, I'm having trouble processing your request right now. Please try again later.",
                "error": str(e),
                "tool_calls": 0
            }
    
    async def _execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> Any:
        """Execute a tool call via MCP"""
        try:
            print(f"Executing tool: {tool_name} with input: {tool_input}")
            
            if tool_name == "get_products":
                filters = tool_input.get("filters", {})
                return await mcp_client.get_products(filters)
            
            elif tool_name == "get_sleep_products":
                return await mcp_client.get_sleep_products()
            
            elif tool_name == "get_energy_products":
                return await mcp_client.get_energy_products()
            
            elif tool_name == "get_product":
                product_id = tool_input.get("product_id")
                if not product_id:
                    return {"error": "Product ID is required"}
                return await mcp_client.get_product(product_id)
            
            else:
                return {"error": f"Unknown tool: {tool_name}"}
                
        except Exception as e:
            print(f"Tool execution error: {e}")
            return {"error": f"Tool execution failed: {str(e)}"}
    
    async def get_product_recommendations_with_tools(
        self, 
        user_query: str,
        user_preferences: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Get product recommendations using Claude + MCP tools
        This will be called to get structured product data for the API response
        """
        try:
            # Determine what type of products to get based on query
            query_lower = user_query.lower()
            
            if any(word in query_lower for word in ["sleep", "relax", "tired", "rest", "bedtime"]):
                products = await mcp_client.get_sleep_products()
            elif any(word in query_lower for word in ["energy", "creative", "focus", "work", "study"]):
                products = await mcp_client.get_energy_products()
            else:
                products = await mcp_client.get_products()
            
            # Parse and return structured product data
            recommendations = []
            for product in products[:5]:  # Top 5
                # Parse WooCommerce product data
                meta_data = {item['key']: item['value'] for item in product.get('meta_data', [])}
                
                # Extract effects
                effects = []
                if 'effects' in meta_data and isinstance(meta_data['effects'], dict):
                    effects = [k.replace('effect_', '') for k, v in meta_data['effects'].items() if v == "true"]
                
                # Extract flavors
                flavors = []
                if 'flavours' in meta_data and isinstance(meta_data['flavours'], dict):
                    flavors = [k.replace('flavour_', '').replace('-', ' ') for k, v in meta_data['flavours'].items() if v == "true"]
                
                recommendation = {
                    "id": str(product.get('id', '')),
                    "name": product.get('name', ''),
                    "type": meta_data.get('flower-type', 'hybrid').lower(),
                    "price": float(product.get('price', 0)) if product.get('price') else 0,
                    "thc_percentage": float(meta_data.get('thc', 0)) if meta_data.get('thc') else 0,
                    "effects": effects,
                    "flavors": flavors,
                    "description": product.get('short_description', '').replace('<p>', '').replace('</p>', '').strip(),
                    "stock_quantity": product.get('stock_quantity', 0),
                    "image": product['images'][0]['src'] if product.get('images') else None,
                    "url": product.get('permalink', '')
                }
                recommendations.append(recommendation)
            
            return recommendations
            
        except Exception as e:
            print(f"Error getting MCP recommendations: {e}")
            return []


# Global instance
claude_mcp_service = ClaudeMCPService()
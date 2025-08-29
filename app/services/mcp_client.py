import json
import asyncio
from typing import Dict, Any, List, Optional
from app.config import settings


class MCPClient:
    def __init__(self):
        self.mcp_process = None
        
    async def start_mcp_server(self):
        """Start the WooCommerce MCP server process"""
        try:
            env = {
                "WORDPRESS_SITE_URL": settings.yourbud_base_url,  # MCP server expects this name
                "WOOCOMMERCE_URL": settings.yourbud_base_url,
                "WOOCOMMERCE_CONSUMER_KEY": settings.woocommerce_consumer_key,
                "WOOCOMMERCE_CONSUMER_SECRET": settings.woocommerce_consumer_secret
            }
            
            self.mcp_process = await asyncio.create_subprocess_exec(
                "node", "./mcp-server/build/index.js",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env
            )
            
            print("MCP server started successfully")
            return True
            
        except Exception as e:
            print(f"Failed to start MCP server: {e}")
            return False
    
    async def stop_mcp_server(self):
        """Stop the MCP server"""
        if self.mcp_process:
            self.mcp_process.terminate()
            await self.mcp_process.wait()
            print("MCP server stopped")
    
    async def call_tool(self, method: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Call a WooCommerce MCP tool"""
        if not self.mcp_process:
            await self.start_mcp_server()
        
        # Create JSON-RPC request
        request = {
            "jsonrpc": "2.0",
            "id": "1",
            "method": method,
            "params": params or {}
        }
        
        try:
            # Send request to MCP server
            request_json = json.dumps(request) + "\n"
            self.mcp_process.stdin.write(request_json.encode())
            await self.mcp_process.stdin.drain()
            
            # Read response with larger buffer for big JSON responses
            response_data = ""
            while True:
                line = await self.mcp_process.stdout.readline()
                if not line:
                    break
                line_str = line.decode().strip()
                if line_str:
                    response_data = line_str
                    break
            
            if not response_data:
                raise Exception("No response from MCP server")
            
            response_data = json.loads(response_data)
            
            if "error" in response_data:
                raise Exception(f"MCP Error: {response_data['error']['message']}")
            
            return response_data.get("result", {})
            
        except Exception as e:
            print(f"MCP tool call failed: {e}")
            raise
    
    async def get_products(self, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Get products via MCP"""
        params = {
            "perPage": 20,
            "filters": filters or {}
        }
        
        result = await self.call_tool("get_products", params)
        return result if isinstance(result, list) else []
    
    async def get_product(self, product_id: str) -> Dict[str, Any]:
        """Get a specific product via MCP"""
        params = {"productId": product_id}
        return await self.call_tool("get_product", params)
    
    async def search_products_by_meta(self, meta_key: str, meta_value: str) -> List[Dict[str, Any]]:
        """Search products by meta data"""
        # WooCommerce doesn't have direct meta search, so we'll get all products and filter
        products = await self.get_products()
        
        matching_products = []
        for product in products:
            meta_data = product.get("meta_data", [])
            for meta in meta_data:
                if meta.get("key") == meta_key and str(meta.get("value", "")).lower() == str(meta_value).lower():
                    matching_products.append(product)
                    break
        
        return matching_products
    
    async def get_sleep_products(self) -> List[Dict[str, Any]]:
        """Get products good for sleep using MCP"""
        try:
            # Get all products first
            all_products = await self.get_products({"per_page": 50})
            
            sleep_products = []
            for product in all_products:
                meta_data = {item['key']: item['value'] for item in product.get('meta_data', [])}
                
                # Check if it's indica-dominant (good for sleep)
                indica_dom = meta_data.get('indica_dominance', 0)
                if isinstance(indica_dom, str):
                    try:
                        indica_dom = int(indica_dom)
                    except:
                        indica_dom = 0
                
                # Check for sleep-related effects
                effects = meta_data.get('effects', {})
                if isinstance(effects, dict):
                    has_sleep_effects = any(
                        effects.get(f"effect_{effect}", "false") == "true"
                        for effect in ["relaxed", "sleepy", "euphoric"]
                    )
                    
                    # Include if indica-dominant OR has sleep effects
                    if indica_dom >= 60 or has_sleep_effects:
                        sleep_products.append(product)
            
            return sleep_products[:5]  # Top 5
            
        except Exception as e:
            print(f"Error getting sleep products via MCP: {e}")
            return []
    
    async def get_energy_products(self) -> List[Dict[str, Any]]:
        """Get products good for energy/creativity using MCP"""
        try:
            all_products = await self.get_products({"per_page": 50})
            
            energy_products = []
            for product in all_products:
                meta_data = {item['key']: item['value'] for item in product.get('meta_data', [])}
                
                # Check if it's sativa-dominant (good for energy)
                sativa_dom = meta_data.get('sativa_dominance', 0)
                if isinstance(sativa_dom, str):
                    try:
                        sativa_dom = int(sativa_dom)
                    except:
                        sativa_dom = 0
                
                # Check for energy-related effects
                effects = meta_data.get('effects', {})
                if isinstance(effects, dict):
                    has_energy_effects = any(
                        effects.get(f"effect_{effect}", "false") == "true"
                        for effect in ["energetic", "creative", "uplifted", "focused"]
                    )
                    
                    if sativa_dom >= 60 or has_energy_effects:
                        energy_products.append(product)
            
            return energy_products[:5]
            
        except Exception as e:
            print(f"Error getting energy products via MCP: {e}")
            return []


# Global MCP client instance
mcp_client = MCPClient()
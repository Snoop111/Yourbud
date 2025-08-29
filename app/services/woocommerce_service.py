import httpx
import json
from typing import List, Dict, Any, Optional
from app.config import settings


class WooCommerceService:
    def __init__(self):
        self.base_url = f"{settings.yourbud_base_url}/wp-json/wc/v3"
        self.auth = (settings.woocommerce_consumer_key, settings.woocommerce_consumer_secret)
    
    async def get_products(
        self, 
        category: Optional[str] = None,
        per_page: int = 20,
        status: str = "publish"
    ) -> List[Dict[str, Any]]:
        """Get products from WooCommerce"""
        try:
            params = {
                "per_page": per_page,
                "status": status
            }
            
            if category:
                params["category"] = category
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/products",
                    auth=self.auth,
                    params=params
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    print(f"WooCommerce API error: {response.status_code}")
                    return []
        except Exception as e:
            print(f"WooCommerce connection error: {e}")
            return []
    
    def parse_product_data(self, wc_product: Dict) -> Dict[str, Any]:
        """Convert WooCommerce product to standardized format"""
        meta_data = {item['key']: item['value'] for item in wc_product.get('meta_data', [])}
        
        # Extract effects from meta_data
        effects = []
        if 'effects' in meta_data and isinstance(meta_data['effects'], dict):
            effects = [k.replace('effect_', '') for k, v in meta_data['effects'].items() if v == "true"]
        
        # Extract flavors from meta_data  
        flavors = []
        if 'flavours' in meta_data and isinstance(meta_data['flavours'], dict):
            flavors = [k.replace('flavour_', '').replace('-', ' ') for k, v in meta_data['flavours'].items() if v == "true"]
        
        # Determine strain type
        strain_type = meta_data.get('flower-type', 'hybrid').lower()
        
        # Extract THC percentage
        thc_percentage = meta_data.get('thc', 0)
        if isinstance(thc_percentage, str):
            try:
                thc_percentage = float(thc_percentage)
            except:
                thc_percentage = 0
        
        # Extract indica/sativa percentages
        sativa_dom = meta_data.get('sativa_dominance', 50)
        indica_dom = meta_data.get('indica_dominance', 50)
        
        # Ensure they are integers
        try:
            sativa_dom = int(sativa_dom) if sativa_dom else 50
            indica_dom = int(indica_dom) if indica_dom else 50
        except:
            sativa_dom = 50
            indica_dom = 50
        
        # Get price (handle variable products)
        price = 0
        try:
            price_str = wc_product.get('price', '0')
            if isinstance(price_str, str):
                price = float(price_str)
            else:
                price = float(price_str) if price_str else 0
        except:
            price = 60  # Default price
        
        return {
            "id": str(wc_product['id']),
            "name": wc_product['name'],
            "slug": wc_product['slug'],
            "type": strain_type,
            "price": price,
            "thc_percentage": thc_percentage,
            "sativa_dominance": sativa_dom,
            "indica_dominance": indica_dom,
            "effects": effects,
            "flavors": flavors,
            "description": wc_product.get('short_description', '').replace('<p>', '').replace('</p>', '').replace('<br />', ' ').strip(),
            "stock_quantity": wc_product.get('stock_quantity', 0),
            "sku": wc_product.get('sku', ''),
            "image": wc_product['images'][0]['src'] if wc_product.get('images') else None,
            "url": wc_product.get('permalink', ''),
            "categories": [cat['name'] for cat in wc_product.get('categories', [])],
            "in_stock": wc_product.get('stock_status') == 'instock'
        }
    
    async def search_products_by_effects(self, desired_effects: List[str]) -> List[Dict[str, Any]]:
        """Search for products that match desired effects"""
        products = await self.get_products()
        matching_products = []
        
        for product in products:
            parsed_product = self.parse_product_data(product)
            product_effects = [effect.lower() for effect in parsed_product['effects']]
            
            # Check if any desired effects match product effects
            if any(effect.lower() in product_effects for effect in desired_effects):
                # Calculate match score
                matches = sum(1 for effect in desired_effects if effect.lower() in product_effects)
                parsed_product['match_score'] = matches / len(desired_effects)
                matching_products.append(parsed_product)
        
        # Sort by match score descending
        matching_products.sort(key=lambda x: x['match_score'], reverse=True)
        return matching_products[:5]  # Top 5 matches
    
    async def get_sleep_strains(self) -> List[Dict[str, Any]]:
        """Get strains good for sleep"""
        sleep_effects = ["relaxed", "sleepy", "euphoric"]
        products = await self.search_products_by_effects(sleep_effects)
        
        # Filter for indica-dominant strains (better for sleep)
        sleep_strains = []
        for product in products:
            if product['indica_dominance'] >= 60:  # At least 60% indica
                sleep_strains.append(product)
        
        return sleep_strains
    
    async def get_energy_strains(self) -> List[Dict[str, Any]]:
        """Get strains good for energy/creativity"""
        energy_effects = ["energetic", "creative", "uplifted", "focused"]
        products = await self.search_products_by_effects(energy_effects)
        
        # Filter for sativa-dominant strains
        energy_strains = []
        for product in products:
            if product['sativa_dominance'] >= 60:  # At least 60% sativa
                energy_strains.append(product)
        
        return energy_strains


# Global instance
woocommerce_service = WooCommerceService()
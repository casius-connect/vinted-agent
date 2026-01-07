import os
import json
import time
from PIL import Image
import google.generativeai as genai
from googleapiclient.discovery import build

class AppraiserAgent:
    def __init__(self, gemini_key, search_key, search_cx):
        if not gemini_key:
            raise ValueError("Gemini API Key is missing.")
        if not search_key or not search_cx:
            raise ValueError("Search API Key or Engine ID is missing for Grounding.")
            
        genai.configure(api_key=gemini_key)
        self.model = genai.GenerativeModel('models/gemini-3-flash-preview')
        self.search_service = build("customsearch", "v1", developerKey=search_key)
        self.search_cx = search_cx

    def load_image(self, path):
        try:
            img = Image.open(path).convert('RGB')
            img.thumbnail((1024, 1024))
            return img
        except:
            return None

    def get_search_query(self, image):
        """Asks Gemini to generate a specific search query for the item."""
        prompt = """
        Analyze this clothing item. Write a single, specific Google Search query to find its market price.
        Include brand, type, color, and key features.
        Example output: "Zara blue distilled denim jacket small price vinted"
        Output ONLY the query text.
        """
        try:
            response = self.model.generate_content([prompt, image])
            return response.text.strip()
        except Exception as e:
            print(f"Query Gen Error: {e}")
            return "used clothing item price"

    def perform_search(self, query):
        """Executes Google Custom Search and returns snippets."""
        try:
            res = self.search_service.cse().list(
                q=query, 
                cx=self.search_cx, 
                num=3
            ).execute()
            
            results = []
            if 'items' in res:
                for item in res['items']:
                    title = item.get('title', 'No Title')
                    snippet = item.get('snippet', 'No Snippet')
                    link = item.get('link', '')
                    results.append(f"Title: {title}\nSnippet: {snippet}\nLink: {link}")
            return "\n---\n".join(results)
        except Exception as e:
            print(f"Search API Error: {e}")
            return "No market data available (Search API Error)."

    def generate_listing(self, images, search_context):
        """Generates the final Vinted listing JSON."""
        # Use first image for main analysis, but could use all
        main_img = self.load_image(images[0])
        
        prompt = f"""
        You are an expert Vinted seller. Create a listing for this item.
        
        MARKET DATA FOUND:
        {search_context}
        
        Based on the image and market data, generate a JSON object with:
        - title: Catchy, contains keywords (max 50 chars)
        - description: Friendly, mentions material/flaws, SEO optimized.
        - category_id: Best guess Vinted category ID (integer) or Name.
        - brand: Brand name.
        - price: Estimated selling price (number only) based on market data.
        - currency: "EUR" or "GBP" (assume GBP based on user).
        
        Output ONLY valid JSON.
        """
        
        try:
            response = self.model.generate_content([prompt, main_img], generation_config={"response_mime_type": "application/json"})
            return json.loads(response.text)
        except Exception as e:
            print(f"Listing Gen Error: {e}")
            return {
                "title": "Error Generating Listing",
                "description": "Manual review required.",
                "price": 0.00
            }

    def process_item_folder(self, folder_path, status_callback=None):
        """Process a single 'Item_X' folder."""
        images = [
            os.path.join(folder_path, f) 
            for f in os.listdir(folder_path) 
            if f.lower().endswith(('.png', '.jpg', '.jpeg', '.heic'))
        ]
        
        if not images:
            return "No images found."

        # 1. Get Query
        if status_callback: status_callback("🔍 Analyzing image for search query...")
        main_img = self.load_image(images[0])
        query = self.get_search_query(main_img)
        
        # 2. Search
        if status_callback: status_callback(f"🌐 Searching Google for: '{query}'...")
        search_results = self.perform_search(query)
        
        # 3. Generate
        if status_callback: status_callback("📝 Writing listing...")
        listing_data = self.generate_listing(images, search_results)
        
        # Add metadata
        listing_data['status'] = 'ready'
        listing_data['original_query'] = query
        
        # Save
        json_path = os.path.join(folder_path, "listing_details.json")
        with open(json_path, 'w') as f:
            json.dump(listing_data, f, indent=4)
            
        return listing_data['title']

    def run_batch(self, root_folder, status_callback=None):
        """Iterates all Item_X folders."""
        item_dirs = [
            d for d in os.listdir(root_folder) 
            if os.path.isdir(os.path.join(root_folder, d)) and d.startswith("Item_")
        ]
        
        count = 0
        for d in item_dirs:
            full_path = os.path.join(root_folder, d)
            # Skip if already done
            if os.path.exists(os.path.join(full_path, "listing_details.json")):
                continue
                
            if status_callback: status_callback(f"🏷️ Appraising {d}...")
            self.process_item_folder(full_path, status_callback)
            count += 1
            
        return count

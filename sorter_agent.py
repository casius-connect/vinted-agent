import os
import shutil
import time

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass 

from PIL import Image
import google.generativeai as genai

class SorterAgent:
    def __init__(self, api_key):
        if not api_key:
            raise ValueError("Gemini API Key is missing. Please set it in the sidebar.")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('models/gemini-3-flash-preview')

    def load_image(self, path):
        """Loads and resizes image for API efficiency."""
        try:
            img = Image.open(path)
            img = img.convert('RGB')
            img.thumbnail((1024, 1024))  # Resize to max 1024x1024
            return img
        except Exception as e:
            print(f"Error loading image {path}: {e}")
            return None

    def cluster_images_by_time(self, folder_path, threshold=120):
        """Groups images based on creation time difference < threshold seconds."""
        files = [
            os.path.join(folder_path, f) 
            for f in os.listdir(folder_path) 
            if f.lower().endswith(('.png', '.jpg', '.jpeg', '.heic', '.webp'))
        ]
        
        # Sort by creation time
        files.sort(key=os.path.getmtime)
        
        clusters = []
        if not files:
            return clusters

        current_cluster = [files[0]]
        
        for i in range(1, len(files)):
            prev_time = os.path.getmtime(files[i-1])
            curr_time = os.path.getmtime(files[i])
            
            if (curr_time - prev_time) <= threshold:
                current_cluster.append(files[i])
            else:
                clusters.append(current_cluster)
                current_cluster = [files[i]]
        
        if current_cluster:
            clusters.append(current_cluster)
            
        return clusters

    def verify_same_item(self, image_paths):
        """Asks Gemini if the first and last image in the group are the same item."""
        if len(image_paths) <= 1:
            return True # Single image is always "same item"

        # Check first and last image to cover the range
        img1 = self.load_image(image_paths[0])
        img2 = self.load_image(image_paths[-1])
        
        if not img1 or not img2:
            return False

        prompt = """
        Look at these two images. Do they appear to be of the SAME clothing item (just different angles/details)? 
        Answer exclusively with 'YES' or 'NO'.
        """
        
        try:
            response = self.model.generate_content([prompt, img1, img2])
            text = response.text.strip().upper()
            return "YES" in text
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return False # Conservative fallback

    def run(self, folder_path, status_callback=None):
        """
        Main execution flow:
        1. Cluster images.
        2. Verify clusters.
        3. Move files.
        """
        if status_callback: status_callback("📂 Scanning and clustering images...")
        
        clusters = self.cluster_images_by_time(folder_path)
        
        item_count = 0
        manual_review_count = 0
        
        # Create Manual Review folder if needed
        manual_dir = os.path.join(folder_path, "Manual_Review")
        if not os.path.exists(manual_dir):
            os.makedirs(manual_dir)

        total_clusters = len(clusters)
        
        for i, cluster in enumerate(clusters):
            if status_callback: status_callback(f"🕵️‍♀️ Verifying Group {i+1}/{total_clusters} ({len(cluster)} images)...")
            
            is_same = self.verify_same_item(cluster)
            
            if is_same:
                item_count += 1
                item_dir_name = f"Item_{item_count}"
                target_dir = os.path.join(folder_path, item_dir_name)
            else:
                manual_review_count += 1
                # If failed, move to Manual_Review/Group_X to keep them together but flagged
                target_dir = os.path.join(manual_dir, f"Group_{manual_review_count}")

            if not os.path.exists(target_dir):
                os.makedirs(target_dir)

            for file_path in cluster:
                file_name = os.path.basename(file_path)
                shutil.move(file_path, os.path.join(target_dir, file_name))
                
        return item_count, manual_review_count

import os
import json
import pandas as pd
from datetime import datetime, timedelta

class StrategistAgent:
    def __init__(self, root_folder):
        self.root = root_folder

    def get_inventory(self):
        """Scans folders for valid listing.json files."""
        items = []
        
        if not os.path.exists(self.root):
            return pd.DataFrame()
            
        for d in os.listdir(self.root):
            if d.startswith("Item_"):
                json_path = os.path.join(self.root, d, "listing_details.json")
                if os.path.exists(json_path):
                    try:
                        with open(json_path, 'r') as f:
                            data = json.load(f)
                            # Only grab items that aren't already scheduled
                            if data.get('status') != 'scheduled':
                                items.append({
                                    "folder": d,
                                    "title": data.get("title", "Unknown"),
                                    "price": data.get("price", "0.00"),
                                    "status": data.get("status", "ready"),
                                    "path": json_path,
                                    "description": data.get("description", "")
                                })
                    except:
                        continue
                        
        return pd.DataFrame(items)

    def calculate_schedule(self, df, start_date=None, items_per_day=3):
        """Adds a 'scheduled_time' column to the DataFrame."""
        if df.empty:
            return df
            
        if not start_date:
            # Start tomorrow
            start_date = datetime.now() + timedelta(days=1)
            
        # Time set to 7:00 PM (19:00)
        current_date = start_date.replace(hour=19, minute=0, second=0, microsecond=0)
        
        schedule = []
        count = 0
        
        for index, row in df.iterrows():
            schedule.append(current_date)
            count += 1
            if count >= items_per_day:
                count = 0
                current_date += timedelta(days=1)
                
        df['scheduled_time'] = schedule
        return df

    def mark_scheduled(self, df):
        """Updates the JSON files to status='scheduled'."""
        for index, row in df.iterrows():
            try:
                with open(row['path'], 'r') as f:
                    data = json.load(f)
                
                data['status'] = 'scheduled'
                data['scheduled_time'] = row['scheduled_time'].isoformat()
                
                with open(row['path'], 'w') as f:
                    json.dump(data, f, indent=4)
            except Exception as e:
                print(f"Error updating status for {row['folder']}: {e}")

import streamlit as st
import os
from dotenv import load_dotenv
from sorter_agent import SorterAgent
from appraiser_agent import AppraiserAgent
from strategist_agent import StrategistAgent
from calendar_agent import CalendarAgent

# Load environment variables
load_dotenv()

st.set_page_config(
    page_title="VintedAI Automation",
    page_icon="👕",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- SIDEBAR CONFIGURATION ---
st.sidebar.title("Configuration")

with st.sidebar.expander("🔑 API Keys", expanded=True):
    # Gemini API Key
    gemini_key = st.text_input(
        "Gemini API Key", 
        value=os.getenv("GEMINI_API_KEY", ""), 
        type="password",
        help="Get this from Google AI Studio"
    )
    
    # Custom Search
    search_api_key = st.text_input(
        "Search API Key", 
        value=os.getenv("SEARCH_API_KEY", ""), 
        type="password",
        help="Google Custom Search JSON API Key"
    )
    search_engine_id = st.text_input(
        "Search Engine ID (CX)", 
        value=os.getenv("SEARCH_ENGINE_ID", ""),
        help="Your Programmable Search Engine ID"
    )

    # Calendar Config
    cal_creds_path = st.text_input(
        "Client Secret Path",
        value=os.getenv("GOOGLE_CLIENT_SECRET_PATH", "credentials.json"),
        help="Path to your downloaded OAuth 2.0 Client file"
    )

    if st.button("Save to Session"):
        os.environ["GEMINI_API_KEY"] = gemini_key
        os.environ["SEARCH_API_KEY"] = search_api_key
        os.environ["SEARCH_ENGINE_ID"] = search_engine_id
        os.environ["GOOGLE_CLIENT_SECRET_PATH"] = cal_creds_path
        st.sidebar.success("Keys loaded into session!")

# --- MAIN UI ---
st.title("👕 VintedAI Automation Suite")
st.markdown("*> Organize photos, Generate listings, Schedule sales.*")

# Image Source
st.subheader("1. Setup")

# Initialize session state for path
if "raw_images_path" not in st.session_state:
    st.session_state.raw_images_path = ""

col1, col2 = st.columns([0.85, 0.15])


with col2:
    st.write("") # Spacer
    st.write("") # Spacer
    if st.button("📂 Browse"):
        import platform
        
        try:
            folder_path = None
            system_os = platform.system()
            
            if system_os == "Darwin":
                # macOS native folder picker via AppleScript
                import subprocess
                cmd = """
                tell application "System Events"
                    activate
                    set p to POSIX path of (choose folder with prompt "Select the Raw Images Folder")
                    return p
                end tell
                """
                result = subprocess.run(
                    ["osascript", "-e", cmd],
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    folder_path = result.stdout.strip()
                    
            elif system_os == "Windows":
                # Windows folder picker via PowerShell (subprocess to avoid threading issues with Tkinter)
                import subprocess
                cmd = """
                [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
                Add-Type -AssemblyName System.Windows.Forms
                $f = New-Object System.Windows.Forms.FolderBrowserDialog
                $f.Description = 'Select the Raw Images Folder'
                $f.ShowNewFolderButton = $true
                if ($f.ShowDialog() -eq 'OK') {
                    Write-Output $f.SelectedPath
                }
                """
                # We use powershell.exe specifically
                result = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", cmd],
                    capture_output=True,
                    text=True,
                    encoding='utf-8',
                    creationflags=subprocess.CREATE_NO_WINDOW # Keep it clean
                )
                
                if result.returncode == 0:
                    path = result.stdout.strip()
                    if path:
                        folder_path = path

            else:
                st.error(f"File picker not implemented for {system_os}. Please enter path manually.")
            
            # Common handling
            if folder_path:
                st.session_state.raw_images_path = folder_path
                st.session_state.raw_images_path_input = folder_path  # Update the widget state directly
                st.rerun()
                
        except Exception as e:
            st.error(f"Cannot open dialog: {e}")

with col1:
    raw_images_path = st.text_input(
        "📂 Drag & Drop your Raw Images Folder Path here:",
        key="raw_images_path_input",  # separate key to avoid conflicts
        value=st.session_state.raw_images_path,
        placeholder="/Users/me/Downloads/clothing_photos_dump"
    )

# Sync: If user typed manually, update state
if raw_images_path != st.session_state.raw_images_path:
    st.session_state.raw_images_path = raw_images_path

# Use the state variable for logic
raw_images_path = st.session_state.raw_images_path

if raw_images_path and os.path.isdir(raw_images_path):
    file_count = len([f for f in os.listdir(raw_images_path) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.heic'))])
    st.info(f"Found {file_count} images in directory.")
elif raw_images_path:
    st.error("Directory not found. Please check the path.")

# Application Tabs
st.write("---")
tab_sort, tab_appraise, tab_schedule = st.tabs(["🔍 1. The Sorter", "🏷️ 2. The Appraiser", "📅 3. The Strategist"])

# --- TAB 1: SORTER ---
with tab_sort:
    st.header("Agent 1: The Sorter")
    st.markdown("""
    **Logic:**
    1. Scan folder for images.
    2. Group by creation time (clumps < 120s).
    3. **Verify:** Ask Gemini "Are these the same item?".
    """)
    
    if st.button("Start Sorting", type="primary", disabled=not (raw_images_path and os.path.exists(raw_images_path))):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            st.error("⚠️ Please enter your Gemini API Key in the sidebar first.")
        else:
            status_container = st.empty()
            
            def update_status(msg):
                status_container.info(msg)
                
            try:
                agent = SorterAgent(api_key)
                items, reviews = agent.run(raw_images_path, status_callback=update_status)
                st.success(f"✅ Sorting Complete! Created {items} item folders and {reviews} manual review groups.")
                st.balloons()
            except Exception as e:
                st.error(f"❌ Error during sorting: {str(e)}")

# --- TAB 2: APPRAISER ---
with tab_appraise:
    st.header("Agent 2: The Appraiser")
    st.markdown("""
    **Logic:**
    1. Read 'Item_X' folders.
    2. **Grounding:** Google Search for price matches.
    3. **Generate:** Title, Description (SEO), Pricing.
    """)
    if st.button("Start Appraising", type="primary", disabled=not (raw_images_path and os.path.exists(raw_images_path))):
        gemini_key = os.getenv("GEMINI_API_KEY")
        search_key = os.getenv("SEARCH_API_KEY")
        search_cx = os.getenv("SEARCH_ENGINE_ID")
        
        if not gemini_key or not search_key or not search_cx:
            st.error("⚠️ Please fill in ALL API Keys (Gemini + Search) in the sidebar.")
        else:
            status_container = st.empty()
            def update_status_appraise(msg):
                status_container.info(msg)
                
            try:
                agent = AppraiserAgent(gemini_key, search_key, search_cx)
                count = agent.run_batch(raw_images_path, status_callback=update_status_appraise)
                if count == 0:
                    st.warning("No new items found to appraise. Check if 'Item_X' folders exist or if they are already appraised.")
                else:
                    st.success(f"✅ Appraised {count} items! 'listing_details.json' files created.")
                    st.balloons()
            except Exception as e:
                st.error(f"❌ Error during appraisal: {str(e)}")

# --- TAB 3: STRATEGIST ---
with tab_schedule:
    st.header("Agent 3: The Strategist")
    st.markdown("""
    **Logic:**
    1. Calculate inventory.
    2. Schedule 3 items/day @ 7:00 PM.
    3. Sync to Google Calendar.
    """)
    
    if not (raw_images_path and os.path.isdir(raw_images_path)):
         st.warning("⚠️ Please select a valid Raw Images Folder first.")
    else:
        st.subheader("Inventory & Schedule Preview")
        
        # Initialize Strategist
        strategist = StrategistAgent(raw_images_path)
        inventory_df = strategist.get_inventory()
        
        if inventory_df.empty:
            st.info("No 'ready' items found. Please Sort and Appraise items first.")
        else:
            # Calculate Schedule
            schedule_df = strategist.calculate_schedule(inventory_df)
            
            st.write(f"Found {len(schedule_df)} items ready to schedule.")
            st.dataframe(schedule_df[['title', 'price', 'scheduled_time', 'folder']])
            
            # Action Button
            creds_path = os.getenv("GOOGLE_CLIENT_SECRET_PATH")
            
            if st.button("🚀 Sync to Google Calendar"):
                if not creds_path or not os.path.exists(creds_path):
                    st.error(f"❌ Client Secret JSON not found at: {creds_path}. Check sidebar config.")
                else:
                    st.write("🔄 Authenticating with Google Calendar...")
                    cal_agent = CalendarAgent(creds_path)
                    
                    if cal_agent.authenticate():
                        st.success("✅ Authenticated!")
                        
                        progress_bar = st.progress(0)
                        success_count = 0
                        
                        for index, row in schedule_df.iterrows():
                            # Create Event
                            desc = f"Vinted Listing: {row['title']}\nPrice: {row['price']}\nFolder: {row['folder']}\n\n{row['description']}"
                            res = cal_agent.create_event(
                                summary=f"POST VINTED: {row['title']}", 
                                description=desc, 
                                start_time_dt=row['scheduled_time']
                            )
                            if res:
                                success_count += 1
                            progress_bar.progress((index + 1) / len(schedule_df))
                        
                        # Mark as scheduled
                        strategist.mark_scheduled(schedule_df)
                        
                        st.success(f"🎉 Successfully scheduled {success_count} items on Google Calendar!")
                        st.balloons()
                    else:
                        st.error("❌ Authentication failed.")


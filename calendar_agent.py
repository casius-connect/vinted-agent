import os
import pickle
import datetime
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/calendar']

class CalendarAgent:
    def __init__(self, credentials_path):
        self.creds_path = credentials_path
        self.creds = None
        self.service = None

    def authenticate(self):
        """Authenticates with Google Calendar via OAuth2."""
        token_path = 'token.pickle'
        
        # Load existing token
        if os.path.exists(token_path):
            with open(token_path, 'rb') as token:
                self.creds = pickle.load(token)
                
        # Refresh or Create new token
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                if not os.path.exists(self.creds_path):
                    raise FileNotFoundError(f"Credentials file not found at: {self.creds_path}")
                    
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.creds_path, SCOPES)
                self.creds = flow.run_local_server(port=0)
                
            # Save token
            with open(token_path, 'wb') as token:
                pickle.dump(self.creds, token)
        
        self.service = build('calendar', 'v3', credentials=self.creds)
        return True

    def create_event(self, summary, description, start_time_dt, duration_minutes=30):
        """Creates a calendar event."""
        if not self.service:
            self.authenticate()
            
        end_time_dt = start_time_dt + datetime.timedelta(minutes=duration_minutes)
        
        event = {
            'summary': summary,
            'description': description,
            'start': {
                'dateTime': start_time_dt.isoformat(),
                'timeZone': 'Europe/London', # Assuming User's TZ based on previous interactions, or default to system
            },
            'end': {
                'dateTime': end_time_dt.isoformat(),
                'timeZone': 'Europe/London',
            },
        }
        
        try:
            event = self.service.events().insert(calendarId='primary', body=event).execute()
            print(f"Event created: {event.get('htmlLink')}")
            return True
        except Exception as e:
            print(f"Error creating event: {e}")
            return False

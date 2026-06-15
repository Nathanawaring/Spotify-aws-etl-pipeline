### for user specifc data and using spotipy
import os
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from dotenv import load_dotenv

# Load variables from .env file
load_dotenv()

scope = "user-library-read user-top-read user-read-recently-played"

# 2. Initialize the OAuth manager
sp_oauth = SpotifyOAuth(
    client_id=os.environ.get("SPOTIPY_CLIENT_ID"),
    client_secret=os.environ.get("SPOTIPY_CLIENT_SECRET"),
    redirect_uri="http://127.0.0.1:8080/callback",
    scope=scope,
    open_browser=True
)

# 3. This line checks for an existing token, or forces the browser popup if it doesn't find one
print("Opening browser to authorize your account...")
token_info = sp_oauth.get_access_token(as_dict=False)

print("\nSuccess! Your authorization cache has been generated.")
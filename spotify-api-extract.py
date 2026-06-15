import json
import os
import boto3
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from datetime import datetime

s3 = boto3.client("s3")
ssm = boto3.client("ssm")

def lambda_handler(event, context):
    client_id = os.environ["client_id"]
    client_secret = os.environ["client_secret"]
    redirect_uri = os.environ["redirect_uri"]

    print("Fetching active user cache from SSM...")
    parameter = ssm.get_parameter(Name="/spotify/user_cache", WithDecryption=True)
    cache_content = parameter["Parameter"]["Value"]
    
    cache_path = "/tmp/.cache"
    with open(cache_path, "w") as f:
        f.write(cache_content)

    scope = "user-library-read user-top-read user-read-recently-played"
    auth_manager = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        scope=scope,
        cache_path=cache_path,
        open_browser=False
    )
    sp = spotipy.Spotify(auth_manager=auth_manager)
    
    print("Extracting datasets from Spotify...")
    raw_top_artists = sp.current_user_top_artists(limit=15, time_range='medium_term')
    raw_top_tracks = sp.current_user_top_tracks(limit=15, time_range='medium_term')
    recently_played_tracks = sp.current_user_recently_played(limit=15)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    bucket_name = "your-spotify-raw-data"
    
    payloads = {
        "top_artists": raw_top_artists,
        "top_tracks": raw_top_tracks,
        "recently_played": recently_played_tracks
    }
    
    for dataset_name, data in payloads.items():
        filename = f"{dataset_name}_{timestamp}.json"
        s3_key = f"raw_data/to_processed/{dataset_name}/{filename}"
        
        print(f"Uploading {filename} to S3...")
        s3.put_object(
            Bucket=bucket_name,
            Key=s3_key,
            Body=json.dumps(data)
        )
        
    with open(cache_path, "r") as f:
        updated_cache = f.read()
    if updated_cache != cache_content:
        print("Token refreshed during execution. Updating SSM Parameter store...")
        ssm.put_parameter(
            Name="/spotify/user_cache",
            Value=updated_cache,
            Type="SecureString",
            Overwrite=True
        )

    return {
        "statusCode": 200,
        "body": json.dumps("Multi-dataset extraction and S3 partitioning complete!")
    }
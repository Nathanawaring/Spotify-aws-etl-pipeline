import json
import os
import boto3
import pandas as pd
from datetime import datetime
from io import StringIO

def top_artists(raw_top_artists):
    artists_list = []
    for row in raw_top_artists['items']:
        artist_id = row['id']
        artist_name = row['name']
        artist_picture = row['images'][0]['url'] if row['images'] else None
        artist_info = {
            'artist_id' : artist_id,
            'artist_name' : artist_name,
            'artist_picture' : artist_picture
        }
        artists_list.append(artist_info)
    return artists_list

def top_tracks(raw_top_tracks):
    top_tracks_list = []
    for row in raw_top_tracks['items']:
        song_id = row['id']
        song = row['name']
        duration = row['duration_ms']
        album = row['album']
        track_artists = row['artists']
        
        song_info = {
            'song_id': song_id,
            'song_name': song,
            'duration_ms': duration,
            'album_name': album['name'],
            'artist_name': track_artists[0]['name']
        }
        top_tracks_list.append(song_info)
    return top_tracks_list

def recently_played(recently_played_tracks):
    recently_played_list = []
    for row in recently_played_tracks['items']:
        played_at = row['played_at']
        song_id = row['track']['id']
        song = row['track']['name']
        duration = row['track']['duration_ms']
        album_name = row['track']['album']['name']
        artist_name = row['track']['artists'][0]['name']
        
        recently_played_info = {
            'played_at': played_at,
            'song_id': song_id,
            'song_name': song,
            'duration_ms': duration,
            'album_name': album_name,
            'artist_name': artist_name
        }
        recently_played_list.append(recently_played_info)
    return recently_played_list

def lambda_handler(event, context):
    s3 = boto3.client("s3")
    Bucket = "your-spotify-raw-data"
    Key = "raw_data/to_processed/"

    # List all files waiting to be processed
    response = s3.list_objects(Bucket=Bucket, Prefix=Key)
    
    # Safety check in case the folder is completely empty
    if 'Contents' not in response:
        return {
            "statusCode": 200,
            "body": json.dumps("No files found to process.")
        }
        
    spotify_files = [file['Key'] for file in response['Contents'] if file['Key'].endswith('.json')]

    for file_key in spotify_files:
        # Read raw JSON from S3
        response = s3.get_object(Bucket=Bucket, Key=file_key)
        content = response['Body'].read().decode('utf-8')
        data = json.loads(content)

        # Route data to the correct parser based on S3 sub-folder path
        if "to_processed/top_artists/" in file_key:
            artists_list = top_artists(data)
            df = pd.DataFrame.from_dict(artists_list)
            name = "top_artists"

        elif "to_processed/top_tracks/" in file_key:
            top_songs = top_tracks(data)
            df = pd.DataFrame.from_dict(top_songs)
            name = "top_tracks"

        elif "to_processed/recently_played/" in file_key:
            recently_played_songs = recently_played(data)
            df = pd.DataFrame.from_dict(recently_played_songs)
            df['played_at'] = pd.to_datetime(df['played_at'])
            name = "recently_played_songs"
            
        else:
            # Skip any file that doesn't match our folder layout
            continue 

        # Generate a distinct timestamp for the output file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Write transformed data to RAM buffer as a CSV string
        buffer = StringIO()
        df.to_csv(buffer, index=False)
        
        # Upload clean CSV to the target transformed S3 bucket
        s3.put_object(
            Bucket="your-spotify-transformed-data",
            Key=f"{name}/{name}_transformed_{timestamp}.csv",
            Body=buffer.getvalue()
        )

        # Move the raw file to 'processed' folder (maintaining the same sub-folder structure)
        copy_source = {'Bucket': Bucket, 'Key': file_key}
        s3.copy_object(
            Bucket=Bucket, 
            Key=file_key.replace("to_processed", "processed"), 
            CopySource=copy_source
        )
        s3.delete_object(Bucket=Bucket, Key=file_key)

    return {
        "statusCode": 200,
        "body": json.dumps("Transform and file routing complete!")
    }
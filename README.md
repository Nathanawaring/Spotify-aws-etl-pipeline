# Serverless Spotify ETL Data Pipeline

A serverless, event-driven data pipeline that automates the daily extraction, transformation, and loading (ETL) of Spotify user listening history and top tracks into an analytics data lake. Built completely on AWS, the architecture is cost-optimized, utilizing managed services that scale seamlessly.

## System Architecture

![Spotify ETL Pipeline Architecture](architecture.png)

The pipeline utilizes an event-driven architecture to minimize compute costs. Resources are only spun up when data is actively being processed, ensuring a highly cost-effective data infrastructure.

---

## Technology Stack

| Phase | Technology | Purpose |
| :--- | :--- | :--- |
| **Orchestration** | Amazon EventBridge / CloudWatch | Handles cron scheduling to trigger the pipeline daily |
| **Compute** | AWS Lambda (Python 3.12) | Executes serverless scripts for API extraction and data transformation |
| **Storage** | Amazon S3 | Serves as both the raw landing zone (JSON) and curated data lake (CSV) |
| **Cataloging** | AWS Glue Crawler | Automatically infers schemas and updates the AWS Glue Data Catalog |
| **Analytics** | Amazon Athena | Enables serverless, ad-hoc SQL queries directly on top of S3 data |

---

## Data Pipeline Flow

1. **Extract:** An Amazon EventBridge cron job triggers the extraction AWS Lambda daily. The function authenticates with the Spotify API via the `spotipy` library, extracts user library and recently played data, and uploads the raw, nested JSON payloads directly to `s3://spotify-raw-landing-zone/`.
2. **Transform:** An S3 `ObjectCreated` event automatically invokes the transformation AWS Lambda. This function flattens the multi-layered JSON structure, extracts relevant operational features (e.g., track name, artist, explicit flags, timestamps), converts the structured data into a Pandas DataFrame, and writes a clean CSV back to `s3://spotify-curated-data-lake/`.
3. **Load & Query:** An AWS Glue Crawler triggers to parse the newly added CSV partition, updating the metadata schema inside the Glue Data Catalog. Data is immediately made available for downstream analytical workloads via Amazon Athena using standard SQL.

---

## Local Development & Configuration

To test or run the core pipeline extraction scripts locally, follow these setup steps:

### Prerequisites
* Python 3.12+
* A Spotify Developer Account (to obtain API credentials)

### 1. Environment Configuration
Create a `.env` file in the root directory of the project to store your Spotify application credentials safely. Do not commit this file to GitHub.

```text
SPOTIPY_CLIENT_ID="your_spotify_client_id_here"
SPOTIPY_CLIENT_SECRET="your_spotify_client_secret_here"
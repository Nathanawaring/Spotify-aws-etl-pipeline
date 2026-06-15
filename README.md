# Serverless Spotify ETL Data Pipeline

A serverless, event-driven data pipeline that automates the extraction, transformation, and loading (ETL) of a user's Spotify listening profile—specifically capturing **Top Artists**, **Top Tracks**, and **Most Recently Played Tracks**—into an analytics data lake. Built completely on AWS, the architecture is cost-optimized, utilizing managed services that scale seamlessly.

## System Architecture

![Spotify ETL Pipeline Architecture](SpotifyPipelineDiagram.png)

The pipeline utilizes an event-driven architecture to minimize compute costs. Resources are only spun up when data is actively being processed, ensuring a highly cost-effective data infrastructure.

---

## Technology Stack

| Phase | Technology | Purpose |
| :--- | :--- | :--- |
| **Orchestration** | Amazon EventBridge / CloudWatch | Handles cron scheduling to trigger the pipeline |
| **Compute** | AWS Lambda (Python 3.12) | Executes serverless scripts for API extraction and data transformation |
| **Storage** | Amazon S3 | Serves as both the raw landing zone (JSON) and curated data lake (CSV) |
| **Cataloging** | AWS Glue Data Catalog | Establishes fixed metadata schemas for the decoupled storage layer |
| **Analytics** | Amazon Athena | Enables serverless, ad-hoc SQL queries directly on top of S3 data |

---

## Data Pipeline Flow

1. **Extract:** An Amazon EventBridge cron job triggers the extraction AWS Lambda. The function authenticates with the Spotify API, extracts the user's top artists, top tracks, and recently played data, and uploads the raw, nested JSON payloads directly to `s3://spotify-raw-landing-zone/`.
2. **Transform:** An S3 `ObjectCreated` event automatically invokes the transformation AWS Lambda. This function flattens the multi-layered JSON structures, extracts relevant operational features (e.g., track name, artist names, popularity, explicit flags, album data, and precision timestamps), converts the structured data into Pandas DataFrames, and writes clean CSV files back to `s3://spotify-curated-data-lake/`.
3. **Load & Query:** An AWS Glue Data Catalog maintains the schema definitions for the data lake. Because the schema is structurally consistent, the metadata catalog is established upfront, allowing Amazon Athena to instantly expose the newly transformed CSV datasets for downstream analytical workloads using standard SQL without the overhead of repetitive crawler runs.

---

## Configuration & Deployment Notes

### 1. Hybrid OAuth2 Authentication Flow
To allow the extraction script to run headlessly in the cloud at midnight without manual human intervention, a hybrid authentication approach is used:
* **Initial Setup (Local):** A local script is executed a single time to initialize the `AuthorizationCodeHandler`. This triggers a one-time browser popup prompting the user to grant permissions to the developer application. 
* **Cloud Execution (Headless):** Upon successful authorization, Spotify issues a long-lived `REFRESH_TOKEN`. This token is captured and migrated to the cloud environment, allowing AWS Lambda to bypass the browser authentication step permanently and silently request fresh short-lived access tokens programmatically.

### 2. Eliminating Local Token Cache in AWS Lambda
By default, the `spotipy` library attempts to read and write a hidden local cache file (`.spotipy-cache`) to disk to manage access tokens. Because AWS Lambda operates on a read-only ephemeral file system (outside of `/tmp`), this default behavior fails in flight. 
* **The Solution:** The extraction Lambda is explicitly configured to pass the static `refresh_token`, `client_id`, and `client_secret` directly into the authentication manager at runtime, pulling them securely from **AWS Lambda Environment Variables**. This completely bypasses file-system caching, maintaining a pure, stateless execution model.

### 3. AWS Lambda Layers for Dependencies
Rather than bloating the deployment package with heavy external libraries, core Python dependencies are isolated into clean, reusable **AWS Lambda Layers**:
* **Spotipy Layer:** The `spotipy` library is installed locally into a standardized target directory structure (`python/lib/python3.12/site-packages/`), compressed into a `.zip` archive, and uploaded as a custom Lambda Layer.
* **Data Processing Layer:** The AWS-provided `AWSSDKPandas-Python312` layer is attached natively to the transformation function to seamlessly handle Pandas and S3 data lake integrations.

### 4. Identity and Access Management (IAM) Permissions
To adhere to the principle of least privilege, specific IAM Execution Roles must be attached to the serverless resources to grant cross-service operational permissions:
* **Extraction Lambda Role:** Requires explicit `s3:PutObject` permissions restricted to the `s3://spotify-raw-landing-zone/` bucket ARN, alongside standard CloudWatch logging permissions (`AWSLambdaBasicExecutionRole`).
* **Transformation Lambda Role:** Requires `s3:GetObject` and `s3:DeleteObject` policies for the raw landing zone bucket, paired with `s3:PutObject` access for the `s3://spotify-curated-data-lake/` destination bucket.
* **Event Invocation Permissions:** Resource-based policies are configured to explicitly grant Amazon EventBridge permissions to execute (`lambda:InvokeFunction`) the extraction Lambda, and to allow the raw S3 bucket to trigger the transformation Lambda upon object creation events.
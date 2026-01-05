# Social Media Geo Inference

This project performs geographic inference on social media users from Reddit and Bluesky. It uses keyword filtering, metadata extraction, and LLM-based analysis via Ollama to determine a user's likely country of origin.

## Setup

### 1. Prerequisites
* Create BlueSky account for the API (https://docs.bsky.app/docs/get-started), only account handle and password are needed.
* Obtain a Reddit API key
* Python 3.10 or higher.
* Ollama: Install and run Ollama on your local machine. Ensure you have pulled the model you intend to use (e.g., llama3).
* ArcticShift Data: Download Reddit .zst archive files from the ArcticShift repository (https://github.com/ArthurHeitmann/arctic_shift/blob/master/download_links.md).

### 2. Installation
Install the required Python packages:
pip install -r requirements.txt

### 3. Environment Configuration
Create a .env file in the root directory and populate it with your API credentials:

- REDDIT_CLIENT_ID=your_reddit_id
- REDDIT_CLIENT_SECRET=your_reddit_secret
- BLUESKY_HANDLE=your_handle.bsky.social
- BLUESKY_PASSWORD=your_app_password

## Project Structure
* main/arcticshift/: Contains scripts for processing Reddit ZST archives.
* main/bluesky/: Contains scripts for fetching and analyzing Bluesky data.
* arctic_shift/: Local library for streaming and processing ZST files.
* data/subreddits/: Directory for JSON files containing regional subreddit lists.
* data/arcticshift/: Output directory for processed Reddit data.
* data/bluesky/: Output directory for processed Bluesky data.


## Usage

### Reddit (ArcticShift)
1. Configure get_posts.py:
   - Set ZST_FILE_PATH to your downloaded .zst file.
   - Adjust FILTER_CONFIG with your target keywords and subreddit files.
   - Adjust TEST_LIMIT_PERCENT to control how much of the file is scanned (between 0 and 1).

2. Run the extraction and inference (this might take a while):
   python main/arcticshift/get_posts.py

3. Generate a statistical summary:
   python main/arcticshift/summarize.py

### Bluesky
1. Configure get_posts.py:
   - Set your desired keyword and search timestamps.

2. Run the extraction and inference:
   python main/bluesky/get_posts.py

3. Generate a statistical summary:
   python main/bluesky/summarize.py

## Data Output
The inference results are saved as JSON records. Each record includes:
* Author name and original post content.
* Reddi: Seed region (Comes from FILTER_CONFIG 'region' which tells you from which list of regional subreddits the post was pulled from).
* Recent user activity (last 10 posts).
* Inferred country code (e.g., IN, US, GB).

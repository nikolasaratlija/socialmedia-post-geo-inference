import time
import json
import os
import sys
from atproto import Client
import main.llm_infer_country as llm_infer_country
from dotenv import load_dotenv

load_dotenv()

# --- 1. CONFIGURATION ---
BLUESKY_HANDLE = os.getenv("BLUESKY_HANDLE")
BLUESKY_PASSWORD = os.getenv("BLUESKY_PASSWORD")

SEARCH_QUERY = "brahmin"
POST_FETCH_LIMIT = 10 
OUTPUT_FILENAME = 'data/bluesky/brahmin-10-2025_test.json'
TIMESTAMP_SINCE = "2025-10-01T00:00:00Z"
TIMESTAMP_UNTIL = "2025-10-31T00:00:00Z"

# --- 2. SETUP AND LOGIN ---
print("--- Step 1: Connecting to Bluesky ---")
try:
    client = Client()
    client.login(BLUESKY_HANDLE, BLUESKY_PASSWORD)
    print("Successfully logged into Bluesky.")
except Exception as e:
    print(f"Failed to log into Bluesky: {e}")
    sys.exit()

# --- 3. SEARCH POSTS ---
print(f"\n--- Step 2: Searching for posts containing '{SEARCH_QUERY}' ---")
all_unique_posts = []
seen_uris = set()
cursor = None

while True:
    try:
        results = client.app.bsky.feed.search_posts(
            params={
                "q": SEARCH_QUERY,
                "sort": "latest",
                "limit": 100,
                "cursor": cursor,
                "since": TIMESTAMP_SINCE, 
                "until": TIMESTAMP_UNTIL
            }
        )
        
        if not results.posts: 
            break

        for post in results.posts:
            if post.uri not in seen_uris:
                seen_uris.add(post.uri)
                all_unique_posts.append(post)

        cursor = results.cursor
        print(f"Collected {len(all_unique_posts)} unique posts...")

        if not cursor: 
            break
    except Exception as e:
        print(f"Search error: {e}")
        break

# --- 4. ENRICH AND INFER COUNTRY ---
print(f"\n--- Step 3: Enriching and Inferring Country for {len(all_unique_posts)} posts ---")
all_post_data = []

for i, post in enumerate(all_unique_posts):
    author_handle = post.author.handle
    author_did = post.author.did
    print(f"[{i+1}/{len(all_unique_posts)}] Processing @{author_handle}...")
    
    # 1. Base Record Structure
    post_record = {
        "search_post_uri": post.uri,
        "search_post_text": post.record.text,
        "author_handle": author_handle,
        "author_did": author_did,
        "author_bio": "N/A",
        "matched_keywords": [SEARCH_QUERY],
        "author_other_posts": [],
        "inferred_country": "XX"
    }

    # 2. Fetch Author Profile
    try:
        profile = client.app.bsky.actor.get_profile(params={'actor': author_did})
        post_record["author_bio"] = profile.description or ""
    except Exception:
        pass

    # 3. Fetch Recent Activity (Context for LLM)
    activity_strings = []
    try:
        feed = client.app.bsky.feed.get_author_feed(params={'actor': author_handle, 'limit': POST_FETCH_LIMIT})
        for post_item in feed.feed:
            if hasattr(post_item.post, 'record') and hasattr(post_item.post.record, 'text'):
                txt = post_item.post.record.text
                post_record["author_other_posts"].append(txt)
                activity_strings.append(txt)
    except Exception:
        pass

    # 4. LLM INFERENCE
    post_record["inferred_country"] = llm_infer_country.infer_country(
        author_name=author_handle,
        bio=post_record["author_bio"],
        archive_body=post_record["search_post_text"],
        activity_lines=activity_strings,
        seed_region=None,
        keywords=[SEARCH_QUERY]
    )
    
    all_post_data.append(post_record)
    time.sleep(0.3) # Politeness

# --- 5. SAVE DATA ---
print(f"\n--- Step 4: Saving enriched data to '{OUTPUT_FILENAME}' ---")
os.makedirs(os.path.dirname(OUTPUT_FILENAME), exist_ok=True)

try:
    with open(OUTPUT_FILENAME, 'w', encoding='utf-8') as f:
        json.dump(all_post_data, f, indent=4, ensure_ascii=False)
    print("Success! Bluesky data enriched with country codes.")
except Exception as e:
    print(f"Failed to save JSON: {e}")
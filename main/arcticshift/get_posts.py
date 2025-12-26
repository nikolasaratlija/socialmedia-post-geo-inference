import praw
import json
import time
import sys
import os
from typing import Dict
from arctic_shift.fileStreams import getFileJsonStream
from arctic_shift.utils import FileProgressLog
import main.llm_infer_country as llm_infer_country
from dotenv import load_dotenv

load_dotenv()

# --- configuration
ZST_FILE_PATH = r"C:/Users/sarat/Downloads/reddit/submissions/RS_2025-10.zst"
OUTPUT_FILE = "data/arcticshift/posts.json"
TEST_LIMIT_PERCENT = 1

REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET")
REDDIT_USER_AGENT = "Arctic Research Script"

FILTER_CONFIG = [
    {"region": "india", "file": "data/subreddits/indian_subreddits.json", "keywords": ["brahmin", "caste", "reservation"]},
    {"region": "us", "file": "data/subreddits/american_subreddits.json", "keywords": ["immigration", "visa", "h1b"]},
    {"region": "uk", "file": "data/subreddits/uk_subreddits.json", "keywords": ["brexit", "nhs"]}
]

SUBREDDIT_TO_DATA: Dict[str, dict] = {}

def load_filters():
    print("Loading filters...")
    for entry in FILTER_CONFIG:
        try:
            with open(entry["file"], "r", encoding="utf-8") as f:
                subs = json.load(f)
                keywords = set(k.lower() for k in entry["keywords"])
                for sub in subs:
                    sub_clean = sub.lower().strip()
                    if sub_clean not in SUBREDDIT_TO_DATA:
                        SUBREDDIT_TO_DATA[sub_clean] = {"region": entry["region"], "keywords": keywords}
        except Exception as e:
            print(f"Error loading {entry['file']}: {e}")

# --- init reddit api
reddit = praw.Reddit(
    client_id=REDDIT_CLIENT_ID,
    client_secret=REDDIT_CLIENT_SECRET,
    user_agent=REDDIT_USER_AGENT,
)


# --- main execution
def main():
    load_filters()
    author_metadata = {}

    # 1: Stream ZST
    print(f"--- Phase 1: Scanning {ZST_FILE_PATH} ---")
    file_size = os.path.getsize(ZST_FILE_PATH)
    byte_threshold = file_size * TEST_LIMIT_PERCENT
    
    with open(ZST_FILE_PATH, "rb") as f:
        json_stream = getFileJsonStream(ZST_FILE_PATH, f)
        progress_log = FileProgressLog(ZST_FILE_PATH, f)
        
        for row in json_stream:
            progress_log.onRow()
            if f.tell() > byte_threshold: break
            
            sub_name = row.get("subreddit", "").lower()
            if sub_name in SUBREDDIT_TO_DATA:
                config = SUBREDDIT_TO_DATA[sub_name]
                title = row.get("title", "")
                body = row.get("selftext", row.get("body", ""))
                full_text = f"{title} {body}".lower()
                
                matches = [kw for kw in config["keywords"] if kw in full_text]
                if matches:
                    author = row.get("author")
                    if author and author not in ["[deleted]", "[removed]"]:
                        # Use first match found for the author
                        if author not in author_metadata:
                            author_metadata[author] = {
                                "post_id": row.get("id"),
                                "seed_region": config["region"],
                                "matched_keywords": matches,
                                "archive_title": title,
                                "archive_body": body
                            }

    # 2: Enrich & Infer
    print(f"\n--- Phase 2: Processing {len(author_metadata)} Authors ---")
    final_results = []
    
    for i, (author_name, meta) in enumerate(author_metadata.items(), 1):
        print(f"[{i}/{len(author_metadata)}] Analyzing u/{author_name} ({meta['seed_region']})...")
        
        user_record = {
            "author": author_name,
            "post_id": meta["post_id"],
            "seed_region": meta["seed_region"],
            "matched_keywords": meta["matched_keywords"],
            "archive_title": meta["archive_title"],
            "archive_body": meta["archive_body"],
            "bio": "N/A",
            "recent_activity": [],
            "inferred_country": "XX"
        }
        
        recent_activity = []
        try:
            redditor = reddit.redditor(author_name)
            user_record["bio"] = redditor.subreddit.public_description or ""
            
            for item in redditor.new(limit=10):
                is_sub = isinstance(item, praw.models.Submission)
                text = item.selftext if is_sub else item.body
                user_record["recent_activity"].append({
                    "subreddit": item.subreddit.display_name,
                    "text": text[:300] if text else ""
                })
                recent_activity.append(text if text else "")
        except Exception:
            pass

        # Call Inference with keyword and seed region context
        user_record["inferred_country"] = llm_infer_country.infer_country(
            author_name, 
            user_record["bio"], 
            user_record["archive_body"], 
            recent_activity,
            user_record["seed_region"],
            user_record["matched_keywords"]
        )
            
        final_results.append(user_record)
        time.sleep(0.3) # polite sleep

    # 3: Save Final JSON
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(final_results, f, indent=4, ensure_ascii=False)
    
    print(f"\nComplete. Enriched records saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
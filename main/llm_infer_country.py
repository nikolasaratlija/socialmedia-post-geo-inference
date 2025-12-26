import re
import ollama

# --- CONFIGURATION ---
OLLAMA_MODEL = 'llama3'
MAX_RETRIES = 5


def clean_country_string(text):
    if not text: return ""
    cleaned = re.sub(r'[^a-zA-Z]', '', text)
    return cleaned.upper()


def infer_country(author_name, bio, archive_body, activity_lines, seed_region=None, keywords=None):
    """
    Standardized inference call for both Reddit and Bluesky.
    """
    context_text = f"User: {author_name}\n"
    if seed_region: 
        context_text += f"Filter Region context: {seed_region}\n"
        
    if keywords: 
        context_text += f"Key terms found: {', '.join(keywords)}\n"
    
    if bio and len(str(bio)) > 5:
        context_text += f"Bio: {bio}\n"
    
    if archive_body:
        context_text += f"Target Post Content: {archive_body[:600]}\n"
    
    context_text += "Recent activity for context:\n"
    for line in activity_lines[:8]: 
        context_text += f"- {line[:200]}\n"

    base_prompt = (
        "Analyze the user data to infer their country of residence.\n"
        f"DATA:\n{context_text}\n\n"
        "INSTRUCTIONS:\n"
        "1. Identify the most likely country (ISO 2-letter code).\n"
        "2. Use language patterns, political mentions, and locations.\n"
        "3. Return ONLY the 2-letter code. If unknown, return 'XX'.\n"
        "Do not output your reasoning. Output ONLY 2 characters."
    )

    for _ in range(MAX_RETRIES):
        response = ollama.chat(model=OLLAMA_MODEL, messages=[
            {'role': 'user', 'content': base_prompt},
        ], options={'num_predict': 1, 'temperature': 0.1})
        
        raw_output = response['message']['content'].strip()

        print(raw_output)
        country_code = clean_country_string(raw_output)
        
        if len(country_code) == 2:
            return country_code

            
    return "XX"
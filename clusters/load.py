import json
import os
import glob

def open_json_by_date(date_str):
    """    
    Args:
        date_str (str): Date in 'YYYYMMDD' format (e.g., '20251109').

    Returns:
        dict: Parsed JSON data or None if not found.
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    raw_dir = os.path.join(base_dir, "data", "raw")

    pattern = os.path.join(raw_dir, f"{date_str}_*_combined_all_sources.json")
    matches = glob.glob(pattern)

    if not matches:
        print(f"No file found for date {date_str} in {raw_dir}")
        return None

    # If multiple files exist for that date, pick the most recent one
    latest_file = max(matches, key=os.path.getmtime)

    try:
        with open(latest_file, "r") as f:
            data = json.load(f)
        print(f"Loaded file: {os.path.basename(latest_file)}")
        return data
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")


        
data = open_json_by_date("20251109")


# print(data["metadata"]["total_articles"])
# print(data["sources"]["Mediastack"]["articles"][0]["title"])

# titles = [a.get('title') for a in data.get('sources', {}).get('Mediastack', {}).get('articles', [])]
# print(titles)
Mstack_titles = [a['title'] for a in data["sources"]["Mediastack"]["articles"]]
g_titles = [a['webTitle'] for a in data["sources"]["Guardian"]["articles"]]

print(g_titles)

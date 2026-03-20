import pandas as pd
import requests
import os
import json
from tqdm import tqdm

def download_hackerone_reports():
    print("Downloading HackerOne reports...")
    url = "https://raw.githubusercontent.com/besioo/hackerone/main/reports.csv"
    response = requests.get(url)
    with open("hackerone_reports.csv", "wb") as f:
        f.write(response.content)
    # The CSV has no header: id, url, title, status
    df = pd.read_csv("hackerone_reports.csv", on_bad_lines='skip', header=None, names=['id', 'url', 'title', 'status'])
    return df

def process_reports(df):
    print("Processing reports...")
    processed_data = []
    for _, row in tqdm(df.iterrows(), total=len(df)):
        title = str(row.get('title', ''))
        url = str(row.get('url', ''))
        status = str(row.get('status', ''))
        if title:
            text = f"Title: {title}\nURL: {url}\nStatus: {status}"
            processed_data.append({
                "text": text,
                "metadata": {
                    "source": "HackerOne",
                    "title": title,
                    "url": url
                }
            })
    return processed_data

def main():
    if not os.path.exists("data"):
        os.makedirs("data")
    
    df = download_hackerone_reports()
    processed_data = process_reports(df)
    
    with open("data/processed_reports.json", "w") as f:
        json.dump(processed_data, f)
    print(f"Saved {len(processed_data)} reports to data/processed_reports.json")

if __name__ == "__main__":
    main()

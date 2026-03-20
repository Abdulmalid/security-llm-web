import json
import os
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

def load_data(file_path):
    with open(file_path, "r") as f:
        return json.load(f)

def create_embeddings(data, model_name="all-MiniLM-L6-v2"):
    print(f"Loading embedding model: {model_name}...")
    model = SentenceTransformer(model_name)
    
    texts = [item["text"] for item in data]
    print(f"Generating embeddings for {len(texts)} documents...")
    embeddings = model.encode(texts, show_progress_bar=True)
    return embeddings

def create_faiss_index(embeddings):
    print("Creating FAISS index...")
    dimension = embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings.astype('float32'))
    return index

def main():
    data_file = "data/processed_reports.json"
    if not os.path.exists(data_file):
        print(f"Error: {data_file} not found. Run ingest.py first.")
        return
    
    data = load_data(data_file)
    embeddings = create_embeddings(data)
    index = create_faiss_index(embeddings)
    
    faiss.write_index(index, "data/security_reports.index")
    print("FAISS index saved to data/security_reports.index")

if __name__ == "__main__":
    main()

import json
import os
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from llama_cpp import Llama

class SecurityAssistant:
    def __init__(self, model_path, index_path, data_path, embedding_model_name="all-MiniLM-L6-v2"):
        print(f"Loading embedding model: {embedding_model_name}...")
        self.embedding_model = SentenceTransformer(embedding_model_name)
        
        print(f"Loading FAISS index: {index_path}...")
        self.index = faiss.read_index(index_path)
        
        print(f"Loading data: {data_path}...")
        with open(data_path, "r") as f:
            self.data = json.load(f)
        
        print(f"Loading LLM: {model_path}...")
        self.llm = Llama(model_path=model_path, n_ctx=2048, n_threads=4)

    def retrieve(self, query, k=3):
        query_embedding = self.embedding_model.encode([query])
        distances, indices = self.index.search(query_embedding.astype('float32'), k)
        
        results = []
        for idx in indices[0]:
            if idx != -1:
                results.append(self.data[idx])
        return results

    def generate_answer(self, query, context_items):
        context_text = "\n\n".join([item["text"] for item in context_items])
        
        prompt = f"""You are a specialized security assistant for vulnerability assessment and Web3 auditing. 
Use the following context from bug bounty reports to answer the user's query. 
If the context doesn't contain the answer, use your general security knowledge but prioritize the context.

Context:
{context_text}

User Query: {query}

Answer:"""
        
        response = self.llm(prompt, max_tokens=512, stop=["User Query:", "Context:"], echo=False)
        return response["choices"][0]["text"].strip()

def main():
    model_path = "models/llama-3.2-1b-instruct-q4_k_m.gguf"
    index_path = "data/security_reports.index"
    data_path = "data/processed_reports.json"
    
    if not os.path.exists(model_path):
        print(f"Error: Model not found at {model_path}. Download it first.")
        return
    
    assistant = SecurityAssistant(model_path, index_path, data_path)
    
    while True:
        query = input("\nEnter your security query (or 'exit' to quit): ")
        if query.lower() == 'exit':
            break
        
        print("Retrieving relevant reports...")
        context_items = assistant.retrieve(query)
        
        print("Generating answer...")
        answer = assistant.generate_answer(query, context_items)
        
        print("\n--- Security Assistant ---")
        print(answer)
        print("--------------------------")

if __name__ == "__main__":
    main()

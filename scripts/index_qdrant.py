import os
import sys
import json
import sqlite3
import time
from dotenv import load_dotenv
from tqdm import tqdm
import torch
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import PointStruct, VectorParams, Distance

def main():
    # 1. Load environment variables
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    dotenv_path = os.path.join(project_dir, ".env")
    
    if os.path.exists(dotenv_path):
        load_dotenv(dotenv_path=dotenv_path)
    else:
        print(f"Warning: .env file not found at {dotenv_path}. Using system environment variables.")
        
    qdrant_url = os.getenv("QDRANT_URL")
    qdrant_api_key = os.getenv("QDRANT_API_KEY")
    collection_name = os.getenv("QDRANT_COLLECTION_NAME", "hpo_annotations")
    model_name = os.getenv("EMBEDDING_MODEL_NAME", "Qwen/Qwen3-Embedding-0.6B")
    db_relative_path = os.getenv("SQLITE_DB_PATH", "data/hpo_annotations.db")
    batch_size = int(os.getenv("BATCH_SIZE", 256))
    
    db_path = os.path.join(project_dir, db_relative_path)
    cache_path = os.path.join(project_dir, "data", "hpo_vectors_cache.json")
    
    if not qdrant_url or not qdrant_api_key:
        print("Error: QDRANT_URL and QDRANT_API_KEY must be configured in your .env file.")
        sys.exit(1)
        
    if not os.path.exists(db_path):
        print(f"Error: SQLite database file not found at: {db_path}")
        sys.exit(1)
        
    print(f"--- QDRANT INDEXING PIPELINE CONFIGURATION ---")
    print(f"Qdrant URL: {qdrant_url}")
    print(f"Collection Name: {collection_name}")
    print(f"Embedding Model: {model_name}")
    print(f"SQLite DB Path: {db_path}")
    print(f"Vector Cache Path: {cache_path}")
    print(f"Batch Size: {batch_size}")
    print(f"----------------------------------------------\n")
    
    # Optimize CPU threads for PyTorch
    torch.set_num_threads(4)
    print(f"PyTorch CPU threads optimized to: {torch.get_num_threads()}")
    
    # 2. Connect to Qdrant Cloud
    print("Connecting to Qdrant Cloud...")
    try:
        client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
        # Test connection
        client.get_collections()
        print("Successfully connected to Qdrant Cloud.")
    except Exception as e:
        print(f"Error connecting to Qdrant: {e}")
        sys.exit(1)
        
    # 3. Load Persistent Vector Cache
    hpo_embeddings_cache = {}
    if os.path.exists(cache_path):
        print(f"Loading existing vector cache from {cache_path}...")
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                hpo_embeddings_cache = json.load(f)
            print(f"Loaded {len(hpo_embeddings_cache)} cached symptom vectors.")
        except Exception as e:
            print(f"Warning: Failed to load vector cache: {e}. Starting fresh.")
            
    # 4. Connect to SQLite to extract HPO terms
    print("Connecting to SQLite database...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM hpo_disease_annotations;")
    total_records = cursor.fetchone()[0]
    print(f"Total mapping records in database: {total_records}")
    
    cursor.execute("SELECT DISTINCT hpo_id, hpo_name FROM hpo_disease_annotations;")
    unique_terms = cursor.fetchall()
    print(f"Found {len(unique_terms)} unique HPO symptoms in database.")
    
    # Identify which symptoms are missing from cache
    missing_terms = []
    for hpo_id, hpo_name in unique_terms:
        if hpo_id not in hpo_embeddings_cache:
            missing_terms.append((hpo_id, hpo_name if hpo_name else hpo_id))
            
    print(f"Symptoms already cached: {len(unique_terms) - len(missing_terms)}")
    print(f"Symptoms needing embedding: {len(missing_terms)}")
    
    # 5. Compute missing embeddings if any
    if missing_terms:
        print(f"Loading embedding model '{model_name}' on CPU in memory-efficient BF16 precision...")
        start_load_model = time.time()
        try:
            # Load with bfloat16 for 2x memory reduction and optimal CPU matrix operations
            model = SentenceTransformer(
                model_name, 
                model_kwargs={"torch_dtype": torch.bfloat16}, 
                device="cpu"
            )
            print(f"Model loaded in {time.time() - start_load_model:.2f} seconds.")
        except Exception as e:
            print(f"Error loading model: {e}")
            conn.close()
            sys.exit(1)
            
        missing_ids = [row[0] for row in missing_terms]
        missing_names = [row[1] for row in missing_terms]
        
        print("Computing embeddings for missing HPO symptoms (Batch size 32)...")
        start_embed = time.time()
        
        # Compute in optimal batch size 32 as benchmarked
        embeddings = model.encode(missing_names, batch_size=32, show_progress_bar=True)
        duration_embed = time.time() - start_embed
        print(f"Generated {len(embeddings)} HPO embeddings in {duration_embed:.2f} seconds ({len(embeddings)/duration_embed:.2f} terms/sec).")
        
        # Merge into cache
        for i, hpo_id in enumerate(missing_ids):
            hpo_embeddings_cache[hpo_id] = list(embeddings[i])
            
        # Save cache to prevent losing progress
        print(f"Saving updated cache to {cache_path}...")
        try:
            # Create data folder if missing
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(hpo_embeddings_cache, f, ensure_ascii=False)
            print("Vector cache saved successfully.")
        except Exception as e:
            print(f"Warning: Failed to save cache: {e}")
    else:
        print("All symptom embeddings are already cached. Skipping model loading entirely!")
        
    # 6. Recreate Qdrant Collection with correct vector dimensions (1024)
    print(f"Recreating Qdrant collection '{collection_name}' with dimension 1024...")
    try:
        client.recreate_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=1024, distance=Distance.COSINE),
        )
        print(f"Collection '{collection_name}' recreated successfully.")
    except Exception as e:
        print(f"Error creating collection: {e}")
        conn.close()
        sys.exit(1)
        
    # 7. Stream records in batches and upsert to Qdrant
    print("Starting streaming upsert of HPO annotations to Qdrant...")
    cursor.execute("""
        SELECT id, hpo_id, hpo_name, disease_id, disease_name, definition, synonyms, frequency, frequency_value 
        FROM hpo_disease_annotations;
    """)
    
    batch_points = []
    uploaded_count = 0
    start_upsert = time.time()
    
    for row in tqdm(cursor, total=total_records, desc="Indexing to Qdrant"):
        db_id, hpo_id, hpo_name, disease_id, disease_name, definition, synonyms_raw, frequency, frequency_value = row
        
        try:
            synonyms = json.loads(synonyms_raw) if synonyms_raw else []
        except Exception:
            synonyms = []
            
        vector = hpo_embeddings_cache.get(hpo_id)
        if not vector:
            continue
            
        payload = {
            "hpo_id": hpo_id,
            "hpo_name": hpo_name,
            "definition": definition,
            "synonyms": synonyms,
            "disease_id": disease_id,
            "disease_name": disease_name,
            "frequency_value": frequency_value
        }
        
        point = PointStruct(
            id=db_id,
            vector=vector,
            payload=payload
        )
        
        batch_points.append(point)
        
        if len(batch_points) >= batch_size:
            try:
                client.upsert(
                    collection_name=collection_name,
                    points=batch_points,
                    wait=False
                )
                uploaded_count += len(batch_points)
                batch_points = []
            except Exception as e:
                print(f"\nError uploading batch: {e}")
                time.sleep(2)
                client.upsert(collection_name=collection_name, points=batch_points, wait=True)
                uploaded_count += len(batch_points)
                batch_points = []
                
    if batch_points:
        try:
            client.upsert(
                collection_name=collection_name,
                points=batch_points,
                wait=True
            )
            uploaded_count += len(batch_points)
        except Exception as e:
            print(f"\nError uploading final batch: {e}")
            
    duration_upsert = time.time() - start_upsert
    print(f"Upsert pipeline completed successfully! Indexed {uploaded_count} points in {duration_upsert:.2f} seconds ({uploaded_count/duration_upsert:.2f} points/sec).")
    
    # 8. Create Payload indexes for ultra-fast pre-filtering
    print("Creating B-Tree payload indexes in Qdrant for optimization...")
    start_index = time.time()
    try:
        client.create_payload_index(
            collection_name=collection_name,
            field_name="hpo_id",
            field_schema="keyword"
        )
        client.create_payload_index(
            collection_name=collection_name,
            field_name="disease_id",
            field_schema="keyword"
        )
        client.create_payload_index(
            collection_name=collection_name,
            field_name="frequency_value",
            field_schema="float"
        )
        print(f"Payload indexes created in {time.time() - start_index:.2f} seconds.")
    except Exception as e:
        print(f"Warning: Failed to create payload indexes: {e}")
        
    conn.close()
    print("\n=======================================================")
    print("SUCCESS: HPO database fully indexed to Qdrant Cloud!")
    print("=======================================================")

if __name__ == "__main__":
    main()

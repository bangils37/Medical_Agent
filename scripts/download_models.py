import os
import torch
from sentence_transformers import SentenceTransformer
from gliner import GLiNER

def pre_download_models():
    print("\n==================================================")
    print("🚀 STARTING NEURAL MODELS PRE-DOWNLOAD STAGE...")
    print("==================================================\n")
    
    # 1. Pre-download GLiNER NER model
    gliner_model_name = "Ihor/gliner-biomed-bi-small-v1.0"
    print(f"📥 Downloading GLiNER model: {gliner_model_name}")
    GLiNER.from_pretrained(gliner_model_name)
    print("✅ GLiNER model successfully downloaded and cached.\n")
    
    # 2. Pre-download Qwen Sentence-Transformer embedding model
    embedding_model_name = "Qwen/Qwen3-Embedding-0.6B"
    print(f"📥 Downloading Qwen embedding model: {embedding_model_name}")
    # Force loading on CPU during build with bfloat16 parameter to trigger complete weights downloading
    SentenceTransformer(
        embedding_model_name,
        model_kwargs={"torch_dtype": torch.bfloat16},
        device="cpu"
    )
    print("✅ Qwen embedding model successfully downloaded and cached.\n")
    
    print("==================================================")
    print("🎉 ALL MODELS PRE-DOWNLOADED AND BAKED INTO IMAGE!")
    print("==================================================\n")

if __name__ == "__main__":
    pre_download_models()

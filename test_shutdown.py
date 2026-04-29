
import asyncio
import sys
import os

workspace_root = r"d:\A-Long-Time\retrieval-service"
if workspace_root not in sys.path:
    sys.path.append(workspace_root)

from retrieval_service.src.app.clients.openai_client import OpenAIEmbeddingClient
from retrieval_service.src.app.clients.qdrant_client import QdrantDB
from retrieval_service.src.app.clients.elastic_client import ElasticClient

async def test_shutdown():
    print("Testing client shutdown...")
    
    # Initialize
    o = OpenAIEmbeddingClient()
    q = QdrantDB()
    e = ElasticClient()
    
    # Shutdown
    print("Closing OpenAI client...")
    await o.close()
    
    print("Closing Qdrant client...")
    q.close()
    
    print("Closing Elastic client...")
    await e.close()
    
    print("Shutdown test completed successfully.")

if __name__ == "__main__":
    asyncio.run(test_shutdown())

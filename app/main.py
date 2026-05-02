from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.pipeline.models.gliner_model import gliner_manager
from app.pipeline.models.embedding_model import embedding_manager
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info("--- HPO CLINICAL RETRIEVAL SERVICE STARTUP ---")
    logger.info("Pre-loading large neural models to avoid cold-start request delays...")
    try:
        # Pre-load GLiNER NER model
        gliner_manager.load_model()
        
        # Pre-load Qwen Sentence-Transformer embedding model
        embedding_manager.load_model()
        
        logger.info("All neural models successfully pre-loaded and resident in memory!")
    except Exception as e:
        logger.critical(f"FATAL: Application failed to pre-load models during lifespan startup: {e}")
        
    # Start Ngrok public tunnel using provided auth token
    try:
        ngrok_token = "34TMFJMDuiejQryGrb1jUetkbtA_KMeaytt5bWwSzAiBC4jj"
        if ngrok_token:
            logger.info("Initializing Ngrok public tunnel on local port 8000...")
            from pyngrok import ngrok
            ngrok.set_auth_token(ngrok_token)
            
            # Clean up existing active tunnels to prevent session conflicts during app reload
            active_tunnels = ngrok.get_tunnels()
            for tunnel in active_tunnels:
                logger.info(f"Closing existing active tunnel: {tunnel.public_url}")
                ngrok.disconnect(tunnel.public_url)
                
            public_url = ngrok.connect(8000)
            logger.info(f"🚀 NGROK PUBLIC URL ESTABLISHED: {public_url}")
            print(f"\n🚀 NGROK PUBLIC URL ESTABLISHED: {public_url}\n")
            
            # Export public link to a static file for easy reading outside container (e.g. via Docker Volumes)
            try:
                import os
                os.makedirs("data", exist_ok=True)
                with open("data/ngrok_url.txt", "w", encoding="utf-8") as f:
                    f.write(public_url.public_url)
                logger.info("Successfully exported Ngrok public URL to data/ngrok_url.txt")
            except Exception as write_err:
                logger.warning(f"Failed to export Ngrok URL to file: {write_err}")
    except Exception as ngrok_err:
        logger.warning(f"Ngrok public tunnel initialization skipped or failed: {ngrok_err}")
        
    yield
    
    # Shutdown actions
    logger.info("--- HPO CLINICAL RETRIEVAL SERVICE SHUTDOWN ---")
    logger.info("Cleaning up neural resources and exiting...")
    try:
        from pyngrok import ngrok
        logger.info("Terminating active Ngrok tunnel process...")
        ngrok.kill()
        logger.info("Ngrok process successfully terminated.")
    except Exception as shutdown_err:
        logger.warning(f"Error during Ngrok process termination: {shutdown_err}")

app = FastAPI(
    title=settings.API_TITLE,
    description="Deep learning-based clinical symptom extraction, semantic vector search, and disease relevance ranking pipeline.",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes under v1 prefix
app.include_router(router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {
        "message": "Welcome to HPO Medical Retrieval Service API!",
        "documentation": "/docs"
    }

@app.get("/api/v1/tunnel", summary="Get Active Ngrok Public URL", description="Programmatically fetches the active public Ngrok tunnel URL.")
def get_ngrok_tunnel():
    try:
        from pyngrok import ngrok
        tunnels = ngrok.get_tunnels()
        if tunnels:
            return {
                "public_url": tunnels[0].public_url,
                "local_address": tunnels[0].config.get("addr", "http://localhost:8000")
            }
        return {"message": "No active Ngrok tunnels established."}
    except Exception as e:
        return {"error": str(e)}

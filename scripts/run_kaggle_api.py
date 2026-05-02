import os
import sys
import uvicorn
from dotenv import load_dotenv

# Ensure the root directory of the project is in the system path
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
sys.path.insert(0, project_dir)

# Load environment variables
dotenv_path = os.path.join(project_dir, ".env")
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path=dotenv_path)

def start_server():
    print("\n=======================================================")
    print("      LAUNCHING HPO CLINICAL SERVICE ON KAGGLE")
    print("=======================================================\n")
    
    # Try using ngrok if token is present
    token = os.environ.get("NGROK_AUTHTOKEN")
    
    if token:
        try:
            print("[INFO] Setting up Ngrok tunnel...")
            from pyngrok import ngrok
            ngrok.set_auth_token(token)
            
            # Establish HTTP tunnel on port 8000
            public_url = ngrok.connect(8000)
            
            print("\n" + "="*50)
            print("[SUCCESS] NGROK TUNNEL CREATED SUCCESSFULLY!")
            print(f"Public URL:  {public_url}")
            print(f"Swagger Docs: {public_url}/docs")
            print("="*50 + "\n")
            
        except ImportError:
            print("[WARN] 'pyngrok' is not installed. Run 'pip install pyngrok' to expose the API.")
        except Exception as e:
            print(f"[ERROR] Failed to set up Ngrok tunnel: {e}")
            print("The FastAPI server will still start, but it won't be exposed to the public internet.")
    else:
        print("[WARN] NGROK_AUTHTOKEN environment variable is not set.")
        print("FastAPI will start on local port 8000, but won't be accessible outside the Kaggle VM.")
        print("Tip: Add NGROK_AUTHTOKEN in Kaggle Notebook 'Add-ons -> Secrets' to expose it.")
    
    print("\n[INFO] Starting FastAPI server via Uvicorn...")
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, log_level="info")

if __name__ == "__main__":
    start_server()

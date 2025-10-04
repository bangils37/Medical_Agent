from fastapi import FastAPI
import uvicorn

app = FastAPI(title="Medical Agent API", description="API cho ứng dụng tư vấn y tế")

@app.get("/")
async def root():
    return {"message": "Welcome to Medical Agent API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

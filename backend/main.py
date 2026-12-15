from fastapi import FastAPI

app = FastAPI(title="Smart Estimate")


@app.get("/health")
def health_check():
    return {"status": "ok"}


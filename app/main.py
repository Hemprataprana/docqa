from fastapi import FastAPI
app = FastAPI(
    title="DocQA",
    description="Upload documents and ask questions about them.",
)
@app.get("/health")
def health():
    return {"status": "working"}
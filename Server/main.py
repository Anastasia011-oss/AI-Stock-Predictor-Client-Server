import uvicorn

from fastapi import FastAPI
from api import router


app = FastAPI(
    title="AI Stock Predictor API",
    description="Server for AI stock price prediction",
    version="1.0"
)


app.include_router(router)


if __name__ == "__main__":

    print("Starting AI Stock Predictor Server...")

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000
    )

import uvicorn

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware

from api import router


app = FastAPI(
    title="AI Stock Predictor API",
    description="Server for AI stock price prediction",
    version="1.0"
)


# Allow requests from the web client

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Redirect the main page to Swagger documentation

@app.get("/", include_in_schema=False)
def root():

    return RedirectResponse(url="/docs")


# Connect API endpoints

app.include_router(router)


if __name__ == "__main__":

    print("Starting AI Stock Predictor Server...")

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000
    )


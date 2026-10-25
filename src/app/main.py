import uvicorn
from fastapi import FastAPI

from app.api.v1 import router as ws_router
from app.core.lifespan import lifespan_app
from app.websocket.ws import router

app = FastAPI(lifespan=lifespan_app)
app.include_router(router)
app.include_router(ws_router)


@app.get("/ping")
async def pong() -> str:
    return "pong"


if __name__ == "__main__":
    uvicorn.run(app)

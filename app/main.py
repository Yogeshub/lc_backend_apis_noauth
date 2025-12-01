# app/main.py
import os
import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from litellm.llms.custom_httpx import http_handler
from app.utils.ssl_patch import PatchedClient, PatchedAsyncClient
from app.database import init_db

from app.routers import (
    files_router,
    lc_router,
    ucp_router,
    agents_router,
    validation_router,
    users_router,
)
import httpx

# Patch all httpx calls to ignore SSL
_original_client = httpx.Client
_original_async_client = httpx.AsyncClient

def patched_client(*args, **kwargs):
    kwargs["verify"] = False
    return _original_client(*args, **kwargs)

def patched_async_client(*args, **kwargs):
    kwargs["verify"] = False
    return _original_async_client(*args, **kwargs)

httpx.Client = patched_client
httpx.AsyncClient = patched_async_client

app = FastAPI(title="LC Agentic API Non Auth")

# -----------------------------------
# Set global HTTPX client (SSL OFF)
# -----------------------------------
http_handler.SyncHttpxClient = PatchedClient
http_handler.AsyncHttpxClient = PatchedAsyncClient


# -----------------------------------
# CORS
# -----------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------------
# Routers
# -----------------------------------
app.include_router(users_router.router)
app.include_router(files_router.router)
app.include_router(lc_router.router)
app.include_router(ucp_router.router)
app.include_router(agents_router.router)
app.include_router(validation_router.router)

# -----------------------------------
# Startup: Initialize DB
# -----------------------------------
@app.on_event("startup")
async def on_startup():
    await init_db()

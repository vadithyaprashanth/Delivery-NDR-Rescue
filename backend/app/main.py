"""FastAPI application entrypoint for Dellivery NDR Rescue."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, brands, conversations, eval_hooks, metrics, shipments
from app.config import get_settings
from app.db.database import init_db
from app.db.repository import Repository


def seed_demo_shipments_if_empty() -> None:
    """Seed a small realistic sample set so the Ops Console is immediately useful."""
    repo = Repository()
    if repo.list_shipments(limit=1):
        return
    samples = [
        {
            "awb": "DEL100201",
            "brand_id": "aura-skincare",
            "order_id": "ORD-88412",
            "customer_name": "Ananya Sharma",
            "phone": "9876543210",
            "email": "ananya@example.com",
            "address": "Flat 4B, Lotus Residency, Indiranagar",
            "pincode": "560038",
            "cod_amount": 1299,
            "failure_reason": "unreachable",
            "attempt_number": 1,
            "status": "pending",
            "detected_language": "en",
        },
        {
            "awb": "DEL100202",
            "brand_id": "urban-kicks",
            "order_id": "ORD-88415",
            "customer_name": "Rohit Verma",
            "phone": "9811122233",
            "address": "House 12, Sector 18, Noida",
            "pincode": "201301",
            "cod_amount": 2499,
            "failure_reason": "wrong_address",
            "attempt_number": 1,
            "status": "pending",
            "detected_language": "hinglish",
        },
        {
            "awb": "DEL100203",
            "brand_id": "aura-skincare",
            "order_id": "ORD-88420",
            "customer_name": "Priya Nair",
            "phone": "9840098400",
            "address": "No. 7, Besant Nagar 2nd Ave, Chennai",
            "pincode": "600090",
            "cod_amount": 899,
            "failure_reason": "refused",
            "attempt_number": 2,
            "status": "pending",
            "detected_language": "ta",
        },
        {
            "awb": "DEL100204",
            "brand_id": "default",
            "order_id": "ORD-88429",
            "customer_name": "Vikas Gupta",
            "phone": "9988776655",
            "address": "Plot 21, Malviya Nagar, Jaipur",
            "pincode": "302017",
            "cod_amount": 1599,
            "failure_reason": "not_ordered",
            "attempt_number": 1,
            "status": "pending",
            "detected_language": "hi",
        },
    ]
    for s in samples:
        repo.upsert_shipment(s)
        repo.append_event(
            awb=s["awb"],
            event_type="ndr_received",
            actor="system",
            summary=f"Demo NDR seeded (reason={s['failure_reason']}, attempt={s['attempt_number']}).",
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_demo_shipments_if_empty()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Dellivery NDR Rescue API",
        version="1.0.0",
        description="Multilingual AI NDR resolution agent with resilient TMS write-back and Ops Console.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "eval_hooks_enabled": settings.enable_eval_hooks,
            "gemini_configured": bool(settings.gemini_api_key),
            "model": settings.gemini_model,
        }

    app.include_router(eval_hooks.router)
    app.include_router(auth.router)
    app.include_router(shipments.router)
    app.include_router(conversations.router)
    app.include_router(metrics.router)
    app.include_router(brands.router)
    return app


app = create_app()

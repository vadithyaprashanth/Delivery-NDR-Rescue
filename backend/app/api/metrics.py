"""M5: Live Ops Console metrics endpoint."""

from fastapi import APIRouter

from app.services.metrics_service import compute_metrics

router = APIRouter(prefix="/api/metrics", tags=["metrics"])


@router.get("")
def get_metrics():
    return compute_metrics()

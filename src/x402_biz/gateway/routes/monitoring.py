from fastapi import APIRouter, Depends, Query

from x402_biz.db.repositories.monitoring import MonitoringRepository
from x402_biz.gateway.auth import Role, require_roles
from x402_biz.models.monitoring_api import MonitorAlertResponse

router = APIRouter(prefix="/v1/monitoring", tags=["monitoring"])

monitor_access = require_roles(Role.HUMAN)


def get_monitoring_repo() -> MonitoringRepository:
    return MonitoringRepository()


@router.get(
    "/alerts",
    response_model=list[MonitorAlertResponse],
    dependencies=[Depends(monitor_access)],
)
def list_monitor_alerts(limit: int = Query(default=50, ge=1, le=200)) -> list[MonitorAlertResponse]:
    rows = get_monitoring_repo().list_recent_alerts(limit=limit)
    return [MonitorAlertResponse.from_event(row) for row in rows]

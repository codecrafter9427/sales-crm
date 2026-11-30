"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1 import (
    activities,
    ai,
    audit,
    auth,
    companies,
    connector_keys,
    connectors_insights,
    contacts,
    deals,
    leads,
    pipelines,
    reports,
    saved_views,
    tasks,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(contacts.router, prefix="/contacts", tags=["contacts"])
api_router.include_router(companies.router, prefix="/companies", tags=["companies"])
api_router.include_router(leads.router, prefix="/leads", tags=["leads"])
api_router.include_router(deals.router, prefix="/deals", tags=["deals"])
api_router.include_router(pipelines.router, prefix="/pipelines", tags=["pipelines"])
api_router.include_router(activities.router, prefix="/activities", tags=["activities"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
api_router.include_router(
    saved_views.router, prefix="/saved-views", tags=["saved-views"]
)
api_router.include_router(
    connector_keys.router,
    prefix="/settings/connector-keys",
    tags=["connector-keys"],
)
api_router.include_router(
    connectors_insights.router,
    prefix="/connectors/insights/v1",
    tags=["insights-connector"],
)

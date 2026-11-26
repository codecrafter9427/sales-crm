from fastapi import APIRouter

from app.api.v1._stub import stub

router = APIRouter()


@router.get("/sales")
def sales_reports():
    return stub("Sales reports")

from fastapi import APIRouter

from app.api.v1._stub import stub

router = APIRouter()


@router.get("")
def list_tasks():
    return stub("Tasks")


@router.get("/today")
def today_tasks():
    return stub("Today's tasks")


@router.post("")
def create_task():
    return stub("Tasks")

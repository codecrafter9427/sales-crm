from fastapi import APIRouter

from app.api.v1._stub import stub

router = APIRouter()


@router.get("")
def list_activities():
    return stub("Activities")


@router.post("")
def create_activity():
    return stub("Activities")

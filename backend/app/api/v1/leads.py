from fastapi import APIRouter

from app.api.v1._stub import stub

router = APIRouter()


@router.get("")
def list_leads():
    return stub("Leads")


@router.get("/{lead_id}")
def get_lead(lead_id: str):
    return stub("Leads")


@router.post("")
def create_lead():
    return stub("Leads")

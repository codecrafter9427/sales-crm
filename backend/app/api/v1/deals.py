from fastapi import APIRouter

from app.api.v1._stub import stub

router = APIRouter()


@router.get("")
def list_deals():
    return stub("Deals")


@router.get("/{deal_id}")
def get_deal(deal_id: str):
    return stub("Deals")


@router.post("")
def create_deal():
    return stub("Deals")


@router.patch("/{deal_id}/stage")
def update_deal_stage(deal_id: str):
    return stub("Deal stage updates")

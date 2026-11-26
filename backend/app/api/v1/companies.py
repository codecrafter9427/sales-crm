from fastapi import APIRouter

from app.api.v1._stub import stub

router = APIRouter()


@router.get("")
def list_companies():
    return stub("Companies")


@router.get("/{company_id}")
def get_company(company_id: str):
    return stub("Companies")


@router.post("")
def create_company():
    return stub("Companies")

from fastapi import APIRouter

from app.api.v1._stub import stub

router = APIRouter()


@router.get("")
def list_contacts():
    return stub("Contacts")


@router.get("/{contact_id}")
def get_contact(contact_id: str):
    return stub("Contacts")


@router.post("")
def create_contact():
    return stub("Contacts")

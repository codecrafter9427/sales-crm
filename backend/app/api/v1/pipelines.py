from fastapi import APIRouter

from app.api.v1._stub import stub

router = APIRouter()


@router.get("")
def list_pipelines():
    return stub("Pipelines")


@router.get("/{pipeline_id}")
def get_pipeline(pipeline_id: str):
    return stub("Pipelines")

"""Dataset HTTP routes and request-scoped dependency lookup."""
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile

from .schemas import (
    Dataset, DatasetPage, Error, Health, Profile, SearchReport, SearchRequest,
    ValidationReport, ValidationRequest,
)
from .services import DatasetService

health_router = APIRouter(tags=["Health"])
router = APIRouter(prefix="/datasets", tags=["Datasets"])
MISSING = {404: {"model": Error, "description": "Dataset not found"}}


def get_service(request: Request) -> DatasetService:
    return request.app.state.dataset_service


Service = Annotated[DatasetService, Depends(get_service)]


@health_router.get("/health", response_model=Health)
def health():
    """Return process liveness."""
    return {"status": "ok"}


@router.post("", response_model=Dataset, status_code=201, responses={
    400: {"model": Error, "description": "Malformed CSV or filename"},
    413: {"model": Error, "description": "CSV exceeds 5 MB"},
    415: {"model": Error, "description": "Unsupported file extension"},
})
def upload(file: Annotated[UploadFile, File(description="UTF-8 CSV, up to 5 MB")],
           response: Response, service: Service):
    """Validate and store a CSV with generated storage identifiers."""
    dataset = service.upload(file.filename or "", file.file)
    response.headers["Location"] = f"/datasets/{dataset.id}"
    return dataset


@router.get("", response_model=DatasetPage)
def list_datasets(service: Service, limit: Annotated[int, Query(ge=1, le=100)] = 20,
                  offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0):
    """List dataset metadata, newest first."""
    return service.list(limit, offset)


@router.get("/{dataset_id}", response_model=Dataset, responses=MISSING)
def retrieve(dataset_id: UUID, service: Service):
    """Look up metadata by ID."""
    return service.get(dataset_id)


@router.get("/{dataset_id}/profile", response_model=Profile, responses=MISSING,
            response_model_exclude_unset=True)
def profile(dataset_id: UUID, service: Service,
            target: Annotated[str | None, Query(min_length=1)] = None):
    """Compute column statistics and optional target distribution."""
    return service.profile(dataset_id, target)


@router.post("/{dataset_id}/validate", response_model=ValidationReport, responses=MISSING)
def validate(dataset_id: UUID, contract: ValidationRequest, service: Service):
    """Evaluate a Day 02 contract and return rule violations."""
    return service.validate(dataset_id, contract)


@router.post("/{dataset_id}/search", response_model=SearchReport, responses=MISSING)
def search(dataset_id: UUID, query: SearchRequest, service: Service):
    """Rank numeric CSV rows by cosine similarity or Euclidean distance."""
    return service.search(dataset_id, query)


@router.delete("/{dataset_id}", status_code=204, responses=MISSING)
def delete(dataset_id: UUID, service: Service):
    """Remove metadata and the stored CSV."""
    service.delete(dataset_id)
    return Response(status_code=204)

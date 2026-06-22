"""FastAPI routes for document upload, query, and health check."""

from typing import List

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.agents.rag_agent_graph import run_document_qa_query
from app.core.app_settings import settings
from app.services.chroma_vector_store import chroma_vector_store
from app.services.document_ingestion import ingest_document
from app.utils.app_logging import get_logger
from app.utils.input_validators import validate_file_upload, validate_query

logger = get_logger(__name__)
router = APIRouter()


class DocumentQueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)


class DocumentQueryResponse(BaseModel):
    query: str
    answer: str
    plan: str
    reasoning: str
    sources: List[str]
    validated: bool
    validation_notes: str
    chunks_retrieved: int


class DocumentUploadResponse(BaseModel):
    message: str
    results: List[dict]
    errors: List[dict]


class ServiceHealthResponse(BaseModel):
    status: str
    app_name: str
    total_chunks: int
    api_key_configured: bool


@router.get("/healthcheck", response_model=ServiceHealthResponse)
async def healthcheck():
    stats = chroma_vector_store.get_collection_stats()
    return ServiceHealthResponse(
        status="ok",
        app_name=settings.app_name,
        total_chunks=stats.get("total_chunks", 0),
        api_key_configured=settings.api_key_configured,
    )


@router.post("/uploadDocuments", response_model=DocumentUploadResponse)
async def upload_documents(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")

    results = []
    errors = []

    for upload in files:
        content = await upload.read()
        is_valid, error_msg = validate_file_upload(upload.filename or "", len(content))
        if not is_valid:
            errors.append({"filename": upload.filename, "error": error_msg})
            continue

        try:
            doc = ingest_document(upload.filename, content)
            index_result = chroma_vector_store.add_document(doc)
            results.append(index_result)
        except Exception as exc:
            logger.exception("Upload failed for %s", upload.filename)
            errors.append({"filename": upload.filename, "error": str(exc)})

    if not results and errors:
        raise HTTPException(status_code=400, detail={"message": "All uploads failed.", "errors": errors})

    return DocumentUploadResponse(
        message=f"Processed {len(results)} file(s) successfully.",
        results=results,
        errors=errors,
    )


@router.post("/query", response_model=DocumentQueryResponse)
async def query_documents(request: DocumentQueryRequest):
    is_valid, error_msg = validate_query(request.question)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)

    if not settings.google_api_key:
        raise HTTPException(
            status_code=503,
            detail="GOOGLE_API_KEY is not configured. Set it in your .env file.",
        )

    stats = chroma_vector_store.get_collection_stats()
    if stats.get("total_chunks", 0) == 0:
        raise HTTPException(
            status_code=400,
            detail="Knowledge base is empty. Upload documents before querying.",
        )

    try:
        result = run_document_qa_query(request.question)
    except Exception as exc:
        logger.exception("Query processing failed")
        raise HTTPException(status_code=500, detail=f"Query processing failed: {exc}")

    return DocumentQueryResponse(**result)

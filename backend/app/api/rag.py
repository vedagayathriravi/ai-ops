"""Thin HTTP controllers for SOP ingestion and grounded questions."""

import os

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from app.config.settings import settings
from app.models.rag import IngestionResponse, RAGQuestion, RAGResponse
from app.repositories.rag import RAGRepository
from app.services.assistant import AssistantModelError
from app.services.rag import InvalidPDF, RAGService

router = APIRouter(prefix="/rag", tags=["rag"])


def get_rag_service() -> RAGService:
    """Construct the configured embeddings, vector store, and answer chain."""
    if not os.getenv("OPENAI_API_KEY"):
        raise AssistantModelError("OPENAI_API_KEY is not configured")
    embeddings = OpenAIEmbeddings(model=settings.embedding_model)
    model = ChatOpenAI(
        model=settings.openai_model,
        max_retries=2,
        timeout=30,
        use_responses_api=True,
    )
    repository = RAGRepository(
        settings.faiss_index_path, embeddings, settings.embedding_model
    )
    return RAGService(
        repository,
        model,
        settings.rag_chunk_size,
        settings.rag_chunk_overlap,
        settings.rag_top_k,
    )


@router.post("/documents", response_model=IngestionResponse)
def upload_documents(
    files: list[UploadFile], service: RAGService = Depends(get_rag_service)
) -> IngestionResponse:
    """Validate and index one or more SOP PDF uploads."""
    if not files:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "At least one PDF is required")
    payloads: list[tuple[str, bytes]] = []
    for upload in files:
        if upload.content_type not in {"application/pdf", "application/octet-stream"}:
            raise HTTPException(
                status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                f"{upload.filename or 'upload'} is not a PDF",
            )
        content = upload.file.read(settings.max_pdf_bytes + 1)
        if len(content) > settings.max_pdf_bytes:
            raise HTTPException(
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                f"{upload.filename or 'upload'} exceeds the PDF size limit",
            )
        payloads.append((upload.filename or "document.pdf", content))
    try:
        result = service.ingest(payloads)
    except InvalidPDF as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    return IngestionResponse.model_validate(result)


@router.post("/ask", response_model=RAGResponse)
def ask_sop(
    request: RAGQuestion, service: RAGService = Depends(get_rag_service)
) -> RAGResponse:
    """Answer a question from the nearest indexed SOP passages."""
    return RAGResponse.model_validate(service.ask(request.question))

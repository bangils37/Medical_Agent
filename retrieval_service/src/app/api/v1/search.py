# retrieval_service/src/app/api/v1/search.py
# -*- coding: utf-8 -*-
"""
Module cung cấp endpoint `/search`.
"""

import logging
from fastapi import APIRouter, Request

from retrieval_service.src.app.log.logging_config import setup_logging
from retrieval_service.src.app.services.search_service import SearchService
from retrieval_service.src.app.schemas.search_schema import SearchRequest, SearchResponse

setup_logging()
logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/search", response_model=SearchResponse)
async def search(req: SearchRequest, request: Request) -> SearchResponse:
    """Thực hiện tìm kiếm dựa trên query do client gửi lên.

    Args:
        req (SearchRequest): Request body chứa thông tin query và tham số tìm kiếm.
        request (Request): Request hiện tại, dùng để truy xuất `app.state`.

    Returns:
        SearchResponse: Kết quả tìm kiếm bao gồm danh sách tài liệu và metadata.
    """
    # Gọi search service từ app.state
    search_service: SearchService = request.app.state.search_service

    if search_service:
        return await search_service.search(req)

    # Trả về dữ liệu mock nếu SearchService chưa được khởi tạo
    logger.warning("SearchService chưa được khởi tạo. Trả về kết quả mock.")
    return SearchResponse(
        query=req.q,
        results=[],
        meta={"warning": "SearchService not initialized."},
    )

# retrieval_service/src/app/pipeline/chunker/chunker_runner.py
# -*- coding: utf-8 -*-
"""
Module để chạy chunking tài liệu markdown thành các đoạn nhỏ hơn (chunks)
dựa trên cấu trúc heading.
Sử dụng HeadingChunker để thực hiện chunking.
"""

import argparse
import json
import logging
import os
import hashlib
from datetime import datetime
from typing import List, Dict

from retrieval_service.src.app.pipeline.chunker.corpus import Chunk, parse_markdown_to_corpus
from retrieval_service.src.app.pipeline.chunker.heading_chunker import HeadingChunker
from retrieval_service.src.app.log.logging_config import setup_logging
from retrieval_service.src.app.config import (
    CHUNK_SIZE,
    MAX_HEADING_LEVELS,
    MAX_ROW_WORDS,
    CHUNKING_SCOPE,
    DOCUMENTS_DIR,
    CHUNKS_DIR,
)

# ------------------------------
# Khởi tạo logging
# ------------------------------
setup_logging()
logger = logging.getLogger(__name__)


def _read_document_file(document_dir: str, doc_id: str) -> str:
    """Đọc file markdown document_dir/doc/<doc_id>.md.

    Args:
        document_dir (str): Thư mục chứa tài liệu.
        doc_id (str): ID tài liệu.

    Returns:
        str: Nội dung file markdown.

    Raises:
        FileNotFoundError: Nếu file không tồn tại.
        Exception: Các lỗi IO khác.
    """
    doc_path = os.path.normpath(os.path.join(document_dir, "doc", f"{doc_id}.md"))
    logger.debug("Đọc file markdown tại: %s", os.path.abspath(doc_path))
    with open(doc_path, "r", encoding="utf-8") as fh:
        return fh.read()


def chunking(
    document_dir: str,
    chunk_dir: str,
    doc_id: str,
    L: int = CHUNK_SIZE,
    max_row_words: int = MAX_ROW_WORDS,
) -> bool:
    """Chunking một document markdown và lưu ra chunks + metadata.

    Args:
        document_dir (str): Thư mục chứa document gốc.
        chunk_dir (str): Thư mục lưu chunks.
        doc_id (str): ID tài liệu.
        L (int, optional): Kích thước chunk (tokens). Defaults to CHUNK_SIZE.
        max_row_words (int, optional): Số từ tối đa mỗi dòng. Defaults to MAX_ROW_WORDS.

    Returns:
        bool: True nếu thành công, False nếu có lỗi.
    """
    # ------------------------------
    # Chuẩn bị thư mục output
    # ------------------------------
    doc_out_dir = os.path.normpath(os.path.join(chunk_dir, "doc"))
    meta_out_dir = os.path.normpath(os.path.join(chunk_dir, "metadata"))
    os.makedirs(doc_out_dir, exist_ok=True)
    os.makedirs(meta_out_dir, exist_ok=True)

    # ------------------------------
    # Helper: tạo metadata cho 1 chunk
    # ------------------------------
    def metadata_for_chunk(chunk: Chunk, chunk_idx: int) -> Dict:
        metadata_filepath = os.path.normpath(os.path.join(document_dir, "metadata", f"{doc_id}.json"))
        doc_metadata = {}
        try:
            with open(metadata_filepath, "r", encoding="utf-8") as mf:
                doc_metadata = json.load(mf)
                logger.info("Tải metadata document từ: %s", os.path.abspath(metadata_filepath))
        except FileNotFoundError:
            logger.debug("Không tìm thấy metadata document: %s", os.path.abspath(metadata_filepath))
        except Exception as e:
            logger.warning("Lỗi đọc metadata document %s: %s", metadata_filepath, e)

        meta = dict(doc_metadata) if isinstance(doc_metadata, dict) else {}
        chunk_id = f"{doc_id}_chunk{chunk_idx+1:03d}"
        meta.update({
            "chunk_id": chunk_id,
            "doc_id": doc_id,
            "chunk_index": chunk_idx,
            "token_count": len(chunk.text.split()),
            "section_title": getattr(chunk, "main_heading", "") or "",
            "extracted_at": datetime.now().isoformat(),
            "embedding_model": "",
            "hash": hashlib.sha256(chunk.text.encode("utf-8")).hexdigest(),
        })
        return meta

    # ------------------------------
    # Helper: lưu chunk + metadata
    # ------------------------------
    def save_chunk_and_meta(chunk: Chunk, chunk_idx: int) -> None:
        chunk_filename = f"{doc_id}_chunk{chunk_idx+1:03d}.md"
        chunk_filepath = os.path.normpath(os.path.join(doc_out_dir, chunk_filename))
        with open(chunk_filepath, "w", encoding="utf-8") as cf:
            cf.write(chunk.text)
        logger.info("Saved chunk %d -> %s", chunk_idx+1, os.path.abspath(chunk_filepath))

        meta = metadata_for_chunk(chunk, chunk_idx)
        meta_filename = f"{doc_id}_chunk{chunk_idx+1:03d}.json"
        meta_filepath = os.path.normpath(os.path.join(meta_out_dir, meta_filename))
        with open(meta_filepath, "w", encoding="utf-8") as mf:
            json.dump(meta, mf, ensure_ascii=False, indent=2)
        logger.info("Saved chunk metadata %d -> %s", chunk_idx+1, os.path.abspath(meta_filepath))

    # ------------------------------
    # Thực thi chunking
    # ------------------------------
    try:
        md_text = _read_document_file(document_dir, doc_id)
    except Exception as e:
        logger.error("Không thể đọc file document %s: %s", doc_id, e)
        return False

    corpus = parse_markdown_to_corpus(md_text, max_row_words=max_row_words)
    chunker = HeadingChunker(corpus, L=L, max_heading_levels=MAX_HEADING_LEVELS)
    chunks = chunker.run()

    logger.info("Document %s -> %d chunks", doc_id, len(chunks))

    for i, chunk in enumerate(chunks):
        try:
            save_chunk_and_meta(chunk, i)
        except Exception as e:
            logger.error("Lỗi lưu chunk %s idx=%d: %s", doc_id, i, e)
            return False

    return True


def chunking_below_scope(
    scope: str = CHUNKING_SCOPE,
    L: int = CHUNK_SIZE,
    max_row_words: int = MAX_ROW_WORDS,
) -> None:
    """Chunking tất cả documents trong scope.

    Args:
        scope (str, optional): Tên scope (ví dụ: "all", "testing", "medical"). Defaults to CHUNKING_SCOPE.
        L (int, optional): Kích thước chunk (tokens). Defaults to CHUNK_SIZE.
        max_row_words (int, optional): Số từ tối đa mỗi dòng. Defaults to MAX_ROW_WORDS.
    """
    logger.info("Bắt đầu chunking scope=%s", scope)

    try:
        if scope == "all":
            scopes = [
                os.path.normpath(os.path.join(DOCUMENTS_DIR, d, "cleaned"))
                for d in os.listdir(DOCUMENTS_DIR)
                if os.path.isdir(os.path.join(DOCUMENTS_DIR, d))
            ]
        else:
            scopes = [os.path.normpath(os.path.join(DOCUMENTS_DIR, scope, "cleaned"))]
    except Exception as e:
        logger.error("Lỗi xác định scope documents: %s", e)
        return

    logger.info("Scopes được xử lý: %s", scopes)

    for doc_scope in scopes:
        # ------------------------------
        # Xác định chunk_scope từ doc_scope
        # ------------------------------
        try:
            rel_parts = os.path.normpath(doc_scope).split(os.sep)
            if "documents" in rel_parts:
                doc_idx = rel_parts.index("documents")
                if len(rel_parts) > doc_idx + 1:
                    subdir = rel_parts[doc_idx + 1]
                else:
                    subdir = ""
            else:
                subdir = rel_parts[-2] if len(rel_parts) >= 2 else ""
        except Exception:
            subdir = ""

        chunk_scope = os.path.normpath(os.path.join(CHUNKS_DIR, subdir))
        os.makedirs(chunk_scope, exist_ok=True)

        src_doc_dir = os.path.normpath(os.path.join(doc_scope, "doc"))
        logger.info(
            "Xử lý thư mục documents: %s -> chunk dir: %s",
            os.path.abspath(src_doc_dir),
            os.path.abspath(chunk_scope),
        )

        if not os.path.isdir(src_doc_dir):
            logger.warning("Bỏ qua (không tồn tại): %s", os.path.abspath(src_doc_dir))
            continue

        # ------------------------------
        # Lặp qua từng document
        # ------------------------------
        for filename in os.listdir(src_doc_dir):
            if not filename.endswith(".md"):
                continue
            doc_id = filename[:-3]
            logger.info("Chunking doc_id: %s", doc_id)
            success = chunking(
                document_dir=doc_scope,
                chunk_dir=chunk_scope,
                doc_id=doc_id,
                L=L,
                max_row_words=max_row_words,
            )
            if success:
                logger.info("Chunking doc_id %s thành công", doc_id)
            else:
                logger.error("Chunking doc_id %s thất bại", doc_id)


def run():
    """Hàm chạy chunking theo scope mặc định."""
    chunking_below_scope()


def main() -> None:
    """Entry point khi chạy trực tiếp."""
    run()


if __name__ == "__main__":
    main()

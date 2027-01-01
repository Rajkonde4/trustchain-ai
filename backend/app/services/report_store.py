from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class ReportStoreError(RuntimeError):
    """Raised when a report storage operation fails."""


@dataclass(frozen=True)
class StoredReportObject:
    key: str
    content_type: str = "application/pdf"
    size_bytes: int = 0


class ReportStore(Protocol):
    def put_bytes(self, key: str, data: bytes, content_type: str = "application/pdf") -> StoredReportObject: ...
    def get_bytes(self, key: str) -> bytes: ...
    def exists(self, key: str) -> bool: ...
    def delete(self, key: str) -> None: ...


class MemoryReportStore:
    def __init__(self) -> None:
        self._objects: dict[str, tuple[bytes, str]] = {}

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/pdf") -> StoredReportObject:
        norm = _normalize_key(key)
        self._objects[norm] = (bytes(data), content_type)
        return StoredReportObject(key=norm, content_type=content_type, size_bytes=len(data))

    def get_bytes(self, key: str) -> bytes:
        norm = _normalize_key(key)
        if norm not in self._objects:
            raise FileNotFoundError(norm)
        return self._objects[norm][0]

    def exists(self, key: str) -> bool:
        return _normalize_key(key) in self._objects

    def delete(self, key: str) -> None:
        self._objects.pop(_normalize_key(key), None)


class LocalReportStore:
    def __init__(self, base_dir: str | Path) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, key: str) -> Path:
        norm = _normalize_key(key)
        candidate = (self.base_dir / norm).resolve()
        if candidate != self.base_dir and self.base_dir not in candidate.parents:
            raise ReportStoreError("Invalid report key path")
        return candidate

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/pdf") -> StoredReportObject:
        path = self._resolve_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = path.with_suffix(f"{path.suffix}.tmp")
        tmp_path.write_bytes(data)
        os.replace(tmp_path, path)
        return StoredReportObject(key=_normalize_key(key), content_type=content_type, size_bytes=len(data))

    def get_bytes(self, key: str) -> bytes:
        return self._resolve_path(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self._resolve_path(key).is_file()

    def delete(self, key: str) -> None:
        path = self._resolve_path(key)
        if path.exists():
            path.unlink()


class S3ReportStore:
    """S3-compatible object store (AWS S3, Cloudflare R2, MinIO)."""

    def __init__(
        self,
        bucket: str,
        region: str | None = None,
        endpoint_url: str | None = None,
        prefix: str = "reports",
    ) -> None:
        if not bucket:
            raise ReportStoreError("REPORT_S3_BUCKET is required for s3 report store")
        try:
            import boto3  # type: ignore[import-not-found]
        except ImportError as exc:
            raise ReportStoreError("boto3 is required for S3ReportStore") from exc

        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self._client = boto3.client(
            "s3",
            region_name=region,
            endpoint_url=endpoint_url or None,
        )

    def _object_key(self, key: str) -> str:
        norm = _normalize_key(key)
        return f"{self.prefix}/{norm}" if self.prefix else norm

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/pdf") -> StoredReportObject:
        obj_key = self._object_key(key)
        self._client.put_object(
            Bucket=self.bucket,
            Key=obj_key,
            Body=data,
            ContentType=content_type,
        )
        return StoredReportObject(key=_normalize_key(key), content_type=content_type, size_bytes=len(data))

    def get_bytes(self, key: str) -> bytes:
        obj_key = self._object_key(key)
        resp = self._client.get_object(Bucket=self.bucket, Key=obj_key)
        return resp["Body"].read()

    def exists(self, key: str) -> bool:
        obj_key = self._object_key(key)
        try:
            self._client.head_object(Bucket=self.bucket, Key=obj_key)
            return True
        except Exception:
            return False

    def delete(self, key: str) -> None:
        obj_key = self._object_key(key)
        self._client.delete_object(Bucket=self.bucket, Key=obj_key)


def _normalize_key(key: str) -> str:
    cleaned = key.replace("\\", "/").lstrip("/")
    if not cleaned or ".." in Path(cleaned).parts:
        raise ReportStoreError("Invalid report storage key")
    return cleaned


_store_singleton: ReportStore | None = None


def get_report_store(reports_dir: str | Path = "reports") -> ReportStore:
    global _store_singleton
    backend = (os.getenv("REPORT_STORE_BACKEND") or "local").strip().lower()
    if backend == "memory":
        if not isinstance(_store_singleton, MemoryReportStore):
            _store_singleton = MemoryReportStore()
        return _store_singleton
    if backend == "s3":
        if not isinstance(_store_singleton, S3ReportStore):
            _store_singleton = S3ReportStore(
                bucket=(os.getenv("REPORT_S3_BUCKET") or "").strip(),
                region=(os.getenv("REPORT_S3_REGION") or os.getenv("AWS_REGION") or "").strip() or None,
                endpoint_url=(os.getenv("REPORT_S3_ENDPOINT_URL") or "").strip() or None,
                prefix=(os.getenv("REPORT_S3_PREFIX") or "reports").strip(),
            )
        return _store_singleton
    return LocalReportStore(reports_dir)
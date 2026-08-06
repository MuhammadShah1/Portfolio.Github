"""Extractor that pulls paginated JSON records from a REST API."""

from __future__ import annotations

import logging
from typing import Any

import requests

from etl_pipeline.exceptions import ExtractionError
from etl_pipeline.extract.base import extractor_registry
from etl_pipeline.retry import retry

logger = logging.getLogger(__name__)


@extractor_registry.register("api")
class ApiExtractor:
    """Fetches records from a paginated JSON REST API.

    The API is expected to return a JSON object shaped like::

        {"results": [...], "next_page": <int-or-null>}

    ``results_key`` and ``next_page_key`` are configurable to adapt to
    other paginated API shapes without code changes.
    """

    def __init__(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        results_key: str = "results",
        next_page_key: str = "next_page",
        page_param: str = "page",
        max_pages: int = 100,
        timeout: float = 10.0,
        max_attempts: int = 3,
        retry_base_delay: float = 0.5,
    ) -> None:
        self.url = url
        self.params = dict(params or {})
        self.headers = headers or {}
        self.results_key = results_key
        self.next_page_key = next_page_key
        self.page_param = page_param
        self.max_pages = max_pages
        self.timeout = timeout
        self._get = retry(
            max_attempts=max_attempts,
            base_delay=retry_base_delay,
            exceptions=(requests.RequestException,),
        )(self._get_page)

    def _get_page(self, page: int | None) -> dict[str, Any]:
        params = dict(self.params)
        if page is not None:
            params[self.page_param] = page
        response = requests.get(
            self.url, params=params, headers=self.headers, timeout=self.timeout
        )
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        return payload

    def extract(self) -> list[dict[str, Any]]:
        logger.info("Extracting records from API: %s", self.url)
        records: list[dict[str, Any]] = []
        page: int | None = None

        for _ in range(self.max_pages):
            try:
                payload = self._get(page)
            except requests.RequestException as exc:
                raise ExtractionError(f"API request to {self.url} failed: {exc}") from exc

            page_records = payload.get(self.results_key, [])
            if not isinstance(page_records, list):
                raise ExtractionError(
                    f"Expected list at key '{self.results_key}', got {type(page_records)!r}"
                )
            records.extend(page_records)

            page = payload.get(self.next_page_key)
            if page is None:
                break
        else:
            logger.warning(
                "Stopped after max_pages=%d without exhausting pagination", self.max_pages
            )

        logger.info("Extracted %d record(s) from %s", len(records), self.url)
        return records

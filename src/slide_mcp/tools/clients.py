"""Slide clients: the MSP's end-customers/sites onboarded in Slide."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from ..api_client import SlideAPIError, SlideClient
from ..errors import envelope, from_slide_error, not_configured
from ..responses import clamp_limit, dump, list_result


def _shape_client(item: dict[str, Any]) -> dict[str, Any]:
    return {"client_id": item.get("client_id"), "name": item.get("name")}


def register(mcp: FastMCP, client_factory: Callable[[], SlideClient | None]) -> None:
    @mcp.tool(
        description=(
            "List the MSP's end-customers/sites onboarded in Slide.\n"
            "Args: limit (max 50, default 10), offset for pagination."
        ),
        annotations=ToolAnnotations(readOnlyHint=True, idempotentHint=True),
    )
    async def slide_list_clients(limit: int = 10, offset: int = 0) -> str:
        client = client_factory()
        if client is None:
            return not_configured("Slide API key is not available for this request")
        try:
            raw = await client.list_clients(
                limit=clamp_limit(limit), offset=max(0, offset)
            )
        except SlideAPIError as exc:
            return from_slide_error(exc)
        finally:
            await client.aclose()
        return list_result(raw, shape=_shape_client)

    @mcp.tool(
        annotations=ToolAnnotations(
            readOnlyHint=True, destructiveHint=False, idempotentHint=True
        ),
        meta={"category": "clients", "tags": ["customers", "summary"]},
    )
    async def slide_get_client(
        client_id: Annotated[
            str,
            Field(
                pattern=r"^c_[a-z0-9]{12}$",
                description="Client ID from slide_list_clients.",
            ),
        ],
        offset: Annotated[
            int,
            Field(
                ge=0,
                le=2147483647,
                strict=True,
                description="Offset of the visible client page.",
            ),
        ] = 0,
    ) -> str:
        """Return a client's ID and name when the list page and client details agree."""
        client = client_factory()
        if client is None:
            return not_configured("Slide API key is not available for this request")
        missing = envelope("not_found", "Client unavailable")
        try:
            page = await client.list_clients(limit=50, offset=offset)
            rows = page.get("data") if isinstance(page, dict) else None
            if not isinstance(rows, list):
                return missing
            matches = [
                x
                for x in rows[:50]
                if isinstance(x, dict) and x.get("client_id") == client_id
            ]
            if len(matches) != 1 or not isinstance(matches[0].get("name"), str):
                return missing
            detail = await client.get_client(client_id)
            if not isinstance(detail, dict) or _shape_client(detail) != _shape_client(
                matches[0]
            ):
                return missing
            return dump(_shape_client(detail))
        except SlideAPIError as exc:
            return from_slide_error(exc)
        finally:
            await client.aclose()

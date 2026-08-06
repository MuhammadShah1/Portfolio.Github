from fastapi import APIRouter

from app.schemas import ToolSchemaRead
from app.tools import default_registry

router = APIRouter(prefix="/api", tags=["tools"])


@router.get("/tools", response_model=list[ToolSchemaRead])
def list_tools() -> list[ToolSchemaRead]:
    return [
        ToolSchemaRead(name=t.name, description=t.description, input_schema=t.input_schema)
        for t in default_registry.list_tools()
    ]

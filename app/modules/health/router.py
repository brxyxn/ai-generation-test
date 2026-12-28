from importlib.metadata import PackageNotFoundError, version

from fastapi import APIRouter

from app.core.config import SettingsDep
from app.modules.health.schemas import HealthResponse

router = APIRouter(tags=["health"])


def _app_version() -> str:
    try:
        return version("app")
    except PackageNotFoundError:
        return "0.0.0"


@router.get("/health", response_model=HealthResponse)
async def health(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(
        status="ok",
        version=_app_version(),
        environment=settings.environment,
    )

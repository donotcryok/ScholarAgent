# Routers module
from app.routers.papers import router as papers_router
from app.routers.citations import router as citations_router
from app.routers.sync import router as sync_router
from app.routers.dashboard import router as dashboard_router
from app.routers.ai_agent import router as ai_agent_router
from app.routers.settings import router as settings_router
from app.routers.scholars import router as scholars_router
from app.routers.categories import router as categories_router
from app.routers.export import router as export_router
from app.routers.system import router as system_router  # v6.2.0 新增
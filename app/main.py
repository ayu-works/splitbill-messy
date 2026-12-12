from fastapi import FastAPI

from app.exceptions import install_handlers
from app.routes_expenses import router as expenses_router
from app.routes_groups import router as groups_router


def create_app() -> FastAPI:
    application = FastAPI(title="SplitBill")
    application.include_router(groups_router)
    application.include_router(expenses_router)
    install_handlers(application)
    return application

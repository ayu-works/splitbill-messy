from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


async def _not_found(request: Request, exc: LookupError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "Group not found."})


async def _invalid(request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": f"Invalid {exc}."})


def install_handlers(app: FastAPI) -> None:
    app.add_exception_handler(LookupError, _not_found)
    app.add_exception_handler(ValueError, _invalid)

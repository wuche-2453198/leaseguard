"""One composition root. Standalone modes deliberately skip sibling business imports."""

import os
from contextlib import ExitStack, asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import get_args

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .errors import DomainError
from .samples import PHOTO, ROOT, fixture, seed, seed_names
from .schema import Case, Info, Mode, Problem
from .store import Store, read_case


def create_app(mode: Mode = "all", db: Path | None = None, *, stub_review: bool = False) -> FastAPI:
    if mode not in get_args(Mode):
        raise ValueError("LG_MODE must be a, b, c or all")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        with ExitStack() as stack:
            base = ROOT / ".data"
            if db is None and os.getenv("LG_E2E") == "1":
                base = Path(stack.enter_context(TemporaryDirectory()))
            app.state.store = Store(
                db or base / ("backend.sqlite3" if stub_review else f"{mode}.sqlite3")
            )
            stack.callback(app.state.store.engine.dispose)
            yield

    app = FastAPI(
        title="LeaseGuard",
        version="0.1.0",
        lifespan=lifespan,
        description="本机合成数据 PoC。不要输入真实合同或个人信息。",
    )
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )

    @app.exception_handler(DomainError)
    async def error(request: Request, exc: DomainError):
        return JSONResponse(
            status_code=exc.status, content={"code": exc.code, "message": exc.message}
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={"code": "invalid", "message": "请求字段或类型不符合接口约定。"},
        )

    api = APIRouter(prefix="/api/v1", responses={n: {"model": Problem} for n in (404, 409, 422)})

    @api.get("/info")
    def info() -> Info:
        return Info(
            mode=mode,
            inventories={
                key: {k: row[k] for k in ("text", "label", "goal")}
                for key, row in fixture("item-samples.json").items()
            }
            if mode == "all"
            else {},
            seeds=seed_names(mode),
            examples={
                **{k: v["text"] for k, v in fixture("review.json").items()},
                **({"conflict": fixture("agent-fixture.json")["text"]} if mode == "all" else {}),
            }
            if mode in ("a", "all")
            else {},
        )

    @api.get("/cases/{case_id}")
    def get_case(case_id: str, request: Request) -> Case:
        with request.app.state.store.engine.connect() as conn:
            return read_case(conn, case_id)

    if mode in ("b", "c"):

        @api.post("/samples/{name}", status_code=201)
        def sample(name: str, request: Request) -> Case:
            """独立模式填入合成上游结果，联调模式不挂载。"""
            return seed(request.app.state.store, mode, name)

    if mode in ("all", "a"):
        from .review.api import router as review
        from .review.service import fixture_review, review_text

        app.state.reviewer = fixture_review if stub_review else review_text
        app.state.stub_review = stub_review
        app.state.with_agent = mode == "all"
        api.include_router(review)
        if mode == "all":
            from .review.actions import router as actions

            api.include_router(actions)
    if mode in ("all", "b"):
        from .ledger.api import router as ledger

        api.include_router(ledger)

        @api.get(
            "/sample-photo",
            response_class=FileResponse,
            responses={
                200: {"content": {"image/jpeg": {"schema": {"type": "string", "format": "binary"}}}}
            },
        )
        def photo():
            return FileResponse(PHOTO, media_type="image/jpeg")

    if mode in ("all", "c"):
        from .materials.api import router as materials

        api.include_router(materials)
    app.include_router(api)
    return app


def factory():
    return create_app(os.getenv("LG_MODE", "all"))


def backend():
    app = create_app(stub_review=True)
    app.title = "LeaseGuard · 后端独立开发"
    app.description = "审查使用固定样例。先 GET /api/v1/info，从 examples 选一段原文提交。其他接口使用真实本地服务。"
    return app

from __future__ import annotations

import hmac
import json
import re
import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import storage
from .config import settings
from .db import get_db
from .models import (
    AuditEvent,
    Case,
    CaseAccess,
    ConsentRecord,
    StoredFile,
    User,
    UserSession,
)
from .security import (
    as_utc,
    hash_password,
    new_token,
    secret_hash,
    session_duration,
    utcnow,
    verify_password,
)

PHONE_RE = re.compile(r"^1[3-9]\d{9}$")
USERNAME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_.-]{2,31}$")
STAFF_ROLES = {"counsel", "operator", "admin"}
ROLE_LABELS = {
    "tenant": "租客",
    "counsel": "法律顾问",
    "operator": "运营标注员",
    "admin": "系统管理员",
}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TenantRegister(StrictModel):
    phone: str
    display_name: str = Field(min_length=2, max_length=40)
    password: str = Field(min_length=8, max_length=128)
    consent_version: str = Field(min_length=1, max_length=32)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not PHONE_RE.fullmatch(value):
            raise ValueError("请输入中国大陆 11 位手机号")
        return value

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("称呼至少需要 2 个字符")
        return cleaned


class AccountLogin(StrictModel):
    account: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("account")
    @classmethod
    def validate_account(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("请输入手机号或用户名")
        return cleaned


class StaffCreate(StrictModel):
    username: str
    display_name: str = Field(min_length=2, max_length=40)
    role: Literal["counsel", "operator", "admin"]
    password: str = Field(min_length=12, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        if not USERNAME_RE.fullmatch(value):
            raise ValueError("用户名需为 3 至 32 位字母、数字或 . _ -，并以字母开头")
        return value.lower()


class StaffPatch(StrictModel):
    role: Literal["counsel", "operator", "admin"] | None = None
    status: Literal["active", "disabled"] | None = None


class StaffPasswordReset(StrictModel):
    password: str = Field(min_length=12, max_length=128)


class CaseCreate(StrictModel):
    title: str = Field(min_length=2, max_length=160)
    state: dict[str, Any]


class CaseUpdate(StrictModel):
    title: str = Field(min_length=2, max_length=160)
    state: dict[str, Any]
    revision: int = Field(ge=1)


@dataclass
class AuthContext:
    user: User
    session: UserSession


def audit(
    db: Session,
    actor: User | None,
    actor_role: str,
    action: str,
    resource_type: str | None = None,
    resource_id: str | None = None,
    detail: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor_user_id=actor.id if actor else None,
            actor_role=actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            detail=detail or {},
        )
    )


def public_user(user: User) -> dict:
    return {
        "id": str(user.id),
        "phone": user.phone,
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
        "role_label": ROLE_LABELS[user.role],
        "status": user.status,
    }


def create_session(db: Session, response: Response, user: User) -> tuple[str, UserSession]:
    token = new_token()
    csrf = new_token()
    now = utcnow()
    session = UserSession(
        user_id=user.id,
        token_hash=secret_hash(token),
        csrf_token=csrf,
        expires_at=now + session_duration(user.role),
    )
    db.add(session)
    db.flush()
    response.set_cookie(
        key=settings.session_cookie,
        value=token,
        httponly=True,
        secure=not settings.is_development,
        samesite="lax",
        max_age=int(session_duration(user.role).total_seconds()),
        path="/",
    )
    return csrf, session


def current_auth(request: Request, db: Session = Depends(get_db)) -> AuthContext:
    token = request.cookies.get(settings.session_cookie)
    if not token:
        raise HTTPException(status_code=401, detail="请先登录")
    session = db.scalar(select(UserSession).where(UserSession.token_hash == secret_hash(token)))
    if not session or session.revoked_at or as_utc(session.expires_at) <= utcnow():
        raise HTTPException(status_code=401, detail="会话已失效，请重新登录")
    user = db.get(User, session.user_id)
    if not user or user.status != "active":
        raise HTTPException(status_code=401, detail="账号不可用")
    session.last_seen_at = utcnow()
    return AuthContext(user=user, session=session)


def optional_auth(request: Request, db: Session = Depends(get_db)) -> AuthContext | None:
    token = request.cookies.get(settings.session_cookie)
    if not token:
        return None
    session = db.scalar(select(UserSession).where(UserSession.token_hash == secret_hash(token)))
    if not session or session.revoked_at or as_utc(session.expires_at) <= utcnow():
        return None
    user = db.get(User, session.user_id)
    if not user or user.status != "active":
        return None
    return AuthContext(user=user, session=session)


def require_csrf(
    context: AuthContext = Depends(current_auth),
    csrf: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> AuthContext:
    if not csrf or not hmac.compare_digest(csrf, context.session.csrf_token):
        raise HTTPException(status_code=403, detail="CSRF 校验失败")
    return context


def require_roles(*roles: str, csrf: bool = True):
    guard = require_csrf if csrf else current_auth

    def dependency(context: AuthContext = Depends(guard)) -> AuthContext:
        if context.user.role not in roles:
            raise HTTPException(status_code=403, detail="当前角色无权执行此操作")
        return context

    return dependency


def issue_staff_account(
    db: Session,
    username: str,
    display_name: str,
    role: str,
    password: str,
    created_by: User | None,
) -> User:
    username = username.lower()
    if role not in STAFF_ROLES:
        raise HTTPException(status_code=422, detail="只能发放工作人员账号")
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(status_code=422, detail="用户名格式错误")
    existing = db.scalar(select(User).where(User.username == username))
    if existing:
        raise HTTPException(status_code=409, detail="用户名已存在")
    user = User(
        username=username,
        display_name=display_name,
        role=role,
        password_hash=hash_password(password),
        status="active",
    )
    db.add(user)
    db.flush()
    audit(
        db,
        created_by,
        created_by.role if created_by else "system",
        "发放工作人员账号",
        "user",
        str(user.id),
        {"role": role, "username": username},
    )
    return user


def reset_staff_password(
    db: Session,
    user: User,
    password: str,
    actor: User | None,
    source: str,
) -> int:
    user.password_hash = hash_password(password)
    now = utcnow()
    sessions = db.scalars(
        select(UserSession).where(
            UserSession.user_id == user.id,
            UserSession.revoked_at.is_(None),
        )
    ).all()
    for session in sessions:
        session.revoked_at = now
    audit(
        db,
        actor,
        actor.role if actor else "system",
        "重置工作人员密码",
        "user",
        str(user.id),
        {"source": source},
    )
    return len(sessions)


app = FastAPI(title="LeaseGuard API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.app_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(select(1))
    return {"status": "ok", "database": "postgresql"}


@app.post("/api/auth/register", status_code=201)
def register_tenant(payload: TenantRegister, response: Response, db: Session = Depends(get_db)) -> dict:
    existing = db.scalar(select(User).where(User.phone == payload.phone))
    if existing:
        raise HTTPException(status_code=409, detail="该手机号已经注册")
    user = User(
        phone=payload.phone,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
        role="tenant",
        status="active",
    )
    db.add(user)
    db.flush()
    db.add(ConsentRecord(user_id=user.id, version=payload.consent_version))
    csrf, _ = create_session(db, response, user)
    audit(db, user, "tenant", "注册租客账号", "user", str(user.id), {"role": "tenant", "method": "phone_password"})
    audit(db, user, "tenant", "登录", "user", str(user.id), {"method": "password"})
    db.commit()
    return {"authenticated": True, "user": public_user(user), "csrf_token": csrf}


@app.post("/api/auth/login")
def login_account(payload: AccountLogin, response: Response, db: Session = Depends(get_db)) -> dict:
    matches = db.scalars(
        select(User)
        .where(or_(User.phone == payload.account, User.username == payload.account.lower()))
        .limit(2)
    ).all()
    if len(matches) != 1:
        raise HTTPException(status_code=401, detail="账号或密码不正确")
    user = matches[0]
    if user.status == "disabled":
        raise HTTPException(status_code=403, detail="账号已停用")
    if user.status != "active" or not user.password_hash:
        raise HTTPException(status_code=403, detail="账号不可用")
    if user.locked_until and as_utc(user.locked_until) > utcnow():
        raise HTTPException(status_code=429, detail="登录尝试过多，请稍后再试")
    if not verify_password(payload.password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            user.locked_until = utcnow() + timedelta(minutes=15)
            user.failed_login_attempts = 0
        db.commit()
        raise HTTPException(status_code=401, detail="账号或密码不正确")
    user.failed_login_attempts = 0
    user.locked_until = None
    csrf, _ = create_session(db, response, user)
    audit(
        db,
        user,
        user.role,
        "登录",
        "user",
        str(user.id),
        {"method": "password"},
    )
    db.commit()
    return {"authenticated": True, "user": public_user(user), "csrf_token": csrf}


@app.get("/api/auth/me")
def me(context: AuthContext | None = Depends(optional_auth)) -> dict:
    if context is None:
        return {"authenticated": False, "user": None, "csrf_token": None}
    return {
        "authenticated": True,
        "user": public_user(context.user),
        "csrf_token": context.session.csrf_token,
    }


@app.post("/api/auth/logout")
def logout(
    response: Response,
    context: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> dict:
    context.session.revoked_at = utcnow()
    audit(db, context.user, context.user.role, "退出登录", "user", str(context.user.id))
    db.commit()
    response.delete_cookie(settings.session_cookie, path="/")
    return {"logged_out": True}


@app.get("/api/admin/staff-accounts")
def list_staff(
    context: AuthContext = Depends(require_roles("admin", csrf=False)),
    db: Session = Depends(get_db),
) -> list[dict]:
    users = db.scalars(select(User).where(User.role.in_(STAFF_ROLES)).order_by(User.created_at)).all()
    return [public_user(user) for user in users]


@app.post("/api/admin/staff-accounts", status_code=201)
def create_staff(
    payload: StaffCreate,
    context: AuthContext = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    user = issue_staff_account(
        db,
        payload.username,
        payload.display_name,
        payload.role,
        payload.password,
        context.user,
    )
    db.commit()
    return {"user": public_user(user)}


@app.patch("/api/admin/staff-accounts/{user_id}")
def patch_staff(
    user_id: uuid.UUID,
    payload: StaffPatch,
    context: AuthContext = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    user = db.get(User, user_id)
    if not user or user.role == "tenant":
        raise HTTPException(status_code=404, detail="工作人员账号不存在")
    if user.id == context.user.id and payload.status == "disabled":
        raise HTTPException(status_code=400, detail="不能停用当前管理员账号")
    changed: dict[str, Any] = {}
    if payload.role and payload.role != user.role:
        changed["role"] = {"from": user.role, "to": payload.role}
        user.role = payload.role
    if payload.status and payload.status != user.status:
        if payload.status == "active" and not user.password_hash:
            raise HTTPException(status_code=422, detail="该账号尚未设置密码，不能启用")
        changed["status"] = {"from": user.status, "to": payload.status}
        user.status = payload.status
        if payload.status == "disabled":
            sessions = db.scalars(select(UserSession).where(UserSession.user_id == user.id)).all()
            for item in sessions:
                item.revoked_at = item.revoked_at or utcnow()
    if changed:
        audit(db, context.user, "admin", "变更工作人员账号", "user", str(user.id), changed)
        db.commit()
    return {"user": public_user(user)}


@app.post("/api/admin/staff-accounts/{user_id}/reset-password")
def reset_staff_password_api(
    user_id: uuid.UUID,
    payload: StaffPasswordReset,
    context: AuthContext = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    user = db.get(User, user_id)
    if not user or user.role not in STAFF_ROLES:
        raise HTTPException(status_code=404, detail="工作人员账号不存在")
    reset_staff_password(db, user, payload.password, context.user, "admin_api")
    db.commit()
    return {"reset": True, "user": public_user(user)}


def accessible_cases(db: Session, user: User) -> list[tuple[Case, str]]:
    if user.role == "tenant":
        rows = db.scalars(select(Case).where(Case.owner_id == user.id).order_by(Case.updated_at.desc())).all()
        return [(row, "owner") for row in rows]
    if user.role == "counsel":
        access_rows = db.execute(
            select(Case, CaseAccess.access_level)
            .join(CaseAccess, CaseAccess.case_id == Case.id)
            .where(CaseAccess.user_id == user.id)
            .order_by(Case.updated_at.desc())
        ).all()
        return [(row[0], row[1]) for row in access_rows]
    return []


def case_payload(case: Case) -> dict:
    return {
        "id": str(case.id),
        "title": case.title,
        "state": case.state,
        "revision": case.revision,
        "created_at": case.created_at.isoformat(),
        "updated_at": case.updated_at.isoformat(),
    }


def get_accessible_case(
    db: Session,
    user: User,
    case_id: uuid.UUID,
) -> tuple[Case, str]:
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="案件不存在")
    if case.owner_id == user.id and user.role == "tenant":
        return case, "owner"
    if user.role == "counsel":
        access = db.scalar(
            select(CaseAccess).where(CaseAccess.case_id == case.id, CaseAccess.user_id == user.id)
        )
        if access:
            return case, access.access_level
    audit(db, user, user.role, "拒绝案件访问", "case", str(case.id))
    db.commit()
    raise HTTPException(status_code=403, detail="无权访问该案件")


@app.get("/api/cases")
def list_cases(
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict]:
    return [
        {**case_payload(case), "access": access}
        for case, access in accessible_cases(db, context.user)
    ]


@app.post("/api/cases", status_code=201)
def create_case(
    payload: CaseCreate,
    context: AuthContext = Depends(require_roles("tenant")),
    db: Session = Depends(get_db),
) -> dict:
    if len(json.dumps(payload.state, ensure_ascii=False).encode()) > 1_000_000:
        raise HTTPException(status_code=413, detail="案件内容超过原型存储上限")
    title = payload.title.strip()
    duplicate = db.scalar(
        select(Case.id).where(Case.owner_id == context.user.id, Case.title == title).limit(1)
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="已有同名案件，请换一个名称以便区分")
    case = Case(owner_id=context.user.id, title=title, state=payload.state, revision=1)
    db.add(case)
    db.flush()
    audit(db, context.user, "tenant", "创建案件", "case", str(case.id))
    db.commit()
    db.refresh(case)
    return case_payload(case)


@app.get("/api/cases/{case_id}")
def read_case(
    case_id: uuid.UUID,
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> dict:
    case, access = get_accessible_case(db, context.user, case_id)
    audit(db, context.user, context.user.role, "读取案件", "case", str(case.id))
    db.commit()
    return {**case_payload(case), "access": access}


def counsel_only_handoff_changed(old: dict, new: dict) -> bool:
    ignored = {"handoff", "audit"}
    return all(old.get(key) == new.get(key) for key in set(old) | set(new) if key not in ignored)


@app.put("/api/cases/{case_id}")
def update_case(
    case_id: uuid.UUID,
    payload: CaseUpdate,
    context: AuthContext = Depends(require_roles("tenant", "counsel")),
    db: Session = Depends(get_db),
) -> dict:
    case, access = get_accessible_case(db, context.user, case_id)
    if payload.revision != case.revision:
        raise HTTPException(status_code=409, detail="案件已在其他页面更新，请重新加载后再试")
    if len(json.dumps(payload.state, ensure_ascii=False).encode()) > 1_000_000:
        raise HTTPException(status_code=413, detail="案件内容超过原型存储上限")
    if context.user.role == "counsel":
        if access != "counsel_review" or not counsel_only_handoff_changed(case.state, payload.state):
            raise HTTPException(status_code=403, detail="顾问只能回填授权任务的人工交接内容")
    elif context.user.role != "tenant":
        raise HTTPException(status_code=403, detail="当前角色不能修改案件")
    case.title = payload.title.strip()
    case.state = payload.state
    case.revision += 1
    audit(db, context.user, context.user.role, "更新案件", "case", str(case.id), {"revision": case.revision})
    db.commit()
    db.refresh(case)
    return case_payload(case)


@app.delete("/api/cases/{case_id}")
def delete_case(
    case_id: uuid.UUID,
    context: AuthContext = Depends(require_roles("tenant")),
    db: Session = Depends(get_db),
) -> dict:
    case = db.get(Case, case_id)
    if not case or case.owner_id != context.user.id:
        raise HTTPException(status_code=404, detail="案件不存在")
    files = db.scalars(select(StoredFile).where(StoredFile.case_id == case.id)).all()
    storage_keys = {file.storage_key for file in files}
    audit(
        db,
        context.user,
        context.user.role,
        "删除案件",
        "case",
        str(case.id),
        {"title": case.title},
    )
    db.delete(case)
    db.flush()
    remaining_keys = (
        set(db.scalars(select(StoredFile.storage_key).where(StoredFile.storage_key.in_(storage_keys))).all())
        if storage_keys
        else set()
    )
    db.commit()
    for key in storage_keys - remaining_keys:
        try:
            storage.delete_file(key)
        except OSError:
            pass
    return {"deleted": True, "case_id": str(case_id)}


@app.get("/api/audit")
def list_audit(
    context: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(200)
    if context.user.role != "admin":
        query = query.where(AuditEvent.actor_user_id == context.user.id)
    events = db.scalars(query).all()
    return [
        {
            "id": item.id,
            "actor_role": item.actor_role,
            "action": item.action,
            "resource_type": item.resource_type,
            "resource_id": item.resource_id,
            "detail": item.detail,
            "created_at": item.created_at.isoformat(),
        }
        for item in events
    ]


from .mvp_api import router as mvp_router

app.include_router(mvp_router)

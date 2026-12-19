"""Local PoC store. Keep each check + write under one SQLite writer reservation."""

from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import Column, LargeBinary, MetaData, String, Table, Text, create_engine, select
from sqlalchemy.engine import URL, Connection

from .errors import DomainError
from .schema import Case, Packet

metadata = MetaData()
cases = Table(
    "cases",
    metadata,
    Column("id", String, primary_key=True),
    Column("data", Text, nullable=False),
    Column("photo", LargeBinary),
    Column("digest", String),
    Column("archive_key", String),
)
packets = Table(
    "packets",
    metadata,
    Column("id", String, primary_key=True),
    Column("case_id", String, nullable=False),
    Column("data", Text, nullable=False),
    Column("release_id", String, unique=True),
)


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(
            URL.create("sqlite", database=str(path)),
            connect_args={"check_same_thread": False, "timeout": 8},
        )
        metadata.create_all(self.engine)

    @contextmanager
    def transaction(self):
        with self.engine.connect() as conn:
            conn.exec_driver_sql("BEGIN IMMEDIATE")
            yield conn
            conn.commit()

    def add(self, case: Case, **fields) -> Case:
        with self.transaction() as conn:
            conn.execute(
                cases.insert().values(id=case.review.caseId, data=case.model_dump_json(), **fields)
            )
        return case


def read_case(conn: Connection, case_id: str) -> Case:
    data = conn.scalar(select(cases.c.data).where(cases.c.id == case_id))
    if data is None:
        raise DomainError("not_found", "找不到案件，请检查运行模式和编号。", 404)
    return Case.model_validate_json(data)


def save_case(conn: Connection, case: Case, **fields) -> Case:
    conn.execute(
        cases.update()
        .where(cases.c.id == case.review.caseId)
        .values(data=case.model_dump_json(), **fields)
    )
    return case


def read_packet(conn: Connection, case_id: str, packet_id: str):
    row = conn.execute(
        select(packets).where(packets.c.id == packet_id, packets.c.case_id == case_id)
    ).one_or_none()
    if row is None:
        raise DomainError("not_found", "没有找到本案的材料。", 404)
    return Packet.model_validate_json(row.data), row.release_id

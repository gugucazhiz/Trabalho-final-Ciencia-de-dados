"""Relatos de estudantes: "fui aprovado / fui reprovado" numa disciplina de um docente.

NÃO entram no score do ranking. Servem só para consulta e filtro.
Anônimos: cada navegador/celular envia um identificador aleatório (X-Dispositivo) e guardamos apenas
o hash dele com um sal secreto; o IP também só é guardado como hash, para o limite de envios.
Um relato por dispositivo, docente e disciplina; enviar de novo troca o anterior.
"""
from __future__ import annotations

import hashlib
import os
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy import (Column, DateTime, Integer, MetaData, String, Table, UniqueConstraint, create_engine,
                        delete, func, select)
from sqlalchemy.engine import Engine

RESULTADOS = ("APROVADO", "REPROVADO")
LIMITE_POR_HORA_IP = int(os.environ.get("RELATOS_LIMITE_HORA_IP", "30"))
LIMITE_POR_HORA_DISPOSITIVO = int(os.environ.get("RELATOS_LIMITE_HORA_DISPOSITIVO", "20"))
_UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")

metadata = MetaData()
relatos = Table(
    "relatos_aprovacao",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("siape", String(16), nullable=False, index=True),
    Column("id_componente", String(32), nullable=False),
    Column("resultado", String(10), nullable=False),
    Column("dispositivo_hash", String(64), nullable=False),
    Column("ip_hash", String(64), nullable=False, index=True),
    Column("criado_em", DateTime(timezone=True), nullable=False),
    Column("atualizado_em", DateTime(timezone=True), nullable=False, index=True),
    UniqueConstraint("siape", "id_componente", "dispositivo_hash", name="uq_relato_dispositivo"),
)


class LimiteExcedido(Exception):
    pass


def dispositivo_valido(token: str | None) -> bool:
    return bool(token and _UUID.match(token))


def _url_banco() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url and os.environ.get("RENDER"):
        # No Render o disco é apagado a cada deploy: um SQLite ali perderia os relatos em silêncio
        raise RuntimeError("DATABASE_URL não configurada no Render; relatos desativados")
    if not url:
        return "sqlite:///" + os.path.join(os.path.dirname(__file__), "..", "relatos-dev.db")
    # Supabase/Render entregam postgres:// ou postgresql://; o driver é o psycopg 3
    return re.sub(r"^postgres(ql)?(\+\w+)?://", "postgresql+psycopg://", url)


def criar_engine(url: str | None = None) -> Engine:
    url = url or _url_banco()
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    # O pooler do Supabase em modo transação (porta 6543) não aceita prepared statements
    return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2,
                         connect_args={"prepare_threshold": None})


def _agregado(aprovados: int, reprovados: int) -> dict:
    total = aprovados + reprovados
    return {"aprovados": aprovados, "reprovados": reprovados, "total": total,
            "taxa_aprovacao": round(100 * aprovados / total, 1) if total else None}


VAZIO = _agregado(0, 0)


@dataclass
class Relatos:
    engine: Engine
    sal: str
    _cache: dict | None = None
    _cache_em: float = 0.0
    _lock: threading.Lock = field(default_factory=threading.Lock)
    ttl: float = 30.0

    @classmethod
    def iniciar(cls, url: str | None = None) -> "Relatos":
        engine = criar_engine(url)
        metadata.create_all(engine)
        return cls(engine=engine, sal=os.environ.get("RELATOS_SAL", "sal-de-desenvolvimento"))

    def _hash(self, valor: str) -> str:
        return hashlib.sha256(f"{self.sal}:{valor}".encode()).hexdigest()

    # ------------------------------------------------------------ leitura
    def resumo_por_docente(self) -> dict[str, dict]:
        """{siape: agregado geral}, com cache curto (invalidado a cada envio)."""
        with self._lock:
            if self._cache is not None and time.monotonic() - self._cache_em < self.ttl:
                return self._cache
        q = (select(relatos.c.siape, relatos.c.resultado, func.count())
             .group_by(relatos.c.siape, relatos.c.resultado))
        cont: dict[str, list[int]] = {}
        with self.engine.connect() as c:
            for siape, res, n in c.execute(q):
                cont.setdefault(siape, [0, 0])[0 if res == "APROVADO" else 1] += n
        resumo = {s: _agregado(a, r) for s, (a, r) in cont.items()}
        with self._lock:
            self._cache, self._cache_em = resumo, time.monotonic()
        return resumo

    def por_disciplina(self, siape: str) -> dict[str, dict]:
        q = (select(relatos.c.id_componente, relatos.c.resultado, func.count())
             .where(relatos.c.siape == siape).group_by(relatos.c.id_componente, relatos.c.resultado))
        cont: dict[str, list[int]] = {}
        with self.engine.connect() as c:
            for idc, res, n in c.execute(q):
                cont.setdefault(idc, [0, 0])[0 if res == "APROVADO" else 1] += n
        return {k: _agregado(a, r) for k, (a, r) in cont.items()}

    def meus(self, siape: str, dispositivo: str | None) -> dict[str, str]:
        if not dispositivo_valido(dispositivo):
            return {}
        q = select(relatos.c.id_componente, relatos.c.resultado).where(
            relatos.c.siape == siape, relatos.c.dispositivo_hash == self._hash(dispositivo))
        with self.engine.connect() as c:
            return {idc: res for idc, res in c.execute(q)}

    # ------------------------------------------------------------ escrita
    def registrar(self, siape: str, id_componente: str, resultado: str, dispositivo: str, ip: str) -> None:
        agora = datetime.now(timezone.utc)
        h_disp, h_ip = self._hash(dispositivo), self._hash(f"ip:{ip}")
        desde = agora - timedelta(hours=1)
        with self.engine.begin() as c:
            por_ip = c.execute(select(func.count()).select_from(relatos)
                               .where(relatos.c.ip_hash == h_ip, relatos.c.atualizado_em >= desde)).scalar_one()
            por_disp = c.execute(select(func.count()).select_from(relatos)
                                 .where(relatos.c.dispositivo_hash == h_disp, relatos.c.atualizado_em >= desde)).scalar_one()
            if por_ip >= LIMITE_POR_HORA_IP or por_disp >= LIMITE_POR_HORA_DISPOSITIVO:
                raise LimiteExcedido()
            existente = c.execute(select(relatos.c.id).where(
                relatos.c.siape == siape, relatos.c.id_componente == id_componente,
                relatos.c.dispositivo_hash == h_disp)).scalar_one_or_none()
            if existente is None:
                c.execute(relatos.insert().values(siape=siape, id_componente=id_componente, resultado=resultado,
                                                  dispositivo_hash=h_disp, ip_hash=h_ip, criado_em=agora,
                                                  atualizado_em=agora))
            else:
                c.execute(relatos.update().where(relatos.c.id == existente)
                          .values(resultado=resultado, ip_hash=h_ip, atualizado_em=agora))
        self._invalidar()

    def remover(self, siape: str, id_componente: str, dispositivo: str) -> bool:
        with self.engine.begin() as c:
            n = c.execute(delete(relatos).where(
                relatos.c.siape == siape, relatos.c.id_componente == id_componente,
                relatos.c.dispositivo_hash == self._hash(dispositivo))).rowcount
        self._invalidar()
        return n > 0

    def _invalidar(self) -> None:
        with self._lock:
            self._cache = None

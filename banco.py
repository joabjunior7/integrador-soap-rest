import sqlite3
from contextlib import contextmanager
from datetime import datetime
from config import DB_PATH


@contextmanager
def conectar():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def iniciar_banco():
    with conectar() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS registros_integracao (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_iso TEXT NOT NULL UNIQUE,
                nome_pais TEXT NOT NULL,
                moeda TEXT,
                status TEXT NOT NULL,
                tentativas INTEGER NOT NULL DEFAULT 1,
                mensagem TEXT,
                atualizado_em TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS execucoes_robo (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                inicio TEXT NOT NULL,
                fim TEXT NOT NULL,
                total_lidos INTEGER NOT NULL,
                sucessos INTEGER NOT NULL,
                erros_negocio INTEGER NOT NULL,
                erros_sistema INTEGER NOT NULL,
                ignorados_duplicidade INTEGER NOT NULL
            )
            """
        )
        conn.commit()


def ja_processado_com_sucesso(codigo_iso: str) -> bool:
    with conectar() as conn:
        cur = conn.execute(
            "SELECT 1 FROM registros_integracao WHERE codigo_iso = ? AND status = 'SUCESSO'",
            (codigo_iso,),
        )
        return cur.fetchone() is not None


def salvar_registro(
    codigo_iso: str,
    nome_pais: str,
    moeda: str,
    status: str,
    tentativas: int,
    mensagem: str = "",
):
    agora = datetime.now().isoformat(timespec="seconds")
    with conectar() as conn:
        conn.execute(
            """
            INSERT INTO registros_integracao (codigo_iso, nome_pais, moeda, status, tentativas, mensagem, atualizado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(codigo_iso) DO UPDATE SET
                nome_pais = excluded.nome_pais,
                moeda = excluded.moeda,
                status = excluded.status,
                tentativas = excluded.tentativas,
                mensagem = excluded.mensagem,
                atualizado_em = excluded.atualizado_em
            """,
            (codigo_iso, nome_pais, moeda, status, tentativas, mensagem, agora),
        )
        conn.commit()


def registrar_execucao(
    inicio: str,
    fim: str,
    total_lidos: int,
    sucessos: int,
    erros_negocio: int,
    erros_sistema: int,
    ignorados_duplicidade: int,
):
    with conectar() as conn:
        conn.execute(
            """
            INSERT INTO execucoes_robo (
                inicio, fim, total_lidos, sucessos, erros_negocio, erros_sistema, ignorados_duplicidade
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (inicio, fim, total_lidos, sucessos, erros_negocio, erros_sistema, ignorados_duplicidade),
        )
        conn.commit()

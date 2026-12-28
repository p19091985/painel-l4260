"""Preferências e histórico do usuário. Um arquivo por conta, sem caminhos dos PDFs."""

import json
import os
import sqlite3
from pathlib import Path


def local():
    raiz = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
    if not raiz.is_absolute():
        raiz = Path.home() / ".local/share"
    return raiz / "painel-l4260" / "perfis.sqlite3"


def validar(nome, opcoes):
    if (
        not isinstance(nome, str)
        or not nome.strip()
        or len(nome) > 80
        or not nome.isprintable()
    ):
        raise ValueError("Use um nome de perfil entre 1 e 80 caracteres.")
    if (
        not isinstance(opcoes, dict)
        or not opcoes
        or len(opcoes) > 40
        or not all(
            isinstance(k, str)
            and isinstance(v, str)
            and k.isprintable()
            and v.isprintable()
            and 0 < len(k) <= 60
            and len(v) <= 160
            for k, v in opcoes.items()
        )
    ):
        raise ValueError("O formato das opções do perfil é inválido.")
    return nome.strip(), opcoes


class Repositorio:
    def __init__(self, caminho=None):
        arquivo = Path(caminho or local())
        arquivo.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(arquivo)
        arquivo.chmod(0o600)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS perfis(
              nome TEXT PRIMARY KEY COLLATE NOCASE, opcoes TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS preferencias(chave TEXT PRIMARY KEY, valor TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS historico(
              id INTEGER PRIMARY KEY, data TEXT DEFAULT CURRENT_TIMESTAMP,
              fila TEXT NOT NULL, trabalho INTEGER NOT NULL, evento TEXT NOT NULL
            );
        """)

    def fechar(self):
        self.db.close()

    def definir(self, chave, valor):
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO preferencias VALUES (?,?)",
                (chave, json.dumps(valor, ensure_ascii=False)),
            )

    def ler(self, chave, padrao=None):
        linha = self.db.execute(
            "SELECT valor FROM preferencias WHERE chave=?", (chave,)
        ).fetchone()
        return json.loads(linha[0]) if linha else padrao

    def nomes(self):
        return [
            linha[0]
            for linha in self.db.execute("SELECT nome FROM perfis ORDER BY nome")
        ]

    def abrir(self, nome):
        linha = self.db.execute(
            "SELECT opcoes FROM perfis WHERE nome=?", (nome,)
        ).fetchone()
        if not linha:
            raise ValueError("Selecione um perfil disponível.")
        return json.loads(linha[0])

    def salvar(self, nome, opcoes, anterior=None):
        nome, opcoes = validar(nome, opcoes)
        dados = json.dumps(opcoes, ensure_ascii=False)
        try:
            with self.db:
                if anterior is None:
                    self.db.execute("INSERT INTO perfis VALUES (?,?)", (nome, dados))
                else:
                    gravado = self.db.execute(
                        "UPDATE perfis SET nome=?,opcoes=? WHERE nome=?",
                        (nome, dados, anterior),
                    )
                    if not gravado.rowcount:
                        raise ValueError("O perfil original não existe.")
        except sqlite3.IntegrityError as exc:
            raise ValueError("O nome do perfil já está em uso.") from exc
        return nome

    def iniciar(self, iniciais):
        if self.ler("iniciado"):
            return
        with self.db:
            for nome, opcoes in iniciais.items():
                validar(nome, opcoes)
                self.db.execute(
                    "INSERT OR IGNORE INTO perfis VALUES (?,?)",
                    (nome, json.dumps(opcoes, ensure_ascii=False)),
                )
            self.db.execute("INSERT INTO preferencias VALUES ('iniciado','true')")

    def excluir(self, nome):
        with self.db:
            self.db.execute("DELETE FROM perfis WHERE nome=?", (nome,))

    def exportar(self, nome, arquivo):
        conteudo = {"versao": 1, "nome": nome, "opcoes": self.abrir(nome)}
        Path(arquivo).write_text(
            json.dumps(conteudo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    @staticmethod
    def importar(arquivo):
        with open(arquivo, "rb") as f:
            dados = f.read(65537)
        if len(dados) > 65536:
            raise ValueError("O perfil ultrapassa 64 KiB.")
        try:
            conteudo = json.loads(dados)
            if not isinstance(conteudo, dict) or conteudo.get("versao") != 1:
                raise ValueError
            return validar(conteudo["nome"], conteudo["opcoes"])
        except (KeyError, ValueError, RecursionError) as exc:
            raise ValueError(
                "Selecione um perfil JSON exportado pelo Painel L4260."
            ) from exc

    def registrar(self, fila, trabalho, evento):
        with self.db:
            self.db.execute(
                "INSERT INTO historico(fila,trabalho,evento) VALUES (?,?,?)",
                (fila, trabalho, evento),
            )
            self.db.execute(
                "DELETE FROM historico WHERE id <= (SELECT MAX(id)-500 FROM historico)"
            )

    def historico(self, fila):
        return self.db.execute(
            """SELECT strftime('%d/%m/%Y %H:%M',data,'localtime'),trabalho,evento
                                FROM historico WHERE fila=? ORDER BY id DESC LIMIT 100""",
            (fila,),
        ).fetchall()

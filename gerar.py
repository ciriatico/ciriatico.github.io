# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "jinja2==3.1.6",
#   "markdown-it-py==4.4.0",
#   "mdit-py-plugins==0.8.0",
#   "pyyaml==6.0.5",
# ]
# ///
"""Gera o site em _site/.

uv run gerar.py            gera o site como ele é publicado
uv run gerar.py --servir   mostra em http://localhost:8000, com os rascunhos
"""

import argparse
import html
import re
import shutil
import threading
import unicodedata
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from markupsafe import Markup
from mdit_py_plugins.anchors import anchors_plugin
from mdit_py_plugins.footnote import footnote_plugin

# O domínio também está configurado em Settings > Pages, no GitHub.
ENDERECO = "https://ciriatico.page"

# Ordem do seletor de línguas e do menu de seções.
LINGUAS = ["pt", "en", "ru"]
SECOES = ["inicio", "eu", "trajetoria", "publicacoes", "projetos", "escritos", "links"]

# Pasta dentro de escritos/<língua>/ -> tipo do texto.
TIPOS = {"tecnicos": "tecnico", "pessoais": "pessoal"}

# Quantos textos de cada tipo a página Escritos mostra. Passou disso, o tipo ganha
# uma página com a lista completa, separada por ano.
RECENTES = 10

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ / "_site"


class Erro(Exception):
    """Problema num arquivo do site, com mensagem para quem está escrevendo."""


# --- leitura dos arquivos ---


def ler(arquivo):
    """Separa o cabeçalho opcional (entre ---) do corpo."""
    # utf-8-sig: o Bloco de Notas às vezes põe uma marca invisível no começo.
    conteudo = arquivo.read_text(encoding="utf-8-sig")
    achado = re.match(r"---\n(.*?)^---[ \t]*(?:\n|\Z)", conteudo, re.S | re.M)
    if not achado:
        return {}, conteudo
    try:
        cabecalho = yaml.safe_load(achado[1]) or {}
    except yaml.YAMLError as e:
        raise Erro(f"{arquivo.relative_to(RAIZ)}: cabeçalho inválido: {e}")
    if not isinstance(cabecalho, dict):
        raise Erro(f"{arquivo.relative_to(RAIZ)}: o cabeçalho deve ter linhas 'campo: valor'")
    return cabecalho, conteudo[achado.end():]


def separar_titulo(corpo):
    """A primeira linha com texto é o título; o resto é o corpo."""
    primeira, _, resto = corpo.strip().partition("\n")
    return primeira.strip(), resto


def para_endereco(nome):
    """'Meu Texto é' -> 'meu-texto-e'. Mantém o cirílico."""
    letras = []
    for letra in unicodedata.normalize("NFC", nome.lower()):
        if unicodedata.name(letra, "").startswith("LATIN"):
            letra = unicodedata.normalize("NFD", letra)[0]
        letras.append(letra)
    return re.sub(r"[\W_]+", "-", "".join(letras)).strip("-")


def ler_paginas():
    paginas = []
    for lingua in LINGUAS:
        for arquivo in sorted((RAIZ / "paginas" / lingua).glob("*.md")):
            cabecalho, corpo = ler(arquivo)
            # Comentários <!-- --> são anotações: não vão para o site.
            corpo = re.sub(r"<!--.*?-->", "", corpo, flags=re.S)
            caminho = f"/{lingua}/" if arquivo.stem == "index" else f"/{lingua}/{arquivo.stem}/"
            paginas.append({
                "arquivo": arquivo.relative_to(RAIZ),
                "lang": lingua,
                "ref": cabecalho.get("ref"),
                "titulo": cabecalho["title"],
                "descricao": cabecalho.get("description"),
                "modelo": cabecalho.get("layout", "pagina"),
                "escrito": False,
                "caminho": caminho,
                "url": quote(caminho),
                "conteudo": markdown(corpo, lingua),
            })
    return paginas


def ler_escritos(com_rascunhos):
    escritos = []
    pasta = RAIZ / "escritos"
    for arquivo in sorted(pasta.rglob("*")):
        if arquivo.is_dir() or arquivo.name.startswith("."):
            continue
        nome = arquivo.relative_to(RAIZ)
        partes = arquivo.relative_to(pasta).parts
        if len(partes) < 3 or partes[0] not in LINGUAS or partes[1] not in TIPOS:
            raise Erro(f"{nome}: os textos ficam em escritos/<{'|'.join(LINGUAS)}>/<{'|'.join(TIPOS)}>/")
        if arquivo.suffix not in (".md", ".txt"):
            raise Erro(f"{nome}: só arquivos .md e .txt")

        com_data = re.fullmatch(r"(\d{4}-\d{2}-\d{2})-(.+)", arquivo.stem)
        if not com_data and not com_rascunhos:
            continue
        try:
            dia = date.fromisoformat(com_data[1]) if com_data else date.today()
        except ValueError:
            raise Erro(f"{nome}: a data {com_data[1]} não existe")

        cabecalho, corpo = ler(arquivo)
        titulo, corpo = separar_titulo(corpo)
        if arquivo.suffix == ".md":
            if not titulo.startswith("# "):
                raise Erro(f"{nome}: a primeira linha deve ser o título, assim: # Título do texto")
            titulo = titulo[2:].strip()
        if not titulo:
            raise Erro(f"{nome}: o arquivo está vazio")

        lingua = partes[0]
        caminho = f"/{lingua}/{para_endereco(com_data[2] if com_data else arquivo.stem)}/"
        escritos.append({
            "arquivo": nome,
            "lang": lingua,
            "ref": cabecalho.get("ref"),
            "titulo": titulo,
            "descricao": cabecalho.get("description"),
            "modelo": "texto",
            "escrito": True,
            "tipo": TIPOS[partes[1]],
            "data": dia,
            "caminho": caminho,
            "url": quote(caminho),
            "conteudo": markdown(corpo, lingua) if arquivo.suffix == ".md" else texto_puro(corpo),
        })
    return sorted(escritos, key=lambda e: (e["data"], e["caminho"]), reverse=True)


# --- texto para HTML ---


def texto_puro(corpo):
    """.txt: linha em branco separa parágrafos, e as quebras de linha são mantidas."""
    paragrafos = re.split(r"\n\s*\n", corpo.strip("\n"))
    return Markup("\n".join(
        "<p>" + html.escape(p.strip()).replace("\n", "<br>\n") + "</p>" for p in paragrafos if p.strip()
    ))


def markdown(corpo, lingua):
    return Markup(MARKDOWN.render(corpo, {"voltar": I18N[lingua]["voltar"]}))


def criar_markdown():
    md = MarkdownIt("commonmark").enable("table").use(footnote_plugin).use(anchors_plugin, max_level=3)

    # As notas saem com as classes que o site.css espera.
    def numero(tokens, i):
        return tokens[i].meta["id"] + 1

    def chamada(self, tokens, i, options, env):
        n, vez = numero(tokens, i), tokens[i].meta.get("subId", 0)
        sufixo = f"-{vez}" if vez else ""
        return f'<sup id="chamada-{n}{sufixo}"><a class="footnote" href="#nota-{n}">{n}</a></sup>'

    def volta(self, tokens, i, options, env):
        n, vez = numero(tokens, i), tokens[i].meta.get("subId", 0)
        sufixo = f"-{vez}" if vez else ""
        return f' <a href="#chamada-{n}{sufixo}">{env["voltar"]}</a>'

    # Links para outros sites abrem em nova aba.
    def link(self, tokens, i, options, env):
        if tokens[i].attrGet("href").startswith(("http://", "https://")):
            tokens[i].attrSet("target", "_blank")
            tokens[i].attrSet("rel", "noopener")
        return self.renderToken(tokens, i, options, env)

    md.add_render_rule("link_open", link)
    md.add_render_rule("footnote_ref", chamada)
    md.add_render_rule("footnote_anchor", volta)
    md.add_render_rule("footnote_block_open", lambda *a: '<div class="footnotes">\n<ol>\n')
    md.add_render_rule("footnote_block_close", lambda *a: "</ol>\n</div>\n")
    md.add_render_rule("footnote_open", lambda self, t, i, o, e: f'<li id="nota-{numero(t, i)}">')
    return md


MARKDOWN = criar_markdown()
I18N = yaml.safe_load((RAIZ / "dados" / "i18n.yml").read_text(encoding="utf-8"))


# --- geração ---


def na_lingua(valor, lingua):
    """Nos dados, um campo pode ser um texto só ou ter uma versão por língua."""
    return valor[lingua] if isinstance(valor, dict) else valor


def conferir_enderecos(itens):
    vistos = {}
    for item in itens:
        outro = vistos.setdefault(item["caminho"], item["arquivo"])
        if outro != item["arquivo"]:
            raise Erro(f"{item['arquivo']} e {outro} teriam o mesmo endereço: {item['caminho']}")


def listas_completas(paginas, escritos):
    """Uma página por tipo de texto, só nas línguas em que ele passou de RECENTES."""
    listas = []
    for pagina in [p for p in paginas if p["ref"] == "escritos"]:
        lingua = pagina["lang"]
        for pasta, tipo in TIPOS.items():
            textos = [e for e in escritos if e["lang"] == lingua and e["tipo"] == tipo]
            if len(textos) <= RECENTES:
                continue
            caminho = f"{pagina['caminho']}{I18N[lingua]['pasta_' + pasta]}/"
            listas.append({
                **pagina,
                "ref": pasta,
                "titulo": I18N[lingua][pasta].capitalize(),
                "modelo": "todos",
                "caminho": caminho,
                "url": quote(caminho),
                "conteudo": "",
                "textos": textos,
            })
    return listas


def gerar(com_rascunhos=False):
    """Monta tudo na memória e só então troca o _site/, para um erro não apagar o que havia."""
    global I18N
    dados = {
        f.stem: yaml.safe_load(f.read_text(encoding="utf-8")) for f in (RAIZ / "dados").glob("*.yml")
    }
    I18N = dados["i18n"]
    paginas = ler_paginas()
    escritos = ler_escritos(com_rascunhos)
    paginas += listas_completas(paginas, escritos)
    conferir_enderecos(paginas + escritos)

    ambiente = Environment(
        loader=FileSystemLoader(RAIZ / "modelos"),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    ambiente.filters["em"] = na_lingua
    ambiente.globals.update(endereco=ENDERECO, linguas=LINGUAS, i18n=I18N, dados=dados, recentes=RECENTES)

    arquivos = {}
    for lingua in LINGUAS:
        secoes = {p["ref"]: p for p in paginas if p["lang"] == lingua}
        textos = [e for e in escritos if e["lang"] == lingua]
        comum = {
            "l": lingua,
            "t": I18N[lingua],
            "secoes": secoes,
            "menu": [secoes[s] for s in SECOES],
            "escritos": textos,
        }
        for item in [*secoes.values(), *textos]:
            irmas = escritos if item["escrito"] else paginas
            if item["ref"]:
                versoes = {p["lang"]: p for p in irmas if p["ref"] == item["ref"]}
            else:
                versoes = {lingua: item}
            anterior = None
            if item["escrito"]:
                anterior = next(iter(textos[textos.index(item) + 1:]), None)
            arquivos[item["caminho"] + "index.html"] = ambiente.get_template(item["modelo"] + ".html").render(
                **comum, pagina=item, versoes=versoes, anterior=anterior
            )
    arquivos["/index.html"] = ambiente.get_template("raiz.html").render(t=I18N[LINGUAS[0]], l=LINGUAS[0])

    shutil.rmtree(SAIDA, ignore_errors=True)
    shutil.copytree(RAIZ / "estaticos", SAIDA)
    for caminho, conteudo in arquivos.items():
        destino = SAIDA / caminho.lstrip("/")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(conteudo, encoding="utf-8")
    return len(escritos)


# --- ver localmente ---


class Servidor(SimpleHTTPRequestHandler):
    """Gera o site de novo a cada página aberta: basta salvar e recarregar."""

    trava = threading.Lock()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=SAIDA, **kwargs)

    def do_GET(self):
        with self.trava:
            if self.path.split("?")[0].endswith("/"):
                try:
                    gerar(com_rascunhos=True)
                except Exception as e:
                    return self.mostrar_erro(e)
            super().do_GET()

    def mostrar_erro(self, erro):
        print(f"erro: {erro}")
        corpo = f"<!doctype html><meta charset=utf-8><pre>{html.escape(f'{type(erro).__name__}: {erro}')}</pre>"
        self.send_response(500)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(corpo.encode())

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_request(self, *args):
        pass


def main():
    opcoes = argparse.ArgumentParser(description="Gera o site em _site/.")
    opcoes.add_argument("--servir", action="store_true", help="mostra o site localmente, com os rascunhos")
    opcoes.add_argument("--porta", type=int, default=8000)
    opcoes = opcoes.parse_args()

    if opcoes.servir:
        servidor = ThreadingHTTPServer(("127.0.0.1", opcoes.porta), Servidor)
        print(f"http://localhost:{opcoes.porta}  (Ctrl+C para parar)", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print()
        return
    try:
        total = gerar()
    except Erro as e:
        raise SystemExit(f"erro: {e}")
    print(f"_site/ gerado, com {total} escritos publicados")


if __name__ == "__main__":
    main()

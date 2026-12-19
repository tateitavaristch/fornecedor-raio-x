"""Conectores das bases públicas, com cache local e coleta educada.

Fontes:
- Cadastro de fornecedor: Compras.gov.br Dados Abertos
  (``/modulo-fornecedor/1_consultarFornecedor``), sem chave.
- Cadastro complementar (situação, abertura): BrasilAPI, espelho público
  dos dados abertos de CNPJ da Receita Federal, sem chave. Campos de
  pessoas (sócios/QSA, contatos) são descartados na origem: o dossiê só
  trabalha com pessoa jurídica.
- Contratos: PNCP, API pública de consulta (``/api/consulta/v1/contratos``),
  sem chave. A API do PNCP é lenta e oscila; por isso há cache e o modo
  ``--snapshot`` para filtrar um arquivo local previamente coletado.
- Sanções: Portal da Transparência (CGU), CEIS e CNEP. A API exige chave
  gratuita do cidadão (variável ``PORTAL_TRANSPARENCIA_API_KEY``). Sem
  chave, o conector lê um CSV de download em massa local ou devolve
  "não consultado" — nunca inventa ausência de sanção.

Toda resposta guarda fonte, URL e data de consulta. Nenhum conector emite
juízo: eles só trazem o registro público como publicado.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

USER_AGENT = "fornecedor-raio-x/0.1 (dados abertos; contato via GitHub)"
DEFAULT_CACHE = Path(".cache/fornecedor-raio-x")

# Campos de pessoa física que nunca entram no dossiê, mesmo publicados.
PERSONAL_FIELDS = {"qsa", "socios", "email", "telefone", "ddd_telefone_1",
                   "ddd_telefone_2", "ddd_fax"}


class SourceUnavailable(RuntimeError):
    """Fonte pública indisponível ou sem credencial; dossiê registra o fato."""


def _today() -> str:
    return date.today().isoformat()


def _fetch_json(url: str, cache_dir: Path | None, headers: dict | None = None,
                timeout: int = 60) -> tuple[object, str]:
    """GET JSON com cache local. Devolve (dados, origem: 'rede'|'cache')."""
    cache_file = None
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha256(url.encode()).hexdigest()[:24]
        cache_file = cache_dir / f"{key}.json"
        if cache_file.exists():
            return json.loads(cache_file.read_text(encoding="utf-8")), "cache"
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                      **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # rede, HTTP, JSON inválido: registrar, não quebrar
        raise SourceUnavailable(f"{url}: {exc}") from exc
    if cache_file is not None:
        cache_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data, "rede"


def _strip_personal(record: dict) -> dict:
    return {k: v for k, v in record.items() if k not in PERSONAL_FIELDS}


# ---------------------------------------------------------------- cadastro

def fetch_supplier_registry(cnpj: str, cache_dir: Path | None = DEFAULT_CACHE) -> dict:
    """Cadastro do fornecedor no Compras.gov.br Dados Abertos (sem chave)."""
    params = urllib.parse.urlencode(
        {"pagina": 1, "tamanhoPagina": 10, "ativo": "true", "cnpj": cnpj})
    url = ("https://dadosabertos.compras.gov.br/modulo-fornecedor/"
           f"1_consultarFornecedor?{params}")
    data, origin = _fetch_json(url, cache_dir)
    results = data.get("resultado", []) if isinstance(data, dict) else []
    record = next((r for r in results if str(r.get("cnpj")) == cnpj), None)
    return {
        "fonte": "Compras.gov.br — Dados Abertos (módulo fornecedor)",
        "url": url,
        "consultado_em": _today(),
        "origem": origin,
        "registro": _strip_personal(record) if record else None,
    }


def fetch_company_registry(cnpj: str, cache_dir: Path | None = DEFAULT_CACHE) -> dict:
    """Situação cadastral via BrasilAPI (dados abertos de CNPJ da Receita)."""
    url = f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}"
    data, origin = _fetch_json(url, cache_dir)
    keep = ["cnpj", "razao_social", "nome_fantasia", "descricao_situacao_cadastral",
            "data_situacao_cadastral", "data_inicio_atividade", "cnae_fiscal",
            "cnae_fiscal_descricao", "natureza_juridica", "porte", "uf",
            "municipio", "capital_social"]
    record = {k: data.get(k) for k in keep} if isinstance(data, dict) else None
    return {
        "fonte": "Receita Federal — dados abertos de CNPJ (via BrasilAPI)",
        "url": url,
        "consultado_em": _today(),
        "origem": origin,
        "registro": record,
    }


# ---------------------------------------------------------------- contratos

def fetch_contracts_pncp(cnpj: str, year: int,
                         cache_dir: Path | None = DEFAULT_CACHE) -> dict:
    """Contratos no PNCP filtrados pelo CNPJ do fornecedor, ano a ano.

    A API pública de consulta do PNCP não promete filtro por fornecedor em
    todas as versões; quando o parâmetro é ignorado, filtramos localmente
    por ``niFornecedor`` e declaramos isso no dossiê. Respostas são
    paginadas (máx. 50/página) e a API oscila: erro vira "não consultado".
    """
    contracts: list[dict] = []
    pages = 0
    for page in range(1, 21):  # teto de coleta educada: 20 páginas/ano
        params = urllib.parse.urlencode({
            "dataInicial": f"{year}0101", "dataFinal": f"{year}1231",
            "pagina": page, "tamanhoPagina": 50, "niFornecedor": cnpj})
        url = f"https://pncp.gov.br/api/consulta/v1/contratos?{params}"
        data, _ = _fetch_json(url, cache_dir)
        items = data.get("data", []) if isinstance(data, dict) else []
        pages += 1
        contracts.extend(i for i in items
                         if str(i.get("niFornecedor", "")).zfill(14) == cnpj)
        if not items or page >= int(data.get("totalPaginas", page)):
            break
    return {
        "fonte": "PNCP — Portal Nacional de Contratações Públicas (API de consulta)",
        "url": "https://pncp.gov.br/api/consulta/v1/contratos",
        "consultado_em": _today(),
        "ano": year,
        "paginas_coletadas": pages,
        "contratos": [_contract_summary(c) for c in contracts],
    }


def contracts_from_snapshot(cnpj: str, snapshot: Path) -> dict:
    """Filtra contratos de um arquivo local (JSON) já coletado do PNCP/Compras."""
    data = json.loads(Path(snapshot).read_text(encoding="utf-8"))
    items = data if isinstance(data, list) else data.get("data", data.get("resultado", []))
    contracts = [i for i in items
                 if str(i.get("niFornecedor", "")).zfill(14) == cnpj]
    return {
        "fonte": f"Snapshot local: {snapshot}",
        "url": None,
        "consultado_em": _today(),
        "contratos": [_contract_summary(c) for c in contracts],
    }


def _contract_summary(contract: dict) -> dict:
    org = contract.get("orgaoEntidade") or {}
    unit = contract.get("unidadeOrgao") or {}
    return {
        "numero_controle_pncp": contract.get("numeroControlePNCP"),
        "orgao": org.get("razaoSocial") or contract.get("nomeOrgao"),
        "orgao_cnpj": org.get("cnpj"),
        "unidade": unit.get("nomeUnidade"),
        "objeto": contract.get("objetoContrato"),
        "valor_global": contract.get("valorGlobal"),
        "vigencia_inicio": contract.get("dataVigenciaInicio"),
        "vigencia_fim": contract.get("dataVigenciaFim"),
        "data_assinatura": contract.get("dataAssinatura"),
    }


# ---------------------------------------------------------------- sanções

SANCTION_SOURCES = {
    "CEIS": "Cadastro Nacional de Empresas Inidôneas e Suspensas",
    "CNEP": "Cadastro Nacional de Empresas Punidas",
}


def fetch_sanctions(cnpj: str, cache_dir: Path | None = DEFAULT_CACHE,
                    api_key: str | None = None) -> dict:
    """Sanções CEIS/CNEP no Portal da Transparência (chave gratuita).

    Sem chave, levanta SourceUnavailable: o dossiê dirá "não consultado",
    o que é muito diferente de "sem sanções".
    """
    key = api_key or os.environ.get("PORTAL_TRANSPARENCIA_API_KEY")
    if not key:
        raise SourceUnavailable(
            "Portal da Transparência exige chave gratuita do cidadão; "
            "defina PORTAL_TRANSPARENCIA_API_KEY ou use --sancoes-csv")
    result: dict = {"fonte": "Portal da Transparência (CGU) — CEIS/CNEP",
                    "consultado_em": _today(), "cadastros": {}}
    for cadastro, endpoint in [("CEIS", "ceis"), ("CNEP", "cnep")]:
        params = urllib.parse.urlencode({"codigoSancionado": cnpj, "pagina": 1})
        url = f"https://api.portaldatransparencia.gov.br/api-de-dados/{endpoint}?{params}"
        data, origin = _fetch_json(url, cache_dir, headers={"chave-api-dados": key})
        records = data if isinstance(data, list) else []
        result["cadastros"][cadastro] = {
            "nome": SANCTION_SOURCES[cadastro], "url": url, "origem": origin,
            "registros": [_sanction_summary(r) for r in records],
        }
    return result


def sanctions_from_csv(cnpj: str, csv_path: Path, cadastro: str = "CEIS") -> dict:
    """Lê sanções de um CSV de download em massa do Portal da Transparência."""
    text = Path(csv_path).read_text(encoding="utf-8-sig", errors="replace")
    rows = list(csv.DictReader(io.StringIO(text), delimiter=";"))
    def row_cnpj(row: dict) -> str:
        for key, value in row.items():
            if "cnpj" in key.lower() or "cpf" in key.lower():
                return "".join(ch for ch in str(value) if ch.isdigit()).zfill(14)
        return ""
    records = [r for r in rows if row_cnpj(r) == cnpj]
    return {
        "fonte": f"Portal da Transparência (CGU) — download em massa {cadastro}",
        "consultado_em": _today(),
        "cadastros": {cadastro: {
            "nome": SANCTION_SOURCES.get(cadastro, cadastro),
            "url": str(csv_path), "origem": "arquivo local",
            "registros": records}},
    }


def _sanction_summary(record: dict) -> dict:
    """Escopo e vigência exatos: sanção não é banimento universal."""
    sancionado = record.get("sancionado") or {}
    return {
        "tipo_sancao": (record.get("tipoSancao") or {}).get("descricaoResumida"),
        "orgao_sancionador": (record.get("orgaoSancionador") or {}).get("nome"),
        "abrangencia": record.get("abrangencia"),
        "data_inicio": record.get("dataInicioSancao"),
        "data_fim": record.get("dataFimSancao"),
        "data_publicacao": record.get("dataPublicacaoSancao"),
        "fundamentacao_legal": record.get("fundamentacaoLegal"),
        "sancionado_cnpj": sancionado.get("codigoFormatado"),
    }

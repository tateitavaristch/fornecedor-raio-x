"""Montagem do dossiê: cruza as fontes pela chave conformada (CNPJ).

O dossiê é um retrato datado de registros públicos. Ele não emite
veredito: não diz "empresa limpa" nem "empresa corrupta". Ausência de
registro é ausência de registro naquela fonte, naquela data — não é
atestado. Sanção aparece com escopo e vigência exatos; sanção vencida
continua listada como histórica, sem destaque de vigente.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from . import connectors
from .cnpj import format_cnpj, normalize_cnpj


def build_dossier(cnpj: str, *, years: list[int] | None = None,
                  cache_dir: Path | None = connectors.DEFAULT_CACHE,
                  snapshot: Path | None = None,
                  sanctions_csv: Path | None = None,
                  offline_examples: dict | None = None) -> dict:
    """Monta o dossiê de um CNPJ. Fontes indisponíveis viram seção declarada."""
    digits = normalize_cnpj(cnpj)
    years = years or [date.today().year]
    dossier: dict = {
        "cnpj": digits,
        "cnpj_formatado": format_cnpj(digits),
        "gerado_em": date.today().isoformat(),
        "aviso": ("Dossiê de registros públicos, sem juízo de valor. "
                  "Ausência de registro não é atestado; sanção tem escopo "
                  "e vigência próprios. Confira sempre na fonte."),
        "secoes": {},
    }
    if offline_examples is not None:
        dossier["modo"] = "exemplo gravado (sem rede)"
        dossier["secoes"] = offline_examples
        return dossier
    dossier["modo"] = "consulta às bases públicas"

    dossier["secoes"]["cadastro_fornecedor"] = _section(
        lambda: connectors.fetch_supplier_registry(digits, cache_dir))
    dossier["secoes"]["cadastro_empresa"] = _section(
        lambda: connectors.fetch_company_registry(digits, cache_dir))

    if snapshot is not None:
        dossier["secoes"]["contratos"] = _section(
            lambda: connectors.contracts_from_snapshot(digits, snapshot))
    else:
        contracts, errors = [], []
        for year in years:
            try:
                block = connectors.fetch_contracts_pncp(digits, year, cache_dir)
                contracts.extend(block.pop("contratos"))
                dossier["secoes"].setdefault("contratos_meta", []).append(block)
            except connectors.SourceUnavailable as exc:
                errors.append({"ano": year, "erro": str(exc)})
        dossier["secoes"]["contratos"] = {
            "fonte": "PNCP — API pública de consulta",
            "consultado_em": date.today().isoformat(),
            "anos": years,
            "contratos": contracts,
            "erros": errors,
            "resumo": summarize_contracts(contracts),
        }

    if sanctions_csv is not None:
        dossier["secoes"]["sancoes"] = _section(
            lambda: connectors.sanctions_from_csv(digits, sanctions_csv))
    else:
        dossier["secoes"]["sancoes"] = _section(
            lambda: connectors.fetch_sanctions(digits, cache_dir))
    return dossier


def _section(fetch) -> dict:
    try:
        return fetch()
    except connectors.SourceUnavailable as exc:
        return {"status": "não consultado", "motivo": str(exc),
                "consultado_em": date.today().isoformat()}


def summarize_contracts(contracts: list[dict]) -> dict:
    """Agregados por órgão: contagem e soma de valores como publicados."""
    by_org: dict[str, dict] = {}
    total = 0.0
    for contract in contracts:
        org = contract.get("orgao") or "(órgão não informado)"
        value = contract.get("valor_global") or 0
        try:
            value = float(value)
        except (TypeError, ValueError):
            value = 0.0
        total += value
        entry = by_org.setdefault(org, {"orgao": org, "contratos": 0,
                                        "valor_total": 0.0})
        entry["contratos"] += 1
        entry["valor_total"] += value
    return {
        "total_contratos": len(contracts),
        "valor_total_publicado": round(total, 2),
        "por_orgao": sorted(by_org.values(),
                            key=lambda e: e["valor_total"], reverse=True),
    }


def sanction_status(record: dict, today: date | None = None) -> str:
    """'vigente', 'encerrada' ou 'sem vigência informada' — nunca veredito."""
    today = today or date.today()
    end = record.get("data_fim") or record.get("dataFimSancao")
    if not end:
        return "sem vigência informada na fonte"
    try:
        end_date = date.fromisoformat(str(end)[:10])
    except ValueError:
        return "sem vigência informada na fonte"
    return "vigente na data da consulta" if end_date >= today else "encerrada"

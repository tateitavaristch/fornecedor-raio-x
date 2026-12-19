"""Relatório Markdown do dossiê, com fonte e data em cada seção."""

from __future__ import annotations

from .dossier import sanction_status


def _money(value) -> str:
    try:
        return f"R$ {float(value):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return "—"


def render_markdown(dossier: dict) -> str:
    lines = [
        f"# Fornecedor Raio-X — {dossier['cnpj_formatado']}",
        "",
        f"> {dossier['aviso']}",
        "",
        f"- **Gerado em:** {dossier['gerado_em']}",
        f"- **Modo:** {dossier['modo']}",
        "",
    ]
    sections = dossier["secoes"]
    lines += _registry_section("Cadastro como fornecedor federal",
                               sections.get("cadastro_fornecedor"))
    lines += _registry_section("Cadastro da empresa (Receita Federal)",
                               sections.get("cadastro_empresa"))
    lines += _contracts_section(sections.get("contratos"))
    lines += _sanctions_section(sections.get("sancoes"))
    lines += [
        "## Como ler este dossiê",
        "",
        "- Cada seção cita a fonte e a data da consulta; o registro original",
        "  manda, este relatório é um retrato.",
        "- **Ausência de registro não é atestado** de idoneidade, e presença",
        "  de sanção não é veredito sobre a empresa: sanção tem órgão,",
        "  abrangência e vigência próprios, exibidos acima como publicados.",
        "- Valores de contrato são os valores globais publicados; aditivos e",
        "  execução podem ter mudado depois da consulta.",
        "",
    ]
    return "\n".join(lines)


def _source_line(section: dict) -> list[str]:
    if section.get("status") == "não consultado":
        return [f"**Não consultado.** {section.get('motivo', '')}", ""]
    line = f"Fonte: {section.get('fonte', '—')} · consultado em {section.get('consultado_em', '—')}"
    if section.get("url"):
        line += f" · {section['url']}"
    return [line, ""]


def _registry_section(title: str, section: dict | None) -> list[str]:
    lines = [f"## {title}", ""]
    if not section:
        return lines + ["Seção não gerada.", ""]
    lines += _source_line(section)
    record = section.get("registro")
    if section.get("status") == "não consultado":
        return lines
    if not record:
        return lines + ["Nenhum registro encontrado nesta fonte para o CNPJ.", ""]
    for key, value in record.items():
        if value in (None, "", []):
            continue
        lines.append(f"- **{key}:** {value}")
    return lines + [""]


def _contracts_section(section: dict | None) -> list[str]:
    lines = ["## Contratos públicos (PNCP)", ""]
    if not section:
        return lines + ["Seção não gerada.", ""]
    lines += _source_line(section)
    contracts = section.get("contratos", [])
    summary = section.get("resumo") or {}
    if summary:
        lines.append(f"- **Contratos no recorte:** {summary.get('total_contratos', 0)}")
        lines.append(f"- **Valor global somado (como publicado):** "
                     f"{_money(summary.get('valor_total_publicado'))}")
        for entry in summary.get("por_orgao", [])[:10]:
            lines.append(f"  - {entry['orgao']}: {entry['contratos']} contrato(s), "
                         f"{_money(entry['valor_total'])}")
        lines.append("")
    for error in section.get("erros", []):
        lines.append(f"> Ano {error['ano']}: fonte indisponível na consulta "
                     f"({error['erro']}). Recorte incompleto, declarado.")
    if section.get("erros"):
        lines.append("")
    if not contracts:
        lines += ["Nenhum contrato encontrado no recorte consultado. Isso não "
                  "prova que a empresa nunca contratou com o poder público: "
                  "o recorte é o período e a fonte acima.", ""]
        return lines
    lines += ["| Órgão | Objeto | Valor global | Vigência |",
              "|---|---|---:|---|"]
    for c in contracts:
        objeto = str(c.get("objeto") or "—").replace("|", "/")[:90]
        vigencia = f"{c.get('vigencia_inicio') or '—'} a {c.get('vigencia_fim') or '—'}"
        lines.append(f"| {c.get('orgao') or '—'} | {objeto} | "
                     f"{_money(c.get('valor_global'))} | {vigencia} |")
    return lines + [""]


def _sanctions_section(section: dict | None) -> list[str]:
    lines = ["## Sanções publicadas (CEIS/CNEP)", ""]
    if not section:
        return lines + ["Seção não gerada.", ""]
    lines += _source_line(section)
    if section.get("status") == "não consultado":
        lines += ["Sem esta consulta, **não** se pode afirmar que não há "
                  "sanções. Configure a chave gratuita do Portal da "
                  "Transparência ou informe um CSV de download em massa.", ""]
        return lines
    for cadastro, block in (section.get("cadastros") or {}).items():
        lines.append(f"### {cadastro} — {block.get('nome', '')}")
        lines.append("")
        records = block.get("registros", [])
        if not records:
            lines += ["Nenhum registro encontrado neste cadastro na data da "
                      "consulta. Ausência de registro não é atestado.", ""]
            continue
        for record in records:
            lines.append(f"- **{record.get('tipo_sancao') or 'Sanção'}** — "
                         f"órgão sancionador: {record.get('orgao_sancionador') or '—'}; "
                         f"abrangência: {record.get('abrangencia') or '—'}; "
                         f"vigência: {record.get('data_inicio') or '—'} a "
                         f"{record.get('data_fim') or '—'} "
                         f"({sanction_status(record)}); "
                         f"fundamentação: {record.get('fundamentacao_legal') or '—'}")
        lines.append("")
    return lines

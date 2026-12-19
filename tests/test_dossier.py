"""Testes sem rede: respostas gravadas e sintéticas."""

import json
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fornecedor_raio_x import build_dossier
from fornecedor_raio_x.cnpj import format_cnpj, normalize_cnpj
from fornecedor_raio_x.connectors import _sanction_summary, _strip_personal
from fornecedor_raio_x.dossier import sanction_status, summarize_contracts
from fornecedor_raio_x.report import render_markdown

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "respostas-gravadas.json"


class TestCnpj(unittest.TestCase):
    def test_normalize_and_format(self):
        self.assertEqual(normalize_cnpj("00.000.000/0001-91"), "00000000000191")
        self.assertEqual(format_cnpj("00000000000191"), "00.000.000/0001-91")

    def test_invalid_check_digit(self):
        with self.assertRaises(ValueError):
            normalize_cnpj("00000000000192")

    def test_rejects_cpf_length(self):
        with self.assertRaises(ValueError):
            normalize_cnpj("12345678901")


class TestDossierExample(unittest.TestCase):
    def setUp(self):
        examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))
        self.dossier = build_dossier("00000000000191", offline_examples=examples)

    def test_no_verdict_language(self):
        text = render_markdown(self.dossier).lower()
        for forbidden in ["empresa limpa", "empresa corrupta", "idônea", "inidônea"]:
            self.assertNotIn(forbidden, text.replace("não é atestado", ""))

    def test_absence_is_not_attestation(self):
        text = render_markdown(self.dossier)
        self.assertIn("Ausência de registro não é atestado", text)
        self.assertIn("Não consultado", text)

    def test_sources_and_dates_present(self):
        text = render_markdown(self.dossier)
        self.assertIn("Compras.gov.br", text)
        self.assertIn("2026-12-19", text)


class TestSanctions(unittest.TestCase):
    def test_status_by_vigencia(self):
        today = date(2026, 12, 19)
        self.assertEqual(sanction_status({"data_fim": "2027-01-01"}, today),
                         "vigente na data da consulta")
        self.assertEqual(sanction_status({"data_fim": "2020-01-01"}, today),
                         "encerrada")
        self.assertIn("sem vigência", sanction_status({}, today))

    def test_summary_keeps_scope(self):
        record = {"tipoSancao": {"descricaoResumida": "Impedimento"},
                  "orgaoSancionador": {"nome": "Órgão X"},
                  "abrangencia": "Esfera federal",
                  "dataInicioSancao": "2026-01-01", "dataFimSancao": "2028-01-01"}
        summary = _sanction_summary(record)
        self.assertEqual(summary["abrangencia"], "Esfera federal")
        self.assertEqual(summary["data_fim"], "2028-01-01")


class TestPrivacyAndSummary(unittest.TestCase):
    def test_personal_fields_stripped(self):
        record = {"cnpj": "1", "socios": [{"nome": "Pessoa"}], "email": "a@b.c",
                  "nomeRazaoSocialFornecedor": "Empresa"}
        cleaned = _strip_personal(record)
        self.assertNotIn("socios", cleaned)
        self.assertNotIn("email", cleaned)
        self.assertIn("nomeRazaoSocialFornecedor", cleaned)

    def test_contract_summary_by_org(self):
        contracts = [{"orgao": "A", "valor_global": 100},
                     {"orgao": "A", "valor_global": 50},
                     {"orgao": "B", "valor_global": "200"}]
        summary = summarize_contracts(contracts)
        self.assertEqual(summary["total_contratos"], 3)
        self.assertEqual(summary["valor_total_publicado"], 350.0)
        self.assertEqual(summary["por_orgao"][0]["orgao"], "B")


if __name__ == "__main__":
    unittest.main()

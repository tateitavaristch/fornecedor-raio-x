"""Validação e formatação de CNPJ (chave conformada do cruzamento)."""

import re


def normalize_cnpj(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")
    if len(digits) != 14:
        raise ValueError(f"CNPJ deve ter 14 dígitos; recebido: {value!r}")
    if digits == digits[0] * 14:
        raise ValueError("CNPJ com todos os dígitos iguais é inválido")
    if not _check_digits(digits):
        raise ValueError(f"Dígitos verificadores do CNPJ não conferem: {value!r}")
    return digits


def _check_digits(digits: str) -> bool:
    def digit(base: str, weights: list[int]) -> int:
        total = sum(int(d) * w for d, w in zip(base, weights))
        rest = total % 11
        return 0 if rest < 2 else 11 - rest

    first = digit(digits[:12], [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    second = digit(digits[:13], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    return first == int(digits[12]) and second == int(digits[13])


def format_cnpj(digits: str) -> str:
    return f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-{digits[12:]}"

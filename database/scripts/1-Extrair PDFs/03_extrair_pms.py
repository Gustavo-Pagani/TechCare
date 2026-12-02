"""Extrai a meta 3.1.1 do Plano Municipal de Saúde 2026–2029.

Uso: python 03_extrair_pms.py --pdf caminho/PMS.pdf --saida caminho/pms_indicadores_relevantes.csv
Requer pdfplumber. Mantém números com ponto de milhar, para tratamento na etapa 9.
"""
import argparse
import csv
import re
from pathlib import Path

import pdfplumber

ARQUIVO = "PMS_2026-2029_Campinas_Oficial_DIGISUS.pdf"
CAMPOS = ["numero_meta", "descricao_meta", "indicador", "linha_base",
          "ano_linha_base", "unidade_medida_linha_base", "meta_plano",
          "unidade_medida", "meta_2026", "meta_2027", "meta_2028",
          "meta_2029", "pagina", "fonte"]


def extrair(pdf):
    with pdfplumber.open(pdf) as documento:
        if len(documento.pages) < 2:
            raise ValueError("PMS inesperado: a página 2 não existe")
        texto = " ".join(documento.pages[1].extract_text(layout=True).split())
    inicio = texto.find("3.1.1 ")
    fim = texto.find("3.1.2 ", inicio)
    if inicio < 0 or fim < 0:
        raise ValueError("Meta 3.1.1 e limite 3.1.2 não encontrados na página 2")
    trecho = texto[inicio:fim]
    padrao = (r"^3\.1\.1 (Ampliar o número total de consultas farmacêuticas em 10% ao ano\.) "
              r"(Número de consultas farmacêuticas realizadas no SUS em Unidades de) "
              r"(\d{1,3}(?:\.\d{3})+) (\d{4}) (Número) "
              r"(\d{1,3}(?:\.\d{3})+) (Número) "
              r"(\d{1,3}(?:\.\d{3})+) (\d{1,3}(?:\.\d{3})+) "
              r"(\d{1,3}(?:\.\d{3})+) (\d{1,3}(?:\.\d{3})+) "
              r"(Saúde ou em visita domiciliar\.)\s*$")
    encontrado = re.fullmatch(padrao, trecho)
    if not encontrado:
        raise ValueError("A meta 3.1.1 mudou; revise a extração antes de gerar o CSV")
    descricao, primeira, base, ano, unidade_base, meta, unidade, a26, a27, a28, a29, ultima = encontrado.groups()
    return [{"numero_meta": "3.1.1", "descricao_meta": descricao,
             "indicador": primeira + " " + ultima, "linha_base": base,
             "ano_linha_base": ano, "unidade_medida_linha_base": unidade_base,
             "meta_plano": meta, "unidade_medida": unidade,
             "meta_2026": a26, "meta_2027": a27, "meta_2028": a28,
             "meta_2029": a29, "pagina": "2", "fonte": "PMS Campinas 2026-2029"}]


def main():
    raiz = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=raiz / "01_dados_brutos_originais" / ARQUIVO)
    parser.add_argument("--saida", type=Path, default=raiz / "01_CSVs_Etapa1" / "pms_indicadores_relevantes.csv")
    args = parser.parse_args()
    linhas = extrair(args.pdf)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    with args.saida.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS)
        escritor.writeheader()
        escritor.writerows(linhas)
    print(f"{len(linhas)} meta extraída: {args.saida}")


if __name__ == "__main__":
    main()

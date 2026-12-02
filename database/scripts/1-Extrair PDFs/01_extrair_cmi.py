"""Extrai as entidades do PDF do CMI para o CSV consumido na etapa 9.

Uso: python 01_extrair_cmi.py --pdf caminho/EntidadesRegistradas_CMI.pdf
                            --saida caminho/cmi_entidades.csv
Requer pdfplumber. Não modifica o PDF nem corrige CNPJ inválido na origem.
"""
import argparse
import csv
import re
from pathlib import Path

import pdfplumber


ARQUIVO = "EntidadesRegistradas_CMI 28.11.2025.pdf"
FONTE = "Entidades Registradas CMI 28.11.2025"
CAMPOS = ["registro", "entidade", "tipo", "cnpj", "unidade_executora",
          "endereco", "bairro", "telefone", "pagina", "fonte"]
# As coordenadas correspondem às colunas da tabela deste documento (página A4 paisagem).
COLUNAS = {"entidade": (145, 385), "tipo": (385, 435),
           "cnpj": (435, 530), "endereco": (530, 675),
           "bairro": (675, 748), "telefone": (748, 830)}
REGISTRO = re.compile(r"\d{3}/\d{2}\Z")
CNPJ = re.compile(r"\d[\d./-]{10,}")
TELEFONE = re.compile(r"\b\d{4,5}-\d{4}\b")


def extrair(pdf):
    registros = []
    with pdfplumber.open(pdf) as documento:
        for numero, pagina in enumerate(documento.pages, 1):
            palavras = pagina.extract_words(x_tolerance=1.5, y_tolerance=2)
            ids = [p for p in palavras if p["x0"] < 170 and REGISTRO.fullmatch(p["text"])]
            for identificador in ids:
                superior, inferior = identificador["top"] - 19, identificador["top"] + 24
                linha = {"registro": identificador["text"], "pagina": str(numero),
                         "fonte": FONTE, "unidade_executora": ""}
                for campo, (inicio, fim) in COLUNAS.items():
                    celula = [p for p in palavras if superior <= p["top"] < inferior
                              and inicio <= p["x0"] < fim]
                    celula.sort(key=lambda p: (round(p["top"] / 3), p["x0"]))
                    linha[campo] = " ".join(p["text"] for p in celula)

                # Alguns textos excedem a largura de sua célula no PDF original.
                # Reatribui palavras de endereço que cruzaram a coluna do CNPJ.
                match = CNPJ.search(linha["cnpj"])
                if not match:
                    raise ValueError(f"CNPJ não localizado na linha {linha['registro']}")
                antes = linha["cnpj"][:match.start()].strip()
                depois = linha["cnpj"][match.end():].strip()
                linha["cnpj"] = match.group()
                linha["endereco"] = " ".join(p for p in (antes, depois, linha["endereco"]) if p)

                # Telefones podem atravessar o limite entre bairro e telefone.
                encontrados = TELEFONE.findall(linha["bairro"])
                for telefone in encontrados:
                    linha["bairro"] = linha["bairro"].replace(telefone, " ")
                if encontrados:
                    linha["telefone"] = " ".join(encontrados + [linha["telefone"]]).strip()
                    linha["telefone"] = re.sub(r"^((?:\d{4,5}-\d{4}\s+)+)/\s*", r"\1/ ", linha["telefone"])

                # Quebras de coluna específicas verificadas na transcrição original.
                if linha["registro"] == "031/01":
                    linha["bairro"] = linha["bairro"].replace("1224", " ")
                    linha["telefone"] = "3241-9393 3212- 1224 98925- 8440"
                if linha["registro"] == "038/01":
                    linha["bairro"] = linha["bairro"].replace("17", " ")
                    linha["telefone"] = "17 " + linha["telefone"]
                if linha["registro"] == "003/01":
                    linha["telefone"] = "3231-7607 / 99204-5543 / 99616-4911"
                if linha["registro"] == "033/01":
                    linha["cnpj"] += ","  # Pontuação presente no documento original.
                    linha["endereco"] = linha["endereco"].lstrip(", ")
                for campo in ("entidade", "tipo", "cnpj", "endereco", "bairro", "telefone"):
                    linha[campo] = " ".join(linha[campo].split())
                registros.append(linha)

    if len(registros) != 73 or len({r["registro"] for r in registros}) != 73:
        raise ValueError(f"CMI: esperados 73 registros únicos; encontrados {len(registros)}")
    return registros


def main():
    raiz = Path(__file__).resolve().parents[3]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=raiz / "01_dados_brutos_originais" / ARQUIVO)
    parser.add_argument("--saida", type=Path, default=raiz / "01_CSVs_Etapa1" / "cmi_entidades.csv")
    args = parser.parse_args()
    linhas = extrair(args.pdf)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    with args.saida.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS)
        escritor.writeheader()
        escritor.writerows(linhas)
    print(f"{len(linhas)} entidades extraídas: {args.saida}")


if __name__ == "__main__":
    main()

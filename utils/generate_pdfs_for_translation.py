
import asyncio

from concurrent.futures import ProcessPoolExecutor

from utils.generate_jinja_pdf import generate_jinja_pdf
from utils.translate_json import translate_json


def generate_pdfs_for_translation(
    dados,
    translation,
    templates_path
):
    # Nome do usuário
    name = dados["personalInformation"]["name"]

    first_name = name.split()[0]
    sur_name = name.split()[1:]

    dados["firstName"] = first_name
    dados["surName"] = " ".join(sur_name)

    # Dados da tradução
    idioma = translation["value"]
    nome_traducao = translation["name"]

    # Traduz os dados somente quando necessário
    if idioma == dados.get("language"):
        dados_traduzidos = dados.copy()

    else:
        dados_traduzidos = asyncio.run(
            translate_json(
                dados,
                src=dados.get("language"),
                dest=idioma
            )
        )

    # Garante que os metadados da tradução
    # não sejam alterados pelo tradutor.
    dados_traduzidos["language"] = idioma
    dados_traduzidos["translationName"] = nome_traducao

    dados_traduzidos["firstName"] = first_name
    dados_traduzidos["surName"] = " ".join(sur_name)

    # Gera os PDFs de todos os templates
    # utilizando o mesmo idioma.
    with ProcessPoolExecutor() as executor:

        futures = [
            executor.submit(
                generate_jinja_pdf,
                templates_path / template / f"{template}.tex.template",
                dados_traduzidos,
                output_name=(
                    f"{first_name} - "
                    f"{template} - "
                    f"{nome_traducao}"
                ),
            )
            for template in dados["templates"]
        ]

        for future in futures:
            future.result()


import subprocess
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
import re   

DEBUG = True

def clean_text_for_latex(value):
    """
    Remove caracteres invisíveis e caracteres de controle
    que podem causar erros na compilação LaTeX.
    """
    if isinstance(value, str):
        # Remove Zero Width Space, Zero Width Joiner,
        # Zero Width Non-Joiner e BOM.
        value = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", value)

        # Remove caracteres de controle invisíveis,
        # preservando tabulações e quebras de linha.
        value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", value)

        return value

    if isinstance(value, dict):
        return {
            key: clean_text_for_latex(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [clean_text_for_latex(item) for item in value]

    return value


def latex_escape(value):
    """Escapa caracteres especiais para inserção de texto no LaTeX."""
    if value is None:
        return ""

    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }

    return "".join(
        replacements.get(char, char)
        for char in str(value)
    )


def _mostrar_erros_latex(
    output_dir: Path,
    output_name: str,
    latex_output: str,
    debug: bool,
):
    if not debug:
        return

    log_file = output_dir / f"{output_name}.log"
    detalhes = []

    if latex_output.strip():
        detalhes.append(latex_output.strip())

    if log_file.exists():
        log = log_file.read_text(
            encoding="utf-8",
            errors="replace"
        )

        linhas = log.splitlines()

        for i, linha in enumerate(linhas):
            if (
                linha.startswith("!")
                or "LaTeX Error:" in linha
                or (
                    "Package " in linha
                    and " Error:" in linha
                )
                or linha.startswith("l.")
            ):
                inicio = max(0, i - 1)
                fim = min(len(linhas), i + 4)

                bloco = "\n".join(
                    linhas[inicio:fim]
                ).strip()

                if bloco not in detalhes:
                    detalhes.append(bloco)

    if detalhes:
        print("\nErros encontrados pelo LaTeX:")
        print("\n---\n".join(detalhes))
    else:
        print(
            "\nO LaTeX não informou detalhes "
            "no arquivo de log."
        )

    if log_file.exists():
        print(f"Log completo: {log_file}")


def generate_jinja_pdf(
    template_path: str,
    variables: dict,
    output_name: str,
    debug: bool = DEBUG,
):
    template_file = Path(template_path)

    output_dir = (
        Path(__file__).parent / "../PDFs"
    ).resolve()

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    env = Environment(
        loader=FileSystemLoader(template_file.parent),
        autoescape=False,
        block_start_string="{%",
        block_end_string="%}",
        variable_start_string="{{",
        variable_end_string="}}",
    )

    # Filtro para escapar textos inseridos no LaTeX.
    env.filters["latex"] = latex_escape

    template = env.get_template(template_file.name)

    template = env.get_template(template_file.name)

    # Remove caracteres invisíveis do conteúdo antes de gerar o LaTeX.
    variables = clean_text_for_latex(variables)

    conteudo_renderizado = template.render(variables)

    tex_final = output_dir / f"{output_name}.tex"

    tex_final.write_text(
        conteudo_renderizado,
        encoding="utf-8"
    )

    latex_status = None
    latex_output = ""

    for i in range(3):
        try:
            latex_status = subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    "-file-line-error",
                    tex_final.name,
                ],
                cwd=output_dir,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

        except FileNotFoundError as exc:
            raise RuntimeError(
                "O executável 'pdflatex' "
                "não foi encontrado no PATH."
            ) from exc

        latex_output = "\n".join(
            parte.strip()
            for parte in (
                latex_status.stdout,
                latex_status.stderr
            )
            if parte and parte.strip()
        )

        if latex_status.returncode != 0:
            break

    pdf_final = output_dir / f"{output_name}.pdf"

    if (
        latex_status is None
        or latex_status.returncode != 0
        or not pdf_final.exists()
    ):
        _mostrar_erros_latex(
            output_dir,
            output_name,
            latex_output,
            debug
        )

        extensoes_auxiliares = [".aux", ".out"]

        if not debug:
            extensoes_auxiliares.extend(
                [".tex", ".log"]
            )

        for ext in extensoes_auxiliares:
            arq = output_dir / f"{output_name}{ext}"

            if arq.exists():
                arq.unlink()

        codigo = (
            latex_status.returncode
            if latex_status is not None
            else "n/a"
        )

        raise RuntimeError(
            f"Erro na compilação do PDF "
            f"({pdf_final}): código de saída {codigo}"
        )

    extensoes_auxiliares = [".aux", ".out"]

    if not debug:
        extensoes_auxiliares.extend(
            [".tex", ".log"]
        )

    for ext in extensoes_auxiliares:
        arq = output_dir / f"{output_name}{ext}"

        if arq.exists():
            arq.unlink()

    print(f"PDF gerado: {pdf_final}")

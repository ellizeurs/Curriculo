
import subprocess
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
import os

def generate_jinja_pdf(template_path: str, variables: dict, output_name: str):
    template_file = Path(template_path)

    # Pasta de saída relativa ao script
    output_dir = (Path(__file__).parent / "../PDFs").resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    env = Environment(
        loader=FileSystemLoader(template_file.parent),
        autoescape=False,
        block_start_string="{%",
        block_end_string="%}",
        variable_start_string="{{",
        variable_end_string="}}",
    )

    template = env.get_template(template_file.name)

    # Renderiza o conteúdo LaTeX
    conteudo_renderizado = template.render(variables)

    # Salva o arquivo .tex
    tex_final = output_dir / f"{output_name}.tex"
    tex_final.write_text(conteudo_renderizado, encoding="utf-8")

    pdf_final = output_dir / f"{output_name}.pdf"
    log_final = output_dir / f"{output_name}.log"

    compilacao_sucesso = False
    ultimo_erro = ""

    # Compila até três vezes
    for tentativa in range(1, 4):
        print(f"\nCompilando {output_name} (tentativa {tentativa}/3)...")

        latex_status = subprocess.run(
            [
                "pdflatex",
                "-interaction=nonstopmode",
                "-file-line-error",
                "-halt-on-error",
                tex_final.name
            ],
            cwd=output_dir,
            text=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace"
        )

        if latex_status.returncode == 0 and pdf_final.exists():
            compilacao_sucesso = True
            print(f"PDF gerado com sucesso: {pdf_final}")
            break

        ultimo_erro = (
            f"\nCódigo de saída: {latex_status.returncode}\n"
            f"\nSTDOUT:\n{latex_status.stdout}\n"
            f"\nSTDERR:\n{latex_status.stderr}\n"
        )

        # Captura o log detalhado do LaTeX
        if log_final.exists():
            ultimo_erro += "\n===== LOG DO LATEX =====\n"
            ultimo_erro += log_final.read_text(
                encoding="utf-8",
                errors="replace"
            )

        print(f"\nERRO NA COMPILAÇÃO: {output_name}")
        print(ultimo_erro)

    # Limpa arquivos auxiliares somente após sucesso
    if compilacao_sucesso:
        for ext in [".aux", ".log", ".out", ".tex"]:
            arq = output_dir / f"{output_name}{ext}"
            if arq.exists():
                arq.unlink()

        return True

    # Preserva .tex e .log para facilitar a depuração
    print(f"\nFALHA DEFINITIVA: {output_name}")
    print(f"Arquivo TEX preservado: {tex_final}")
    print(f"Arquivo LOG preservado: {log_final}")

    raise RuntimeError(
        f"Falha ao gerar PDF '{output_name}' após 3 tentativas.\n"
        f"{ultimo_erro}"
    )

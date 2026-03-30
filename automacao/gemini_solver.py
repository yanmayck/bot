"""
Solver visual de atividades usando Gemini (DrissionPage).
Tira screenshot, envia para a IA, e digita a resposta de forma humana no campo.
"""
from pathlib import Path
import random
import time
from agno.agent import Agent
from agno.media import Image
from agno.models.google import Gemini
from funcoes.config import Settings
from DrissionPage import ChromiumPage

config = Settings()


# ── Tabela de Erros de Digitação (Simula Teclado QWERTY) ───────────────────────
# Para cada letra mantemos uma lista de "vizinhas" que um humano erraria ao digitar
_KEYBOARD_NEIGHBORS: dict[str, list[str]] = {
    "a": ["q", "s", "z"], "b": ["v", "g", "n"], "c": ["x", "d", "v"],
    "d": ["s", "e", "f", "c"], "e": ["w", "r", "d"], "f": ["d", "r", "g", "v"],
    "g": ["f", "t", "h", "b"], "h": ["g", "y", "j", "n"], "i": ["u", "o", "k"],
    "j": ["h", "u", "k", "m"], "k": ["j", "i", "l"], "l": ["k", "o", "p"],
    "m": ["n", "j", "k"], "n": ["b", "h", "m"], "o": ["i", "p", "l"],
    "p": ["o", "l"], "q": ["w", "a"], "r": ["e", "t", "f"],
    "s": ["a", "w", "d", "x"], "t": ["r", "y", "g"], "u": ["y", "i", "h"],
    "v": ["c", "f", "b"], "w": ["q", "e", "s"], "x": ["z", "s", "c"],
    "y": ["t", "u", "h"], "z": ["a", "x"],
}


def _digitar_humano(elemento, texto: str):
    """
    Digita texto caractere a caractere simulando errros e correções de digitação.
    Taxa de erro: ~2% por caractere (pausa e corrige com Backspace).
    Velocidade: 60-130ms entre teclas, com pausas curtas de 'respiração'.
    """
    for i, char in enumerate(texto):
        char_lower = char.lower()

        # Produz erro de digitação ~2% das vezes (apenas em letras que têm vizinhos)
        if char_lower in _KEYBOARD_NEIGHBORS and random.random() < 0.02:
            typo = random.choice(_KEYBOARD_NEIGHBORS[char_lower])
            elemento.input(typo, clear=False)
            time.sleep(random.uniform(0.08, 0.20))   # micro-pausa antes de perceber o erro
            elemento.input("\x08", clear=False)       # Backspace
            time.sleep(random.uniform(0.05, 0.15))   # hesitação antes de redigitar

        elemento.input(char, clear=False)

        # Velocidade base de digitação (60–130 ms)
        time.sleep(random.uniform(0.06, 0.13))

        # A cada ~7 palavras simula uma "pausa para pensar" (0.5–1.5s)
        if char == " " and random.random() < 0.14:
            time.sleep(random.uniform(0.5, 1.5))


def resolver_atividade_visualmente(page: ChromiumPage):
    """
    Tira um screenshot da atividade atual e envia para o Gemini.
    Ao receber a resposta, digita de forma humana no campo.
    """
    print("📸 [Gemini] Preparando screenshot e HTML da atividade...")

    image_name = "print_atividade_final.png"
    html_name = "codigo_atividade_final.html"
    image_path = Path(__file__).resolve().parent.parent / image_name
    html_path = Path(__file__).resolve().parent.parent / html_name

    # Screenshot da tela completa (visão de fora do iframe)
    page.get_screenshot(path=str(image_path.parent), name=image_path.name)
    print(f"📸 [Gemini] Print salvo em: {image_name}")

    # Entra no iframe para pegar o HTML real da atividade
    iframes = page.eles("xpath://iframe[contains(@src, 'lesson-player')]")
    inner = None
    if iframes:
        # ✅ API correta DrissionPage v4: page.get_frame(elemento_iframe)
        try:
            inner = page.get_frame(iframes[0])
            print("🔍 [Gemini] Contexto alterado para dentro do iframe da lição.")
        except Exception as e:
            print(f"⚠️ [Gemini] Não foi possível entrar no iframe: {e}")

    try:
        alvo = inner if inner else page
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(alvo.html)
        print(f"📄 [Gemini] HTML da atividade salvo em: {html_name}")
    except Exception as e:
        print(f"❌ Erro ao salvar o HTML: {e}")

    # ── Fechar popup de instrução (se existir) ──────────────────────────────────
    try:
        ctx = inner if inner else page
        btn_fechar = ctx.ele(
            "xpath://div[contains(@class, 'ask-addi-non-overlay')]"
            "//button[contains(@class, 'close-button')]",
            timeout=3,
        )
        if not btn_fechar:
            btn_fechar = ctx.ele("xpath://button[contains(@class, 'close-button')]", timeout=3)

        if btn_fechar:
            print("🧹 [Bot] Fechando popup/spam de instruções...")
            btn_fechar.click()
            page.wait(random.uniform(0.8, 1.5))
    except Exception:
        pass

    # ── Chamada à IA Gemini ──────────────────────────────────────────────────────────
    MODEL_ID = "gemini-2.5-flash-lite"  # modelo mais rápido e disponível
    print(f"🤖 [Gemini] Enviando print para análise com {MODEL_ID}...")
    agent = Agent(
        model=Gemini(id=MODEL_ID, api_key=config.GEMINI_API_KEY),
        markdown=False,
    )

    prompt = (
        "Leia as instruções da atividade de inglês na imagem (provavelmente estão em um popup). "
        "Escreva uma resposta natural e em inglês para a atividade solicitada, cumprindo todos os requisitos. "
        "Responda APENAS com o texto em inglês limpo, sem aspas, formatações estranhas, "
        "markdown, ou introduções. Apenas o texto puro que eu devo preencher no campo."
    )
    # Fallback seguro caso a IA falhe
    texto_gerado = (
        "I really love summer because it brings me joy and energy. "
        "The warm weather is perfect for outdoor activities like swimming, hiking, and picnicking. "
        "I enjoy the long sunny days and beautiful sunsets. "
        "It is a great season to relax, travel with friends, and make wonderful memories outdoors."
    )

    try:
        resposta = agent.run(prompt, images=[Image(filepath=str(image_path))])
        texto_gerado = resposta.content.strip()

        print("\n" + "=" * 50)
        print("🤖 RESPOSTA DO GEMINI:")
        print("=" * 50)
        print(texto_gerado)
        print("=" * 50 + "\n")

        try:
            image_path.unlink(missing_ok=True)
        except Exception:
            pass

    except Exception as e:
        print(f"❌ [Gemini] Falhou a IA, usando texto de fallback. Erro: {e}")

    # ── Escrevendo resposta no campo de texto ───────────────────────────────────
    try:
        ctx = inner if inner else page
        print("⌨️ [Bot] Localizando o campo de texto (aguardando até 30s)...")
        text_area = ctx.ele(
            "xpath://textarea[contains(@class, 'mat-mdc-input-element')] | "
            "//ef-writing-challenge-input//textarea | "
            "//textarea",
            timeout=30,
        )

        if text_area:
            text_area.click()
            page.wait(random.uniform(0.8, 1.5))

            print("✍️ [Bot] Escrevendo a resposta com digitação humana...")
            _digitar_humano(text_area, texto_gerado)
            print("✅ [Bot] Resposta escrita! Pronta para ser enviada.")
            page.wait(random.uniform(1.5, 3.0))

            # ── Clicar no botão Next/Submit ─────────────────────────────────────
            print("🚀 [Bot] Clicando no botão Next/Submit...")
            try:
                btn_next = ctx.ele(
                    "xpath://button[contains(@class, 'multi-stage-main-next-task-button')] | "
                    "//button[.//span[contains(text(), 'Next')]]",
                    timeout=5,
                )
                if btn_next:
                    if btn_next.states.is_enabled:
                        btn_next.click()
                        print("✅ [Bot] Atividade enviada com sucesso!")
                        page.wait(random.uniform(2.5, 4.0))
                    else:
                        print("⚠️ [Bot] Botão 'Next' encontrado mas ainda desabilitado (site não reconheceu o texto).")
                else:
                    print("❌ [Bot] Não foi possível encontrar o botão 'Next'.")
            except Exception as e:
                print(f"❌ [Bot] Erro ao tentar clicar no botão Next: {e}")

        else:
            print("❌ [Bot] Não foi possível encontrar o campo de texto para a atividade.")

    except Exception as e:
        print(f"❌ [Bot] Erro ao tentar escrever na tela: {e}")

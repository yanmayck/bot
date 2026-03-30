"""
Ações modulares do bot — DrissionPage v4.
Iframe correto: page.get_frame(iframe_elemento)
"""
import random
import time
from DrissionPage import ChromiumPage

# Timeout global (a lição demora para carregar)
TIMEOUT_LICAO = 30


def clicar_botao_study(page: ChromiumPage):
    print("📚 [Ação] Procurando o botão 'Study'...")
    try:
        btn = page.ele('xpath://button[normalize-space()="Study"]', timeout=TIMEOUT_LICAO)
        btn.click()
        print("✅ [Sucesso] Botão 'Study' clicado!")
    except Exception as e:
        print(f"❌ [Erro] Falha ao localizar/clicar no botão 'Study': {e}")


def obter_quantidade_licoes(page: ChromiumPage) -> int:
    try:
        licoes = page.eles("xpath://li[contains(@class, 'border-t-gray-200')]", timeout=TIMEOUT_LICAO)
        return len(licoes)
    except Exception as e:
        print(f"❌ [Erro] Não conseguiu encontrar as lições na tela: {e}")
        return 0


def entrar_na_licao(page: ChromiumPage, indice_1_based: int) -> bool:
    try:
        xpath = f"xpath:(//li[contains(@class, 'border-t-gray-200')])[{indice_1_based}]"
        licao = page.ele(xpath, timeout=TIMEOUT_LICAO)

        licao.scroll.to_see()
        page.wait(random.uniform(1.2, 2.0))

        url_antes = page.url
        licao.click()
        print(f"🖱️ [Ação] Clique disparado na lição {indice_1_based}...")

        try:
            page.wait.url_change(url_antes, timeout=TIMEOUT_LICAO)
            print(f"✅ [Ação] Entrou com sucesso na tela da lição {indice_1_based}.")
            # Pausa extra — página da lição é lenta
            page.wait(random.uniform(4.0, 6.0))
            return True
        except Exception:
            print("⚠️ [Aviso] A página não mudou após o clique. Lição pode estar travada.")
            return False

    except Exception as e:
        print(f"❌ [Erro] Falha ao localizar/clicar na lição {indice_1_based}: {e}")
        return False


def _pegar_iframe(page: ChromiumPage, timeout: int = TIMEOUT_LICAO):
    """
    Localiza o iframe do lesson-player e, se houver um iframe INTERNO (aninhado)
    dentro dele, retorna o innermost frame automaticamente.

    Estrutura comum da plataforma:
      Main Page
        └─ iframe[lesson-player]   ← frame externo
              └─ iframe[activity]  ← frame aninhado (quando uma atividade está aberta)

    Retorna o frame mais profundo encontrado (ou None se nenhum existir).
    """
    # Nível 1: iframe principal do lesson-player
    try:
        iframe_ele = page.ele(
            "xpath://iframe[contains(@src, 'lesson-player')]",
            timeout=timeout,
        )
        if not iframe_ele:
            return None
        outer = page.get_frame(iframe_ele)
    except Exception as e:
        print(f"⚠️ [iframe] Não encontrou o iframe da lição: {e}")
        return None

    # Nível 2: verifica se há um iframe aninhado (atividade num mini-site)
    try:
        inner_ele = outer.ele(
            "xpath://iframe",  # qualquer iframe dentro do player
            timeout=3,         # timeout curto — pode não existir
        )
        if inner_ele:
            nested = outer.get_frame(inner_ele)
            print("🔗 [iframe] iframe aninhado detectado — usando contexto interno.")
            return nested
    except Exception:
        pass  # sem iframe aninhado — usa o outer normalmente

    return outer


def verificar_se_licao_completa(page: ChromiumPage) -> bool:
    print("🔍 [Ação] Verificando se a lição já foi concluída...")

    inner = _pegar_iframe(page)
    if not inner:
        print("⭐ [Status] Sem iframe — lição limpa ou ainda carregando.")
        return False

    print("🤿 [Ação] Mergulhando dentro do IFrame da lição...")
    conclusao = inner.ele(
        "xpath://*[contains(@class, 'passed-or-completed-message')] | "
        "//*[contains(text(), 'Retake lesson')] | "
        "//span[contains(text(), 'Pass')]",
        timeout=TIMEOUT_LICAO,
    )

    if conclusao:
        print("ℹ️  [Status] Lição já concluída!")
        return True
    else:
        print("⭐ [Status] Lição limpa! Essa é a alvo.")
        return False


def entrar_proxima_atividade_da_licao(page: ChromiumPage) -> bool:
    print("🎯 [Ação] Procurando a próxima atividade pendente nesta lição...")

    inner = _pegar_iframe(page)
    if not inner:
        print("❌ [Erro] Iframe da lição não encontrado (aguardei 30s).")
        return False

    # Tenta primeiro 'is-in-progress', depois 'is-remaining'
    atividade = inner.ele(
        "xpath://li[contains(@class, 'list-item') and .//ef-icon[contains(@class, 'is-in-progress')]]",
        timeout=15,
    )
    if not atividade:
        atividade = inner.ele(
            "xpath:(//li[contains(@class, 'list-item') and .//ef-icon[contains(@class, 'is-remaining')]])[1]",
            timeout=15,
        )

    if not atividade:
        print("⚠️ [Aviso] Nenhuma atividade pendente localizada.")
        return False

    nome_atividade = atividade.text.replace("\n", " - ")
    print(f"✅ [Ação] Atividade encontrada: {nome_atividade}")

    atividade.scroll.to_see()
    page.wait(random.uniform(0.8, 1.5))
    atividade.click()
    print("🖱️  [Ação] Entrando na atividade...")
    page.wait(random.uniform(2.5, 4.0))
    return True


def investigar_atividades_da_licao(page: ChromiumPage, indice_licao: int = 1):
    """
    Modo de investigação: entra na lição indicada (padrão: 1ª),
    percorre TODAS as atividades e salva screenshot + HTML de cada uma.
    Usado para mapear o formato das atividades e criar lógica de resolução.
    """
    from pathlib import Path

    pasta = Path("investigacao")
    pasta.mkdir(exist_ok=True)

    print(f"\n🔬 [Investigação] Entrando na lição {indice_licao} para mapear as atividades...")

    sucesso = entrar_na_licao(page, indice_licao)
    if not sucesso:
        print(f"❌ [Investigação] Não foi possível entrar na lição {indice_licao}.")
        return

    inner = _pegar_iframe(page)
    if not inner:
        print("❌ [Investigação] Iframe da lição não encontrado.")
        return

    # Pega todas as atividades listadas (is-remaining + is-in-progress + is-passed)
    atividades = inner.eles("xpath://li[contains(@class, 'list-item')]", timeout=15)
    total = len(atividades)
    print(f"📋 [Investigação] {total} atividades encontradas na lição.")

    for idx in range(total):
        # Recarrega a lista — o DOM pode mudar após cliques
        inner = _pegar_iframe(page)
        if not inner:
            print("⚠️ [Investigação] Perdeu o iframe. Abortando.")
            break

        atividades = inner.eles("xpath://li[contains(@class, 'list-item')]", timeout=10)
        if idx >= len(atividades):
            break

        atividade = atividades[idx]
        nome = atividade.text.replace("\n", " - ").strip()[:60]  # limita o nome do arquivo
        nome_arquivo = f"atividade_{idx + 1:02d}_{nome}".replace(" ", "_").replace("/", "-")

        print(f"\n🔍 [{idx + 1}/{total}] Entrando em: {nome}")

        atividade.scroll.to_see()
        page.wait(random.uniform(0.5, 1.0))
        atividade.click()
        page.wait(random.uniform(3.0, 5.0))

        # Screenshot da tela completa
        screenshot_path = pasta / f"{nome_arquivo}.png"
        page.get_screenshot(path=str(pasta), name=f"{nome_arquivo}.png")
        print(f"   🖼️  Screenshot → investigacao/{nome_arquivo}.png")

        # HTML do iframe
        inner_atual = _pegar_iframe(page)
        if inner_atual:
            html_path = pasta / f"{nome_arquivo}.html"
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(inner_atual.html)
            print(f"   📄 HTML       → investigacao/{nome_arquivo}.html")

        # Volta para a lista de atividades
        page.back()
        page.wait(random.uniform(2.0, 3.5))

    print(f"\n✅ [Investigação] Concluída! Arquivos salvos em: investigacao/")
    print("   Analise os HTMLs e prints para mapear o padrão de cada atividade.")

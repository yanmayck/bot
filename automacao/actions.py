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
        # Tenta contexto do iframe primeiro, se falhar usa a página principal
        ctx = _pegar_iframe(page, timeout=5) or page
        licoes = ctx.eles("xpath://li[contains(@class, 'border-t-gray-200')]", timeout=10)
        return len(licoes)
    except Exception as e:
        print(f"❌ [Erro] Não conseguiu encontrar as lições na tela: {e}")
        return 0


def entrar_na_licao(page: ChromiumPage, indice_1_based: int) -> bool:
    try:
        # Busca o contexto onde as lições estão (provavelmente no iframe)
        ctx = _pegar_iframe(page, timeout=5) or page
        xpath = f"xpath:(//li[contains(@class, 'border-t-gray-200')])[{indice_1_based}]"
        licao = ctx.ele(xpath, timeout=TIMEOUT_LICAO)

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

    # Verificação 1 — seletores legados (timeout curto para não travar)
    conclusao = inner.ele(
        "xpath://*[contains(@class, 'passed-or-completed-message')] | "
        "//*[contains(text(), 'Retake lesson')] | "
        "//span[contains(text(), 'Pass')]",
        timeout=3,
    )
    if conclusao:
        print("ℹ️  [Status] Lição já concluída! (seletor legado)")
        return True

    # Verificação 2 — checar se TODOS os list-items têm is-passed (nenhum pendente)
    # Aguarda a lista carregar primeiro
    lista = inner.eles("xpath://li[contains(@class, 'list-item')]", timeout=10)
    if len(lista) > 0:
        pendente = inner.ele(
            "xpath://li[contains(@class, 'list-item') and ("
            ".//ef-icon[contains(@class, 'is-in-progress')] or "
            ".//ef-icon[contains(@class, 'is-remaining')]"
            ")]",
            timeout=3,
        )
        if pendente is None:
            print("ℹ️  [Status] Lição já concluída! (todas as atividades is-passed)")
            return True

    print("⭐ [Status] Lição limpa! Essa é a alvo.")
    return False


def entrar_proxima_atividade_da_licao(page: ChromiumPage) -> tuple[bool, str]:
    """
    Retorna (sucesso, nome_da_atividade).
    nome_da_atividade é uma string vazia se não encontrou.
    """
    print("🎯 [Ação] Procurando a próxima atividade pendente nesta lição...")

    inner = _pegar_iframe(page)
    if not inner:
        print("❌ [Erro] Iframe da lição não encontrado (aguardei 30s).")
        return False, ""

    # Tenta primeiro 'is-in-progress', depois 'is-remaining'
    atividade = inner.ele(
        "xpath://li[contains(@class, 'list-item') and .//ef-icon[contains(@class, 'is-in-progress')]]",
        timeout=8,
    )
    if not atividade:
        atividade = inner.ele(
            "xpath:(//li[contains(@class, 'list-item') and .//ef-icon[contains(@class, 'is-remaining')]])[1]",
            timeout=8,
        )

    if not atividade:
        print("⚠️ [Aviso] Nenhuma atividade pendente localizada.")
        return False, ""

    nome_atividade = atividade.text.replace("\n", " - ").strip()
    print(f"✅ [Ação] Atividade encontrada: {nome_atividade}")

    atividade.scroll.to_see()
    page.wait(random.uniform(0.8, 1.5))
    atividade.click()
    print("🖱️  [Ação] Entrando na atividade...")
    page.wait(random.uniform(2.5, 4.0))
    return True, nome_atividade


def investigar_atividades_da_licao(page: ChromiumPage, indice_licao: int = 1):
    """
    Modo de investigação: Se já estiver dentro de uma lição, mapeia as atividades.
    Se estiver na lista, clica na lição alvo primeiro.
    """
    from pathlib import Path

    pasta = Path("investigacao")
    pasta.mkdir(exist_ok=True)

    inner = _pegar_iframe(page, timeout=5)
    ctx = inner if inner else page

    # Verifica se já estamos dentro da lição (vendo as atividades)
    etapas = ctx.eles("xpath://ol[contains(@class, 'steps')]/li", timeout=2)

    if len(etapas) > 0:
        print("\nℹ️ [Investigação] Já estamos dentro de uma lição. Vamos mapear suas atividades!")
    else:
        print("\n📸 [Investigação] Capturando HTML da lista de lições para análise...")
        try:
            # Tenta pegar o HTML do iframe, que é onde o conteúdo real está
            html_content = inner.html if inner else page.html
            with open(pasta / "lista_licoes.html", "w", encoding="utf-8") as f:
                f.write(html_content)
            page.get_screenshot(path=str(pasta), name="lista_licoes.png")
            print("   📄 HTML salvo: investigacao/lista_licoes.html")
            print("   🖼️  Print salvo: investigacao/lista_licoes.png")
        except Exception as e:
            print(f"❌ [Investigação] Erro ao salvar dados da lista: {e}")

        print(f"\n🔬 [Investigação] Tentando entrar na lição {indice_licao}...")
        sucesso = entrar_na_licao(page, indice_licao)
        if not sucesso:
            print(f"❌ [Investigação] Não foi possível encontrar a lição na lista.")
            return

    # A partir daqui, estamos garantidamente dentro da lição (vendo as atividades)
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

        # Aguarda a atividade carregar na tela (procura pelo botão X)
        inner_atual = _pegar_iframe(page)
        if inner_atual:
            print("   ⏳ Esperando a atividade carregar...")
            btn_close = inner_atual.ele("xpath://button[contains(@class, 'close-button')]", timeout=15)
            if not btn_close:
                print("   ⚠️ A atividade demorou para carregar ou o formato é diferente.")
            page.wait(1.5) # Dá só mais um tempo para as animações pararem

            # Screenshot da tela
            page.get_screenshot(path=str(pasta), name=f"{nome_arquivo}.png")
            print(f"   🖼️  Screenshot → investigacao/{nome_arquivo}.png")

            # HTML do iframe
            html_path = pasta / f"{nome_arquivo}.html"
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(inner_atual.html)
            print(f"   📄 HTML       → investigacao/{nome_arquivo}.html")

            try:
                # O botão de fechar (X) já foi buscado acima, se existir, clica nele
                if btn_close:
                    print("   ❌ Clicando no botão X para fechar a atividade...")
                    btn_close.click()
                    page.wait(random.uniform(2.0, 3.5))
                else:
                    print("   ⚠️ Botão X não encontrado. Recarregando a página por segurança...")
                    page.refresh()
                    page.wait(random.uniform(5.0, 8.0))
            except Exception as e:
                print(f"   ⚠️ Erro ao tentar clicar no botão X: {e}")
        else:
            print("   ⚠️ Iframe perdido antes de fechar a atividade.")

    print(f"\n✅ [Investigação] Concluída! Arquivos salvos em: investigacao/")
    print("   Analise os HTMLs e prints para mapear o padrão de cada atividade.")

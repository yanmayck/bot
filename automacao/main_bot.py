"""
Ponto de entrada principal para a lógica do bot de inglês.
Recebe a página DrissionPage (navegador aberto) e coordena as ações.
"""
import random
from DrissionPage import ChromiumPage

from automacao.actions import (
    clicar_botao_study,
    obter_quantidade_licoes,
    entrar_na_licao,
    verificar_se_licao_completa,
    entrar_proxima_atividade_da_licao,
    _pegar_iframe,
    TIMEOUT_LICAO,
)
from automacao.handlers import executar_handler


def _executar_licao_completa(page: ChromiumPage, idx_licao: int):
    """
    Loop interno: fica na mesma lição executando uma atividade por vez
    até não encontrar mais pendências ou a lição ser marcada como completa.
    """
    max_atividades = 30  # segurança contra loop infinito
    erros_consecutivos = 0

    for tentativa in range(max_atividades):
        page.wait(random.uniform(1.5, 3.0))

        # Verifica se a lição já foi concluída
        if verificar_se_licao_completa(page):
            print(f"🏁 [Bot] Lição {idx_licao} concluída! Voltando à lista...")
            page.back()
            page.wait(random.uniform(2.5, 4.0))
            return

        # Busca próxima atividade pendente
        sucesso, nome_atividade = entrar_proxima_atividade_da_licao(page)

        if not sucesso:
            # Sem atividade pendente — re-verifica se a lição está completa
            page.wait(random.uniform(2.0, 3.5))
            if verificar_se_licao_completa(page):
                print(f"🏁 [Bot] Lição {idx_licao} concluída! Voltando à lista...")
                page.back()
                page.wait(random.uniform(2.5, 4.0))
                return
            erros_consecutivos += 1
            print(f"⚠️ [Bot] Sem atividade pendente ({erros_consecutivos}x). Aguardando...")
            if erros_consecutivos >= 3:
                print("❌ [Bot] Não consegue encontrar atividades. Encerrando lição.")
                return
            page.wait(random.uniform(3.0, 5.0))
            continue

        erros_consecutivos = 0
        print(f"✅ [Bot] Atividade iniciada: {nome_atividade}")

        # Executa o handler da atividade
        ctx = _pegar_iframe(page) or page
        resultado = executar_handler(ctx, page, nome_atividade=nome_atividade)

        if resultado == "PRECISA_IA_FINAL_TASK":
            print("🤖 [Bot] Final Task — acionando Gemini...")
            from automacao.gemini_solver import resolver_atividade_visualmente
            resolver_atividade_visualmente(page)
        elif resultado == "AVANCOU":
            print(f"⚡ [Bot] Atividade resolvida nativamente!")
        elif resultado == "ERRO":
            print(f"⚠️ [Bot] Handler falhou. Debug salvo em debug/")
            erros_consecutivos += 1
            if erros_consecutivos >= 3:
                print("❌ [Bot] Muitos erros consecutivos. Encerrando lição.")
                return

    print(f"⚠️ [Bot] Limite de atividades atingido na lição {idx_licao}.")


def percorrer_licoes(page: ChromiumPage):
    """
    Controla o fluxo principal: percorre as lições, entra na primeira incompleta
    e tenta iniciar a atividade. Se falhar, faz um fallback re-verificando se a
    lição está de fato completa antes de desistir.
    """
    total = obter_quantidade_licoes(page)
    print(f"🔍 [Bot] Total de lições visíveis na tela: {total}")

    if total == 0:
        print("❌ [Bot] Nenhuma lição identificada com as classes informadas.")
        return

    for i in range(1, total + 1):
        if i > 1:
            tempo_espera = random.uniform(4.5, 11.0)
            print(f"⏳ [Bot] Pausa humana de {tempo_espera:.1f}s antes de ir para a próxima...")
            page.wait(tempo_espera)

        print(f"\n🔄 [Bot] Verificando a lição {i} de {total}...")

        sucesso = entrar_na_licao(page, i)
        if not sucesso:
            print(f"⚠️  [Bot] Não foi possível entrar na lição {i}. Pulando...")
            continue

        completa = verificar_se_licao_completa(page)

        if completa:
            print(f"↩️  [Bot] Lição {i} concluída anteriormente. Voltando...")
            page.back()
            page.wait(random.uniform(2.5, 4.0))
            continue

        # ── Lição alvo encontrada — executa TODAS as atividades dela ────────
        print(f"🎯 [Bot] BINGO! A lição incompleta é a {i}. Iniciando automação!")
        _executar_licao_completa(page, i)
        break


def identificar_tela(page: ChromiumPage) -> str:
    """Verifica os elementos na tela para deduzir onde o usuário está."""

    # 1. Verifica se estamos na Dashboard com botão Study na página principal
    botoes_study = page.eles("xpath://button[normalize-space()='Study']")
    if len(botoes_study) > 0:
        return "DASHBOARD"

    # 2. Verifica se há um iframe (lesson-player)
    iframes_licao = page.eles("xpath://iframe[contains(@src, 'lesson-player')]")
    if len(iframes_licao) > 0:
        try:
            # ✅ API correta: page.get_frame(elemento)
            inner = page.get_frame(iframes_licao[0])
            
            # --- Busca na lista de lições DENTRO do iframe ---
            licoes_no_iframe = inner.eles("xpath://li[contains(@class, 'border-t-gray-200')]", timeout=2)
            
            # Se achou lições mas não achou os outros elementos, estamos na lista
            # mas precisamos checar se não estamos DENTRO de uma lição específica.
            etapas = inner.eles("xpath://ol[contains(@class, 'steps')]/li", timeout=2)
            
            if len(licoes_no_iframe) > 0 and len(etapas) == 0:
                return "LISTA_LICOES"

            # --- Busca estados de conclusão dentro da lição ---
            xpath_sucesso = (
                "//*[contains(@class, 'passed-or-completed-message')] | "
                "//*[contains(text(), 'Retake lesson')] | "
                "//span[contains(text(), 'Pass')]"
            )
            mensagens = inner.eles(f"xpath:{xpath_sucesso}", timeout=2)
            if len(mensagens) > 0:
                return "LICAO_CONCLUIDA"

            if len(etapas) > 0:
                return "LICAO_ATIVA"

            # Se tem iframe mas nada bateu, pode ser o início de uma atividade
            return "ATIVIDADE_EM_ANDAMENTO"
            
        except Exception as e:
            print(f"⚠️ [Bot] Erro ao analisar contexto do iframe: {e}")
            return "DENTRO_DA_LICAO_BARE"

    # 3. Fallback: Verifica lições na página principal (caso o site mude)
    licoes_main = page.eles("xpath://li[contains(@class, 'border-t-gray-200')]", timeout=2)
    if len(licoes_main) > 0:
        return "LISTA_LICOES"

    return "DESCONHECIDA"


def iniciar_robo(page: ChromiumPage):
    """
    Orquestrador Inteligente: Identifica o contexto e executa as ações certas.
    """
    print("🤖 [Bot] Conectado e mapeando a tela atual...")

    try:
        tela_atual = identificar_tela(page)
        print(f"📍 [Bot] Contexto detectado: {tela_atual}")

        if tela_atual == "DASHBOARD":
            print("➡️  [Bot] Vamos para a lista de lições...")
            clicar_botao_study(page)
            page.wait(random.uniform(2.5, 4.0))
            percorrer_licoes(page)

        elif tela_atual == "LISTA_LICOES":
            print("➡️  [Bot] Já estamos na lista. Iniciando a varredura!")
            percorrer_licoes(page)

        elif tela_atual == "LICAO_CONCLUIDA":
            print("↩️  [Bot] Dentro de uma lição pronta. Retornando...")
            page.back()
            page.wait(random.uniform(2.5, 4.0))
            percorrer_licoes(page)

        elif tela_atual == "LICAO_ATIVA":
            print("➡️  [Bot] Já dentro de uma lição! Executando todas as atividades...")
            _executar_licao_completa(page, 0)

        elif tela_atual == "ATIVIDADE_EM_ANDAMENTO":
            print("➡️  [Bot] Dentro de uma atividade. Resolvendo e continuando...")
            ctx = _pegar_iframe(page) or page
            resultado = executar_handler(ctx, page, nome_atividade="atividade_em_andamento")
            if resultado == "PRECISA_IA_FINAL_TASK":
                from automacao.gemini_solver import resolver_atividade_visualmente
                resolver_atividade_visualmente(page)
            # Continua o loop da lição após resolver a atividade atual
            _executar_licao_completa(page, 0)

        else:
            print("❓ [Bot] Não consegui determinar a página.")
            print("   Vá para a tela 'Home' ou de 'Lições' antes de apertar 'Robô'.")

        print("\n🤖 [Bot] Rotina principal finalizada!")

    except Exception as e:
        print(f"❌ [Bot] Erro catastrófico durante a automação: {e}")

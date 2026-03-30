"""
Ponto de entrada principal para a lógica do bot de inglês.
Recebe o driver (navegador aberto) e coordena as ações.
"""
from selenium.webdriver.chrome.webdriver import WebDriver
import time

from automacao.actions import (
    clicar_botao_study,
    obter_quantidade_licoes,
    entrar_na_licao,
    verificar_se_licao_completa,
    coletar_dados_licao,
    entrar_proxima_atividade_da_licao
)

import random

def percorrer_licoes(driver: WebDriver):
    """
    Controla o fluxo principal: olha quantas lições existem,
    entra em cada uma e verifica se já foi feita. Se foi, volta.
    Se não, para e inicia a lição atual.
    """
    total = obter_quantidade_licoes(driver)
    print(f"🔍 [Bot] Total de lições visíveis na tela: {total}")
    
    if total == 0:
        print("❌ [Bot] Nenhuma lição identificada com as classes informadas.")
        return

    # Usando base 1 para o XPath
    for i in range(1, total + 1):
        if i > 1:
            tempo_espera = random.randint(5, 12)
            print(f"⏳ [Bot] Pausa humana de {tempo_espera}s antes de ir para a próxima...")
            time.sleep(tempo_espera)

        print(f"\n🔄 [Bot] Verificando a lição {i} de {total}...")
        
        sucesso = entrar_na_licao(driver, i)
        if not sucesso:
            # Pode ser que fosse uma lição travada de nível superior que não deixa clicar
            print(f"⚠️  [Bot] Não foi possível entrar na lição {i}. Pular...")
            continue
            
        completa = verificar_se_licao_completa(driver)
        
        if completa:
            print(f"↩️  [Bot] Lição {i} foi concluída anteriormente. Voltando para a lista...")
            driver.back()
            # Ao voltar a página, damos um tempinho para o React/DOM renderizar as LIs novamente
            time.sleep(3)
        else:
            print(f"🎯 [Bot] BINGO! A lição vazia ou incompleta é a {i}. Pronta para a automação!")
            # coletar_dados_licao(driver) <-- Comentado para não salvar HTML/Print toda vez
            # PARAR O LOOP - Encontramos a lição alvo.
            
            # Entra na próxima atividade pendente (ex: Final task)
            entrar_proxima_atividade_da_licao(driver)
            break

from selenium.webdriver.common.by import By

def identificar_tela(driver: WebDriver) -> str:
    """Verifica os elementos na tela para deduzir onde o usuário está no momento."""
    
    # 1. Verifica se estamos na tela com a lista de lições.
    licoes = driver.find_elements(By.XPATH, "//li[contains(@class, 'border-t-gray-200')]")
    if len(licoes) > 0:
        return "LISTA_LICOES"
        
    # 2. Verifica se estamos na Dashboard / Home (onde fica o botão Study).
    botoes_study = driver.find_elements(By.XPATH, "//button[normalize-space()='Study']")
    if len(botoes_study) > 0:
        return "DASHBOARD"
        
    # 3. Verifica se estamos dentro de uma lição (tem o iframe do lesson-player)
    iframes_licao = driver.find_elements(By.XPATH, "//iframe[contains(@src, 'lesson-player')]")
    if len(iframes_licao) > 0:
        # Pula para o iframe para investigar o estado interno
        driver.switch_to.frame(iframes_licao[0])
        try:
            # Verifica se caiu em uma lição já concluída ("Retake lesson", "Pass")
            xpath_sucesso = (
                "//*[contains(@class, 'passed-or-completed-message')] | "
                "//*[contains(text(), 'Retake lesson')] | "
                "//span[contains(text(), 'Pass')]"
            )
            mensagens_conclusao = driver.find_elements(By.XPATH, xpath_sucesso)
            if len(mensagens_conclusao) > 0:
                driver.switch_to.default_content()
                return "LICAO_CONCLUIDA"
            
            # Verifica se estamos na visão geral da lição (Intro, Quiz, Final task etc)
            etapas_overview = driver.find_elements(By.XPATH, "//ol[contains(@class, 'steps')]/li")
            if len(etapas_overview) > 0:
                driver.switch_to.default_content()
                return "LICAO_ATIVA" # A lição tá aberta pronta para próxima atividade

            driver.switch_to.default_content()
            return "ATIVIDADE_EM_ANDAMENTO"
            
        except Exception as e:
            driver.switch_to.default_content()
            return "DENTRO_DA_LICAO_BARE"
            
    # Caso nenhuma se aplique
    return "DESCONHECIDA"


def iniciar_robo(driver: WebDriver):
    """
    Orquestrador Inteligente: Identifica o contexto onde o usuário está
    na plataforma e executa as ações apropriadas.
    """
    print("🤖 [Bot] Conectado e mapeando a tela atual...")
    
    try:
        tela_atual = identificar_tela(driver)
        print(f"📍 [Bot] Contexto detectado: {tela_atual}")
        
        if tela_atual == "DASHBOARD":
            print("➡️  [Bot] Vamos para a lista de lições...")
            clicar_botao_study(driver)
            time.sleep(3) # Aguarda transição do React
            percorrer_licoes(driver)
            
        elif tela_atual == "LISTA_LICOES":
            print("➡️  [Bot] Já estamos na lista. Iniciando a varredura!")
            percorrer_licoes(driver)
            
        elif tela_atual == "LICAO_CONCLUIDA":
            print("↩️  [Bot] Você ligou o bot dentro de uma lição pronta. Retornando em 3s...")
            driver.back()
            time.sleep(3)
            # Ele cai de volta na lista, então roda a detecção de lições
            percorrer_licoes(driver)
            
        elif tela_atual == "LICAO_ATIVA":
            print("➡️  [Bot] Você já está dentro de uma lição na visão de tópicos! Indo direto para a Final Task/pendência...")
            entrar_proxima_atividade_da_licao(driver)
            
        elif tela_atual == "ATIVIDADE_EM_ANDAMENTO":
            print("➡️  [Bot] Opa, você já está dentro de alguma atividade sendo feita. Aqui faremos a lógica do Quiz/Tarefa.")
            from automacao.gemini_solver import resolver_atividade_visualmente
            resolver_atividade_visualmente(driver)
            
        else:
            print("❓ [Bot] Não consegui determinar a página. Você está logado no lugar certo?")
            print("   Tente ir para a tela 'Home' ou tela de 'Lições' antes de apertar em 'Robô'.")
            
        print("\n🤖 [Bot] Rotina principal finalizada!")
        
    except Exception as e:
        print(f"❌ [Bot] Ocorreu um erro catastrófico durante a automação: {e}")

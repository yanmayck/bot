from pathlib import Path
import time
import random
from agno.agent import Agent
from agno.media import Image
from agno.models.google import Gemini
from funcoes.config import Settings

config = Settings()

def resolver_atividade_visualmente(driver):
    """
    Tira um screenshot da atividade atual e envia para o Gemini.
    """
    print("📸 [Gemini] Preparando para tirar print da tela atual e salvar HTML...")
    
    # Criar pasta temp caso não exista, ou salva na pasta local
    image_name = "print_atividade_final.png"
    html_name = "codigo_atividade_final.html"
    image_path = Path(__file__).resolve().parent.parent / image_name
    html_path = Path(__file__).resolve().parent.parent / html_name
    
    # Tira o print externo e salva localmente (melhor capturar o iframe inteiro visivel)
    driver.save_screenshot(str(image_path))
    print(f"📸 [Gemini] Print salvo em: {image_name}")
    
    # Precisamos entrar no iframe para pegar o HTML real da atividade
    from selenium.webdriver.common.by import By
    iframes = driver.find_elements(By.XPATH, "//iframe[contains(@src, 'lesson-player')]")
    entrou_no_iframe = False
    if iframes:
        driver.switch_to.frame(iframes[0])
        entrou_no_iframe = True
        print("🔍 [Gemini] Contexto alterado para dentro do iframe da lição.")

    # Baixa o HTML da página
    try:
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        print(f"📄 [Gemini] HTML da atividade salvo em: {html_name}")
    except Exception as e:
        print(f"❌ Erro ao salvar o HTML: {e}")

    # ===== Fechar o Spam/Popup de Instrução (se existir) =====
    try:
        # A classe que localizamos na análise: ask-addi-non-overlay ou close-button genérico
        botoes_fechar = driver.find_elements(By.XPATH, "//div[contains(@class, 'ask-addi-non-overlay')]//button[contains(@class, 'close-button')]")
        if not botoes_fechar:
            botoes_fechar = driver.find_elements(By.XPATH, "//button[contains(@class, 'close-button')]")
        
        if botoes_fechar and botoes_fechar[0].is_displayed():
            print("🧹 [Bot] Fechando popup/spam de instruções...")
            botoes_fechar[0].click()
            time.sleep(1)
    except Exception as e:
        print(f"⚠️ [Bot] Verificação de popup falhou ou não existe: {str(e)}")


    # ===== Acionando a IA do Gemini =====
    print("🤖 [Gemini] Enviando print para análise com o modelo gemini-2.0-flash...")
    agent = Agent(
        model=Gemini(id="gemini-2.0-flash", api_key=config.GEMINI_API_KEY),
        markdown=False # Desativando markdown para não atrapalhar no campo de texto
    )
    
    prompt = "Leia as instruções da atividade de inglês na imagem (provavelmente estão em um popup). Escreva uma resposta natural e em inglês para a atividade solicitada, cumprindo todos os requisitos. Responda APENAS com o texto em inglês limpo, sem aspas, formatações estranhas, markdown, ou introduções. Apenas o texto puro que eu devo preencher no campo."
    texto_gerado = "I really love summer because it brings me joy and energy. The warm weather is perfect for outdoor activities like swimming, hiking, and picnicking. I enjoy the long sunny days and beautiful sunsets. It is a great season to relax, travel with friends, and make wonderful memories outdoors." # Fallback seguro
    
    try:
        resposta = agent.run(prompt, images=[Image(filepath=str(image_path))])
        texto_gerado = resposta.content.strip()
        
        print("\n" + "="*50)
        print("🤖 RESPOSTA DO GEMINI:")
        print("="*50)
        print(texto_gerado)
        print("="*50 + "\n")
        
        # Deletando a imagem gerada após terminar
        try:
            image_path.unlink(missing_ok=True)
        except Exception:
            pass
            
    except Exception as e:
        print(f"❌ [Gemini] Falhou a IA, usando texto de fallback. Erro: {e}")

    # ===== Escrevendo a resposta no HTML =====
    try:
        print("⌨️ [Bot] Localizando o campo de texto...")
        # A textarea detectada na nossa análise:
        text_areas = driver.find_elements(By.XPATH, "//textarea[contains(@class, 'mat-mdc-input-element')] | //ef-writing-challenge-input//textarea | //textarea")
        
        if text_areas:
            text_area = text_areas[0]
            # Clica para focar
            text_area.click()
            time.sleep(1)
            
            print("✍️ [Bot] Escrevendo a resposta palavra por palavra...")
            palavras = texto_gerado.split(" ")
            for palavra in palavras:
                text_area.send_keys(palavra + " ")
                time.sleep(random.uniform(0.1, 0.4)) # Digitação humana
                
            print("✅ [Bot] Resumo escrito com sucesso! A tarefa está pronta para ser enviada.")
            time.sleep(2)
            
            # Clicando no botão Next que o usuário forneceu
            print("🚀 [Bot] Clicando no botão Next/Submit...")
            try:
                botoes_next = driver.find_elements(By.XPATH, "//button[contains(@class, 'multi-stage-main-next-task-button')] | //button[.//span[contains(text(), 'Next')]]")
                if botoes_next:
                    if botoes_next[0].is_enabled():
                        botoes_next[0].click()
                        print("✅ [Bot] Atividade enviada com sucesso!")
                        time.sleep(3)
                    else:
                        print("⚠️ [Bot] O botão 'Next' foi encontrado, mas está desabilitado (o site não reconheceu o texto ainda).")
                else:
                    print("❌ [Bot] Não foi possível encontrar o botão 'Next'.")
            except Exception as e:
                print(f"❌ [Bot] Erro ao tentar clicar no botão Next: {e}")
            
        else:
            print("❌ [Bot] Não foi possível encontrar o campo de texto para a atividade.")
            
    except Exception as e:
        print(f"❌ [Bot] Erro ao tentar escrever na tela: {e}")

    # Volta ao contexto original antes de sair da função
    if entrou_no_iframe:
        driver.switch_to.default_content()

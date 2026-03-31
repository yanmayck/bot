"""
handlers.py — Identificadores e resolutores nativos de cada tipo de atividade da EF English Live.

Hierarquia de detecção (executar nesta ordem):
  1. FIM DE ETAPA (qualquer tipo já concluído) → clicar "Start next step"
  2. TAP-TO-RECORD (Expressions com gravação) → PULAR com "Skip"
  3. COMMUNICATION / GO FURTHER (leitura/pesquisa) → clicar "Next"
  4. QUIZ / VOCABULARY / LISTENING (ativo) → retornar para IA resolver
  5. FINAL TASK (speaking com microfone) → retornar para IA resolver

Todos os seletores foram derivados da análise dos HTMLs e prints da pasta investigacao/.
"""

import random
import time
from pathlib import Path
from DrissionPage import ChromiumPage

# ─────────────────────────────────────────────────────────────────────────────
# Constantes de seletores (extraídas dos HTMLs investigados)
# ─────────────────────────────────────────────────────────────────────────────

# Universais — aparecem em QUALQUER atividade quando concluída
SEL_FIM_ETAPA_COMPONENTE  = "tag:ef-end-of-step-summary"
SEL_FIM_ETAPA_TITULO      = "xpath://h1[@translation-key='end-of-step.step-passed']"
SEL_BTN_PROXIMO_PASSO     = "xpath://button[@ef-translate='end-of-step.start-next-step']"

# Tap-to-record (Expressions — Speaking)
SEL_TASK_TAP_TO_RECORD    = "xpath://task[contains(@class,'tap-to-record')]"
SEL_BTN_GRAVADOR          = "xpath://button[contains(@class,'recorder-btn')]"
SEL_BTN_SKIP              = "xpath://button[contains(@class,'skip-task-button')]"
SEL_BTN_NEXT_TASK         = "xpath://button[contains(@class,'next-task-button')]"
SEL_FEEDBACK_ERRADO       = "xpath://*[contains(@class,'speech-action-control') and contains(@class,'incorrect')]"
SEL_TASK_CONCLUIDA        = "xpath://*[contains(@class,'passed') and contains(@class,'progress')]"

# Communication / Go further (leitura pura — sem interação obrigatória)
# Identificado pela AUSÊNCIA de task.tap-to-record e ef-end-of-step-summary
# e pela presença de .next-task-button com conteúdo textual não interativo

# Quiz / Vocabulary / Listening (atividade com lista de sub-atividades)
SEL_ACTIVITY_LIST         = "tag:ef-activity-list-state-container"
SEL_ACTIVITY_NAVIGATOR    = "tag:ef-activity-navigator"

# Final Task (iframe com permissão de microfone)
SEL_IFRAME_MICROFONE      = "xpath://iframe[@allow='microphone']"

# Quiz de múltipla escolha (Vocabulary, Quiz, Listening)
SEL_OPTION_BUTTON         = "xpath://button[contains(@class,'option-button')]"
SEL_OPTION_CORRETA        = "xpath://button[contains(@class,'option-button') and contains(@class,'correct')]"
SEL_OPTION_INCORRETA      = "xpath://button[contains(@class,'option-button') and contains(@class,'incorrect')]"
SEL_OPTION_NAO_AVALIADA   = "xpath://button[contains(@class,'option-button') and contains(@class,'not-assessed')]"

# Tela de resumo após completar uma sub-atividade (ex: "3/3 Correct answers - Passed")
SEL_END_OF_ACTIVITY       = "tag:ef-end-of-activity-summary"
SEL_BTN_END_OF_ACTIVITY   = "xpath://button[@data-qa='end-of-activity-next-button']"

# Categorização (arrastar/clicar opção para um target)
SEL_CATEG_TARGET          = "xpath://ef-categorisation-task-item[@type='target']"
SEL_CATEG_OPTION          = "xpath://ef-categorisation-task-item[@type='option']"

# Matching (parear itens — matching-option-wp)
SEL_MATCHING_DEFAULT      = "xpath://*[contains(@class,'matching-option-wp') and contains(@class,'default')]"
SEL_MATCHING_CORRECT      = "xpath://*[contains(@class,'matching-option-wp') and contains(@class,'correct')]"

# Vídeo + Quiz
SEL_BTN_PLAY_VIDEO        = "xpath://button[@data-qa='media-playback-control']"

# Fill-in-the-gap (selection-gap-button + deselected options)
SEL_GAP_BUTTON            = "xpath://button[contains(@class,'selection-gap-button')]"
SEL_GAP_OPTION_DESELECTED = "xpath://button[contains(@class,'deselected')]"

# Botão fechar (X) — presente em quase todas as atividades abertas
SEL_BTN_FECHAR            = "xpath://button[contains(@class,'close-button')]"

# Indicador de etapa concluída com estrela (circle summary passed)
SEL_STEP_PASSED_STAR      = "xpath://div[contains(@class,'circle') and contains(@class,'summary') and contains(@class,'passed')]"

# Contador de atividades (ex: "8/8 activities")
SEL_CONTADOR_ATIVIDADES   = "xpath://*[contains(@class,'msg-activity-counter')]"


# ─────────────────────────────────────────────────────────────────────────────
# Tipos de atividade (retornados por identificar_tipo_atividade)
# ─────────────────────────────────────────────────────────────────────────────
TIPO_FIM_ETAPA           = "FIM_ETAPA"           # qualquer tipo já completado → clicar "Start next step"
TIPO_TAP_TO_RECORD       = "TAP_TO_RECORD"       # Expressions speaking → pular
TIPO_MULTIPLA_ESCOLHA    = "MULTIPLA_ESCOLHA"    # Quiz/Vocabulary → clicar opção correta
TIPO_CATEGORIZACAO       = "CATEGORIZACAO"       # Arrastar/clicar option para target
TIPO_MATCHING            = "MATCHING"            # Parear itens (matching-option-wp)
TIPO_VIDEO_QUIZ          = "VIDEO_QUIZ"          # Vídeo seguido de option-buttons
TIPO_FILL_GAP            = "FILL_GAP"            # Preencher lacunas (selection-gap-button)
TIPO_COMMUNICATION       = "COMMUNICATION"       # Go further / leitura → clicar Next
TIPO_LISTA_ATIVIDADES    = "LISTA_ATIVIDADES"    # navigator de sub-atividades
TIPO_FINAL_TASK          = "FINAL_TASK"          # Speaking final → Gemini
TIPO_DESCONHECIDO        = "DESCONHECIDO"


# ─────────────────────────────────────────────────────────────────────────────
# Debug — dump do estado do iframe quando algo falha
# ─────────────────────────────────────────────────────────────────────────────

_DEBUG_DIR = Path(__file__).resolve().parent.parent / "debug"


def dump_debug_iframe(ctx, page, prefixo: str = "debug"):
    """
    Salva o HTML do iframe atual e um screenshot da tela para facilitar a inspeção
    quando o handler falha. Os arquivos vão para a pasta debug/ na raiz do projeto.
    """
    _DEBUG_DIR.mkdir(exist_ok=True)
    html_path = _DEBUG_DIR / f"{prefixo}_iframe.html"
    png_path = _DEBUG_DIR / f"{prefixo}_tela.png"

    # HTML do iframe (contexto onde o bot estava operando)
    try:
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(ctx.html)
        print(f"   📄 Debug HTML salvo → debug/{prefixo}_iframe.html")
    except Exception as e:
        print(f"   ⚠️ Falha ao salvar HTML de debug: {e}")

    # Screenshot da tela completa (fora do iframe — visão real)
    try:
        page.get_screenshot(path=str(_DEBUG_DIR), name=f"{prefixo}_tela.png")
        print(f"   🖼️  Debug screenshot → debug/{prefixo}_tela.png")
    except Exception as e:
        print(f"   ⚠️ Falha ao salvar screenshot de debug: {e}")

    print(f"   🔍 Analise os arquivos em debug/ para entender o estado da tela.")


# ─────────────────────────────────────────────────────────────────────────────
# Utilitários internos
# ─────────────────────────────────────────────────────────────────────────────

def _existe(ctx, seletor: str, timeout: int = 3) -> bool:
    """
    Retorna True se o elemento existir no contexto dado.
    DrissionPage v4 retorna False (não None) quando não encontra — usar bool().
    """
    try:
        el = ctx.ele(seletor, timeout=timeout)
        return bool(el)
    except Exception:
        return False


def _espera_humana(min_s: float = 0.8, max_s: float = 1.8):
    time.sleep(random.uniform(min_s, max_s))


# ─────────────────────────────────────────────────────────────────────────────
# Identificação do tipo de atividade
# ─────────────────────────────────────────────────────────────────────────────

def identificar_tipo_atividade(ctx) -> str:
    """
    Analisa o contexto do iframe (ou página) e retorna o tipo de atividade presente.

    Parâmetro ctx: frame retornado por _pegar_iframe() — nunca a page principal.

    Ordem de checagem:
      1. Fim de etapa (ef-end-of-step-summary + "Step passed!")
      2. Tap-to-record (task.tap-to-record ou .recorder-btn)
      3. Final Task (iframe com allow="microphone")
      4. Lista de atividades (ef-activity-list-state-container)
      5. Communication pura (next-task-button sem os anteriores)
      6. Desconhecido
    """

    # 1. FIM DE ETAPA — exige o h1 "Step passed!" visível (componente sozinho pode estar oculto)
    if _existe(ctx, SEL_FIM_ETAPA_TITULO):
        return TIPO_FIM_ETAPA

    # 2. TAP-TO-RECORD — Expressions com gravação de voz
    if _existe(ctx, SEL_TASK_TAP_TO_RECORD) or _existe(ctx, SEL_BTN_GRAVADOR):
        return TIPO_TAP_TO_RECORD

    # 3. MATCHING — matching-option-wp default (itens sem par)
    if _existe(ctx, SEL_MATCHING_DEFAULT):
        return TIPO_MATCHING

    # 4. CATEGORIZAÇÃO — ef-categorisation-task-item com targets e options
    if _existe(ctx, SEL_CATEG_TARGET) and _existe(ctx, SEL_CATEG_OPTION):
        return TIPO_CATEGORIZACAO

    # 4. FILL-IN-THE-GAP — selection-gap-button presente
    if _existe(ctx, SEL_GAP_BUTTON):
        return TIPO_FILL_GAP

    # 5. VÍDEO + QUIZ — botão de play presente
    if _existe(ctx, SEL_BTN_PLAY_VIDEO):
        return TIPO_VIDEO_QUIZ

    # 6. MÚLTIPLA ESCOLHA — option-button visível (Vocabulary, Quiz)
    if _existe(ctx, SEL_OPTION_BUTTON):
        return TIPO_MULTIPLA_ESCOLHA

    # 4. FINAL TASK — iframe dedicado com permissão de microfone
    if _existe(ctx, SEL_IFRAME_MICROFONE):
        return TIPO_FINAL_TASK

    # 4. LISTA DE ATIVIDADES — Quiz, Vocabulary, Listening (com navegador de sub-atividades)
    if _existe(ctx, SEL_ACTIVITY_LIST) or _existe(ctx, SEL_ACTIVITY_NAVIGATOR):
        return TIPO_LISTA_ATIVIDADES

    # 5. COMMUNICATION / GO FURTHER — tem botão Next mas sem os elementos acima
    if _existe(ctx, SEL_BTN_NEXT_TASK):
        return TIPO_COMMUNICATION

    return TIPO_DESCONHECIDO


# ─────────────────────────────────────────────────────────────────────────────
# Handler 1 — Fim de Etapa (universal)
# ─────────────────────────────────────────────────────────────────────────────

def resolver_fim_etapa(ctx, page) -> bool:
    """
    Clica no botão de avanço após uma etapa concluída.
    Tenta 'Start next step' primeiro; se não achar, usa o 'Next' genérico.
    Retorna True se conseguiu clicar, False caso contrário.
    """
    print("🏁 [Handler] Etapa concluída detectada. Procurando botão de avanço...")

    candidatos = [
        # Botão "Start next step" (fim de lição/etapa completa)
        (SEL_BTN_PROXIMO_PASSO, "Start next step"),
        # Botão "Next" genérico (avança dentro da atividade)
        (SEL_BTN_NEXT_TASK, "Next (next-task-button)"),
        # Fallback por texto
        ("xpath://button[.//span[contains(text(),'Next') or contains(text(),'Start')]]", "Next/Start (texto)"),
    ]

    for seletor, nome in candidatos:
        try:
            btn = ctx.ele(seletor, timeout=5)
            if btn and not _esta_desabilitado(btn):
                print(f"   ✅ Botão encontrado: {nome}")
                btn.scroll.to_see()
                _espera_humana(0.5, 1.2)
                btn.click()
                print("✅ [Handler] Avançou para a próxima etapa!")
                _espera_humana(2.5, 4.0)
                verificar_etapa_concluida_e_fechar(ctx, page)
                return True
        except Exception:
            continue

    print("⚠️ [Handler] Nenhum botão de avanço encontrado.")
    return False


# ─────────────────────────────────────────────────────────────────────────────
# Handler 2 — Múltipla Escolha (Vocabulary, Quiz)
# ─────────────────────────────────────────────────────────────────────────────

def verificar_etapa_concluida_e_fechar(ctx, page) -> bool:
    """
    Verifica se a etapa foi concluída (circle.summary.passed com estrela).
    Se sim, clica no botão X (close-button) para sair e ir para a próxima lição.
    Retorna True se fechou, False se não havia etapa concluída.
    """
    if _existe(ctx, SEL_STEP_PASSED_STAR, timeout=2):
        print("   ⭐ Etapa concluída com estrela! Clicando X para sair...")
        btn_fechar = ctx.ele(SEL_BTN_FECHAR, timeout=5)
        if btn_fechar:
            _espera_humana(0.5, 1.0)
            btn_fechar.click()
            print("   ✅ Fechou a atividade. Indo para próxima lição...")
            _espera_humana(2.0, 3.0)
            return True
        print("   ⚠️ Estrela detectada mas botão X não encontrado.")
    return False


def _clicar_proximo_disponivel(ctx, page) -> bool:
    """
    Tenta clicar qualquer botão de avanço disponível na ordem de prioridade:
      1. end-of-activity Next  (data-qa="end-of-activity-next-button")
      2. next-task-button habilitado
      3. Start next step (fim de etapa)
    Retorna True se clicou, False se não encontrou nenhum.
    Se não encontrar nenhum, salva debug.
    """
    candidatos = [
        (SEL_BTN_END_OF_ACTIVITY, "end-of-activity Next"),
        (SEL_BTN_NEXT_TASK,       "next-task-button"),
        (SEL_BTN_PROXIMO_PASSO,   "Start next step"),
    ]
    for seletor, nome in candidatos:
        try:
            btn = ctx.ele(seletor, timeout=3)
            if btn and not _esta_desabilitado(btn):
                _espera_humana(0.4, 0.8)
                btn.click()
                print(f"   ➡ Clicado: {nome}")
                _espera_humana(1.5, 2.5)
                # Se a etapa foi concluída (estrela), retorna "FECHOU"
                if verificar_etapa_concluida_e_fechar(ctx, page):
                    return "FECHOU"
                return "AVANCOU"
        except Exception:
            continue
    return False


def resolver_multipla_escolha(ctx, page) -> bool:
    """
    Atividade de múltipla escolha (option-button).

    Fluxo por questão:
      1. Checa fim de atividade (ef-end-of-activity-summary) → clica Next
      2. Checa fim de etapa (Step passed!) → avança
      3. Busca opções not-assessed → clica todas
      4. Aguarda feedback do site
      5. Se houver incorretas → clica a correta revelada
      6. Clica Next (qualquer botão disponível)
      7. Se não achar nenhum botão → salva debug
    """
    print("🎯 [Handler] Múltipla escolha detectada. Respondendo questões...")

    sem_acao_consecutivo = 0

    for q in range(80):

        # ── 1. Tela de resumo da atividade (Passed / score) ──────────────────
        if _existe(ctx, SEL_END_OF_ACTIVITY, timeout=2):
            print(f"   🏆 [Q {q+1}] Resumo da atividade detectado. Clicando Next...")
            if _clicar_proximo_disponivel(ctx, page):
                sem_acao_consecutivo = 0
                continue
            # Se não achou botão no resumo, salva debug e sai
            dump_debug_iframe(ctx, page, prefixo=f"multipla_escolha_Q{q+1}_sem_botao_resumo")
            return False

        # ── 2. Fim de etapa (Step passed!) ───────────────────────────────────
        if _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=2):
            print(f"   🏁 [Q {q+1}] 'Step passed!' — Avançando...")
            return resolver_fim_etapa(ctx, page)

        # ── 3. Mapeia opções não respondidas ─────────────────────────────────
        nao_avaliadas = ctx.eles(SEL_OPTION_NAO_AVALIADA, timeout=4)
        total_opcoes  = ctx.eles(SEL_OPTION_BUTTON, timeout=2)
        n_nao = len(nao_avaliadas) if nao_avaliadas else 0
        n_tot = len(total_opcoes)  if total_opcoes  else 0
        print(f"   📋 [Q {q+1}] {n_tot} opções | {n_nao} não respondidas")

        if nao_avaliadas:
            sem_acao_consecutivo = 0
            # Clica cada opção não avaliada
            for opcao in nao_avaliadas:
                _espera_humana(0.4, 0.8)
                try:
                    opcao.click()
                except Exception:
                    pass
                _espera_humana(0.8, 1.4)

            # Aguarda feedback e corrige se necessário
            _espera_humana(0.5, 1.0)
            incorretas = ctx.eles(SEL_OPTION_INCORRETA, timeout=2)
            if incorretas:
                corretas = ctx.eles(SEL_OPTION_NAO_AVALIADA, timeout=2)
                for c in (corretas or []):
                    _espera_humana(0.3, 0.6)
                    try:
                        c.click()
                    except Exception:
                        pass
                    _espera_humana(0.5, 1.0)

        # ── 4. Avança para próxima questão ───────────────────────────────────
        avanço = _clicar_proximo_disponivel(ctx, page)
        if avanço == "FECHOU":
            return True  # etapa concluída, estrela detectada, X clicado — sai
        elif avanço:
            sem_acao_consecutivo = 0
        else:
            sem_acao_consecutivo += 1
            print(f"   ⚠️ [Q {q+1}] Nenhum botão de avanço encontrado ({sem_acao_consecutivo}x)")
            _espera_humana(2.0, 3.0)

            if sem_acao_consecutivo >= 3:
                print("   🐛 Travado sem ação. Salvando debug...")
                dump_debug_iframe(ctx, page, prefixo=f"multipla_escolha_Q{q+1}_travado")
                return False

    print("⚠️ [Handler] Limite de questões atingido.")
    return False


# ─────────────────────────────────────────────────────────────────────────────
# Handler — Matching
# ─────────────────────────────────────────────────────────────────────────────

def resolver_matching(ctx, page) -> bool:
    """
    Atividade de matching: cada item 'default' precisa encontrar seu par correto.

    Estratégia brute-force:
      1. Pega todos os items 'default' (sem par ainda)
      2. Clica item[0] (seleciona) → clica item[1] (tenta parear)
      3. Aguarda feedback
      4. Se item[0] virou 'correct' → acertou, pega nova lista de defaults
      5. Se ainda 'default' → clica item[0] de novo, tenta item[2], etc.
      6. Repete até todos os defaults virarem correct
      7. Clica Next / end-of-activity
    """
    print("🔗 [Handler] Matching detectado. Pareando itens...")

    max_tentativas = 200
    tentativa = 0

    while tentativa < max_tentativas:

        # Fim de atividade ou etapa?
        if _existe(ctx, SEL_END_OF_ACTIVITY, timeout=2):
            print("   🏆 Resumo da atividade. Clicando Next...")
            _clicar_proximo_disponivel(ctx, page)
            return True
        if _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=2):
            print("   🏁 'Step passed!' Avançando...")
            return resolver_fim_etapa(ctx, page)

        # Busca todos os items sem par
        defaults = ctx.eles(SEL_MATCHING_DEFAULT, timeout=4)
        n = len(defaults) if defaults else 0

        if n == 0:
            # Todos pareados — tenta avançar
            print("   ✅ Todos pareados! Avançando...")
            if _clicar_proximo_disponivel(ctx, page):
                return True
            _espera_humana(1.5, 2.5)
            tentativa += 1
            continue

        if n < 2:
            # Só 1 default restante — aguarda (pode estar animando)
            _espera_humana(1.5, 2.5)
            tentativa += 1
            continue

        print(f"   🔍 [T{tentativa+1}] {n} itens sem par. Testando combinações...")

        # Pega o primeiro item default como âncora
        ancora = defaults[0]

        # Tenta parear com cada outro default
        for i in range(1, len(defaults)):
            tentativa += 1
            candidato = defaults[i]

            # Clica âncora
            try:
                ancora.click()
            except Exception:
                break
            _espera_humana(0.4, 0.7)

            # Clica candidato
            try:
                candidato.click()
            except Exception:
                break
            _espera_humana(1.0, 1.8)  # aguarda feedback

            # Verifica se a âncora virou correct
            defaults_apos = ctx.eles(SEL_MATCHING_DEFAULT, timeout=2)
            n_apos = len(defaults_apos) if defaults_apos else 0

            if n_apos < n:
                # Diminuiu — acertou pelo menos um par
                print(f"   ✔ Par encontrado! Restam {n_apos} defaults.")
                break
            # Errou — tenta próximo candidato

    print("⚠️ [Handler] Limite de tentativas em matching.")
    return False


# Handler — Fill-in-the-Gap
# ─────────────────────────────────────────────────────────────────────────────

def resolver_fill_gap(ctx, page) -> bool:
    """
    Atividade de preencher lacunas (selection-gap-button + deselected options).

    Fluxo por gap:
      1. Clica o gap (selection-gap-button) para selecioná-lo
      2. Tenta cada opção deselected uma por vez
      3. Se a opção virar disabled → acertou, vai para o próximo gap
      4. Se nenhuma acertou → tenta próximo gap (roda novamente depois)
      5. Repete até não haver mais gaps ou fim de etapa
    """
    print("✏️  [Handler] Fill-in-the-gap detectado.")

    max_iter = 100
    sem_progresso = 0

    for it in range(max_iter):

        if _existe(ctx, SEL_END_OF_ACTIVITY, timeout=2):
            print("   🏆 Fim de atividade. Avançando...")
            res = _clicar_proximo_disponivel(ctx, page)
            return res != False

        if _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=2):
            return resolver_fim_etapa(ctx, page)

        # Mapeia gaps e opções disponíveis
        gaps     = ctx.eles(SEL_GAP_BUTTON, timeout=4)
        opcoes   = ctx.eles(SEL_GAP_OPTION_DESELECTED, timeout=4)
        n_gaps   = len(gaps)   if gaps   else 0
        n_opcoes = len(opcoes) if opcoes else 0

        if n_gaps == 0 or n_opcoes == 0:
            # Sem gaps ou sem opções — tenta avançar
            res = _clicar_proximo_disponivel(ctx, page)
            if res == "FECHOU":
                return True
            if res:
                return True
            sem_progresso += 1
            if sem_progresso >= 3:
                dump_debug_iframe(ctx, page, prefixo="fill_gap_travado")
                return False
            _espera_humana(1.5, 2.5)
            continue

        print(f"   📝 [It {it+1}] {n_gaps} gaps | {n_opcoes} opções disponíveis")
        sem_progresso = 0
        preencheu_algum = False

        for gap in gaps:
            # Clica o gap para selecioná-lo
            try:
                gap.click()
            except Exception:
                continue
            _espera_humana(0.4, 0.7)

            # Tenta cada opção deselected
            opcoes_atuais = ctx.eles(SEL_GAP_OPTION_DESELECTED, timeout=2)
            if not opcoes_atuais:
                break

            n_antes = len(opcoes_atuais)

            for opcao in opcoes_atuais:
                try:
                    opcao.click()
                except Exception:
                    continue
                _espera_humana(0.8, 1.4)

                # Verifica se alguma opção virou disabled (acertou)
                opcoes_depois = ctx.eles(SEL_GAP_OPTION_DESELECTED, timeout=2)
                n_depois = len(opcoes_depois) if opcoes_depois else 0

                if n_depois < n_antes:
                    # Opção foi aceita (desapareceu da lista de deselected)
                    print(f"   ✔ Gap preenchido! Restam {n_depois} opções.")
                    preencheu_algum = True
                    break
                else:
                    # Errou — clica o gap de novo para reselecionar
                    try:
                        gap.click()
                    except Exception:
                        pass
                    _espera_humana(0.3, 0.6)

            # Se não preencheu este gap, continua tentando no próximo
            if not preencheu_algum:
                continue

            # Recarrega gaps após preencher
            break  # volta ao loop externo para mapear gaps novamente

    print("⚠️ [Handler] Limite de iterações em fill-gap.")
    return False


# Handler — Vídeo + Quiz
# ─────────────────────────────────────────────────────────────────────────────

def resolver_video_quiz(ctx, page) -> bool:
    """
    Atividade com vídeo seguido de perguntas (option-buttons).
    Fluxo:
      1. Clica o botão Play do vídeo
      2. Fica polling até option-buttons aparecerem (vídeo terminou)
      3. Chama resolver_multipla_escolha para responder
    """
    print("🎬 [Handler] Vídeo + Quiz detectado.")

    # Pode haver múltiplos vídeos/rounds — loop até fim de etapa
    max_rounds = 20
    for r in range(max_rounds):

        if _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=2):
            return resolver_fim_etapa(ctx, page)
        if _existe(ctx, SEL_END_OF_ACTIVITY, timeout=2):
            res = _clicar_proximo_disponivel(ctx, page)
            return res != False

        # Clica Play se disponível
        btn_play = ctx.ele(SEL_BTN_PLAY_VIDEO, timeout=3)
        if btn_play:
            print(f"   ▶ [Round {r+1}] Clicando Play...")
            try:
                btn_play.click()
            except Exception:
                pass
            _espera_humana(1.0, 2.0)

            # Polling: espera option-buttons OU botão Next aparecerem (máx 90s)
            print(f"   ⏳ [Round {r+1}] Aguardando fim do vídeo...")
            for _ in range(45):  # 45 × ~2s = ~90s
                if _existe(ctx, SEL_OPTION_BUTTON, timeout=1):
                    print(f"   ✅ [Round {r+1}] Opções apareceram!")
                    break
                if _existe(ctx, SEL_END_OF_ACTIVITY, timeout=1):
                    break
                if _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=1):
                    break
                # Vídeo só de ensino — Next aparece quando termina
                btn_next = ctx.ele(SEL_BTN_NEXT_TASK, timeout=1)
                if btn_next and not _esta_desabilitado(btn_next):
                    print(f"   ➡ [Round {r+1}] Só vídeo, sem quiz. Clicando Next...")
                    res = _clicar_proximo_disponivel(ctx, page)
                    if res == "FECHOU":
                        return True
                    break
                _espera_humana(1.8, 2.2)

        # Se fill-gap apareceu após o vídeo → resolve
        if _existe(ctx, SEL_GAP_BUTTON, timeout=2):
            sucesso = resolver_fill_gap(ctx, page)
            if not sucesso:
                return False
            continue

        # Se option-buttons disponíveis → resolve como múltipla escolha
        if _existe(ctx, SEL_OPTION_BUTTON, timeout=2):
            sucesso = resolver_multipla_escolha(ctx, page)
            if not sucesso:
                return False
            continue

        # Sem play e sem opções — pode ser transição
        _espera_humana(2.0, 3.0)

    return False


# Handler — Categorização
# ─────────────────────────────────────────────────────────────────────────────

def resolver_categorizacao(ctx, page) -> bool:
    """
    Atividade de categorização: clica target → clica option → espera feedback.

    Estratégia:
      Para cada target disponível:
        Para cada option disponível na tela:
          1. Clica o target
          2. Clica a option
          3. Aguarda 2-3s (feedback do site)
      Após esgotar todas as combinações → clica Next/end-of-activity.
    Repete rodadas até fim de etapa ou fim de atividade.
    """
    print("🗂️  [Handler] Categorização detectada. Mapeando targets e options...")

    max_rodadas = 20
    for rodada in range(max_rodadas):

        # Fim de atividade ou fim de etapa?
        if _existe(ctx, SEL_END_OF_ACTIVITY, timeout=2):
            print("   🏆 Resumo da atividade. Clicando Next...")
            _clicar_proximo_disponivel(ctx, page)
            return True

        if _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=2):
            print("   🏁 'Step passed!' Avançando...")
            return resolver_fim_etapa(ctx, page)

        # Mapeia targets e options presentes na tela
        targets = ctx.eles(SEL_CATEG_TARGET, timeout=5)
        options = ctx.eles(SEL_CATEG_OPTION, timeout=5)

        n_t = len(targets) if targets else 0
        n_o = len(options) if options else 0
        print(f"   📦 [Rodada {rodada+1}] {n_t} targets | {n_o} options")

        if not targets or not options:
            # Sem elementos — pode ser transição
            _espera_humana(2.0, 3.0)
            continue

        # Para cada target, testa todas as options disponíveis
        for t_idx, target in enumerate(targets):
            options_atuais = ctx.eles(SEL_CATEG_OPTION, timeout=3)
            if not options_atuais:
                break

            for o_idx, option in enumerate(options_atuais):
                # Verifica se ainda há options na tela (podem sumir após acerto)
                if not bool(option):
                    break

                print(f"   🖱 [T{t_idx+1} → O{o_idx+1}] Clicando target...")
                try:
                    btn_target = target.ele("tag:button", timeout=2)
                    if btn_target:
                        btn_target.click()
                    else:
                        target.click()
                except Exception:
                    pass

                _espera_humana(0.4, 0.8)

                print(f"   🖱 [T{t_idx+1} → O{o_idx+1}] Clicando option...")
                try:
                    btn_option = option.ele("tag:button", timeout=2)
                    if btn_option:
                        btn_option.click()
                    else:
                        option.click()
                except Exception:
                    pass

                _espera_humana(2.0, 3.0)  # aguarda feedback do site

                # Se fim de atividade aparecer → sai do loop interno
                if _existe(ctx, SEL_END_OF_ACTIVITY, timeout=1) or \
                   _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=1):
                    break

            # Verifica se não há mais options para continuar com próximo target
            options_restantes = ctx.eles(SEL_CATEG_OPTION, timeout=2)
            if not options_restantes:
                break

        # Após percorrer targets/options → tenta avançar
        clicou = _clicar_proximo_disponivel(ctx, page)
        if clicou:
            _espera_humana(1.5, 2.5)
        else:
            # Sem botão de avanço → salva debug
            print("   🐛 Sem botão de avanço após categorização. Salvando debug...")
            dump_debug_iframe(ctx, page, prefixo="categorizacao_sem_botao")
            return False

    print("⚠️ [Handler] Limite de rodadas em categorização.")
    return False


# ─────────────────────────────────────────────────────────────────────────────
# Handler 3 — Tap-to-Record / Expressions (pular)
# ─────────────────────────────────────────────────────────────────────────────

def resolver_tap_to_record(ctx, page) -> bool:
    """
    Atividade de gravação de voz (Expressions).
    Estratégia: percorre cada task pulsando Skip ou Next até esgotar as tasks.
    Se a task já está correta (classe .passed.progress), clica Next diretamente.
    Se está errada ou em branco, clica Skip.
    Retorna True se conseguiu percorrer todas as tasks.
    """
    print("🎤 [Handler] Atividade Tap-to-Record detectada. Pulando tasks de gravação...")

    max_iteracoes = 30  # segurança contra loop infinito
    iteracao = 0

    while iteracao < max_iteracoes:
        iteracao += 1

        # 1. Verificar se o passo inteiro foi concluído (saiu da task e entrou no summary)
        if _existe(ctx, SEL_FIM_ETAPA_COMPONENTE, timeout=2):
            print("✅ [Handler] Todas as tasks percorridas. Etapa concluída!")
            return resolver_fim_etapa(ctx, page)

        # 2. Verificar se a task atual está correta → clicar Next
        task_passou = _existe(ctx, SEL_TASK_CONCLUIDA, timeout=2)
        btn_next = ctx.ele(SEL_BTN_NEXT_TASK, timeout=3)

        if task_passou and btn_next and not _esta_desabilitado(btn_next):
            print(f"   ✔ [Task {iteracao}] Resposta correta. Clicando Next...")
            _espera_humana(0.5, 1.0)
            btn_next.click()
            _espera_humana(1.5, 2.5)
            continue

        # 3. Tentar clicar Skip (pular task de gravação)
        btn_skip = ctx.ele(SEL_BTN_SKIP, timeout=3)
        if btn_skip:
            print(f"   ⏭ [Task {iteracao}] Pulando task de gravação...")
            _espera_humana(0.5, 1.0)
            btn_skip.click()
            _espera_humana(1.5, 2.5)
            continue

        # 4. Se não há Skip nem Next ativo, pode ser que o botão Next está habilitado de outra forma
        if btn_next and not _esta_desabilitado(btn_next):
            print(f"   ➡ [Task {iteracao}] Clicando Next disponível...")
            _espera_humana(0.5, 1.0)
            btn_next.click()
            _espera_humana(1.5, 2.5)
            continue

        print(f"   ⚠️ [Task {iteracao}] Sem Skip nem Next disponível. Aguardando...")
        _espera_humana(2.0, 3.0)

        # Se ficar preso por muitas iterações, desiste
        if iteracao >= 5:
            print("❌ [Handler] Preso na atividade de gravação. Abortando handler.")
            return False

    print("⚠️ [Handler] Limite de iterações atingido no tap-to-record.")
    return False


def _esta_desabilitado(elemento) -> bool:
    """Verifica se um botão está desabilitado via atributo."""
    try:
        attr = elemento.attr("disabled")
        return attr is not None
    except Exception:
        return False


# ─────────────────────────────────────────────────────────────────────────────
# Handler 3 — Communication / Go Further (leitura pura)
# ─────────────────────────────────────────────────────────────────────────────

def resolver_communication(ctx, page) -> bool:
    """
    Atividade de leitura/pesquisa sem interação obrigatória (Go further).
    Estratégia: clicar Next repetidamente até chegar no fim de etapa.
    Retorna True se concluiu ou chegou no fim de etapa.
    """
    print("📖 [Handler] Atividade Communication/Go further. Avançando sem interação...")

    max_iteracoes = 20
    for i in range(max_iteracoes):

        # Verificar se atingiu o fim de etapa
        if _existe(ctx, SEL_FIM_ETAPA_COMPONENTE, timeout=2):
            print("✅ [Handler] Fim de etapa atingido durante Communication.")
            return resolver_fim_etapa(ctx, page)

        # Clicar Next
        btn_next = ctx.ele(SEL_BTN_NEXT_TASK, timeout=5)
        if btn_next and not _esta_desabilitado(btn_next):
            print(f"   ➡ [Passo {i + 1}] Clicando Next...")
            _espera_humana(0.8, 1.5)
            btn_next.click()
            _espera_humana(1.5, 3.0)
        else:
            # Pode ter chegado no botão "Start next step" direto
            if _existe(ctx, SEL_BTN_PROXIMO_PASSO, timeout=3):
                return resolver_fim_etapa(ctx, page)

            print(f"   ⚠️ [Passo {i + 1}] Nenhum botão Next encontrado. Aguardando...")
            _espera_humana(2.0, 3.0)

    print("⚠️ [Handler] Limite de iterações em Communication. Abortando.")
    return False


# ─────────────────────────────────────────────────────────────────────────────
# Handler 4 — Lista de Atividades (Quiz, Vocabulary, Listening)
# ─────────────────────────────────────────────────────────────────────────────

def verificar_lista_atividades_completa(ctx) -> bool:
    """
    Verifica se todas as sub-atividades de uma lista (Quiz/Vocabulary/Listening)
    já foram concluídas cheecando o contador "X/X activities".
    Retorna True se o contador indica 100% concluído.
    """
    try:
        contador = ctx.ele(SEL_CONTADOR_ATIVIDADES, timeout=5)
        if not contador:
            return False
        texto = contador.text.strip()  # ex: "8/8 activities"
        partes = texto.split("/")
        if len(partes) >= 2:
            atual = partes[0].strip().split()[-1]  # pega o número antes do "/"
            total = partes[1].strip().split()[0]   # pega o número depois do "/"
            return atual == total and atual != "0"
        return False
    except Exception:
        return False


def resolver_lista_atividades(ctx, page) -> str:
    """
    Para atividades com lista de sub-atividades (Quiz, Vocabulary, Listening).
    Verifica se já está concluída. Se sim, avança.
    Se não, retorna "PRECISA_IA" para que o chamador decida usar Gemini.
    Retorna: "CONCLUIDA", "PRECISA_IA", "ERRO"
    """
    print("📋 [Handler] Atividade com lista de sub-atividades detectada...")

    # Checar se o passo inteiro já está concluído (via h1 visível)
    if _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=3):
        print("   ✅ Lista de atividades já concluída ('Step passed!' visível).")
        resolver_fim_etapa(ctx, page)
        return "CONCLUIDA"

    # Checar pelo contador de progresso (ex: "8/8 activities")
    if verificar_lista_atividades_completa(ctx):
        print("   ✅ Contador indica 100% — procurando botão de avanço...")
        if _existe(ctx, SEL_BTN_PROXIMO_PASSO, timeout=5):
            resolver_fim_etapa(ctx, page)
            return "CONCLUIDA"

    # Navegar nativamente pelas sub-atividades sem IA
    max_iter = 50
    for i in range(max_iter):

        # Fim de etapa atingido?
        if _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=2):
            print("   🏁 'Step passed!' detectado. Avançando...")
            resolver_fim_etapa(ctx, page)
            return "CONCLUIDA"

        if verificar_lista_atividades_completa(ctx):
            resolver_fim_etapa(ctx, page)
            return "CONCLUIDA"

        # Sub-atividade é tap-to-record? → pular
        if _existe(ctx, SEL_TASK_TAP_TO_RECORD, timeout=2) or _existe(ctx, SEL_BTN_GRAVADOR, timeout=2):
            btn_skip = ctx.ele(SEL_BTN_SKIP, timeout=3)
            if btn_skip:
                print(f"   ⏭ [Sub {i+1}] tap-to-record → Skip")
                _espera_humana(0.5, 1.0)
                btn_skip.click()
                _espera_humana(1.5, 2.5)
                continue

        # Next habilitado?
        btn_next = ctx.ele(SEL_BTN_NEXT_TASK, timeout=3)
        if btn_next and not _esta_desabilitado(btn_next):
            print(f"   ➡ [Sub {i+1}] Clicando Next...")
            _espera_humana(0.5, 1.2)
            btn_next.click()
            _espera_humana(1.5, 2.5)
            continue

        # Seta direita do navigator (ef-activity-navigator)?
        btn_seta = ctx.ele(
            "xpath://button[.//ef-icon[contains(@class,'right-arrow')] and not(@disabled)]",
            timeout=3,
        )
        if btn_seta:
            print(f"   ➡ [Sub {i+1}] Seta direita → próxima sub-atividade")
            _espera_humana(0.5, 1.0)
            btn_seta.click()
            _espera_humana(1.5, 2.5)
            continue

        # Sem opção — aguarda
        print(f"   ⏳ [Sub {i+1}] Aguardando ação disponível...")
        _espera_humana(2.0, 3.5)

        if i >= 3 and not _existe(ctx, SEL_BTN_NEXT_TASK, timeout=2) and not _existe(ctx, SEL_BTN_SKIP, timeout=2):
            print("   ⚠️ Nenhum botão de avanço encontrado. Abortando.")
            return "ERRO"

    print("⚠️ [Handler] Limite de iterações em lista de atividades.")
    return "ERRO"


# ─────────────────────────────────────────────────────────────────────────────
# Handler 5 — Final Task (Speaking com IA)
# ─────────────────────────────────────────────────────────────────────────────

def resolver_final_task(ctx, page) -> str:
    """
    Final Task — atividade conversacional com microfone.
    Verifica se já concluída. Se sim, avança.
    Se não, retorna "PRECISA_IA" para que o chamador use Gemini.
    Retorna: "CONCLUIDA", "PRECISA_IA"
    """
    print("🎯 [Handler] Final Task detectada...")

    if _existe(ctx, SEL_FIM_ETAPA_TITULO, timeout=3):
        print("   ✅ Final Task já concluída!")
        resolver_fim_etapa(ctx, page)
        return "CONCLUIDA"

    print("   🤖 Final Task incompleta. Passando para IA...")
    return "PRECISA_IA"


# ─────────────────────────────────────────────────────────────────────────────
# Orquestrador principal
# ─────────────────────────────────────────────────────────────────────────────

def executar_handler(ctx, page, nome_atividade: str = "atividade") -> str:
    """
    Ponto de entrada único para o sistema de handlers.

    Detecta o tipo de atividade e executa o handler apropriado.

    Retorna uma string indicando o resultado:
      "AVANCOU"              — handler nativo resolveu e avançou
      "PRECISA_IA_FINAL_TASK"— Final Task: acionar Gemini
      "ERRO"                 — falha durante o handler
    """
    # ── Sempre salva HTML + screenshot antes de agir ─────────────────────────
    prefixo_entrada = nome_atividade.replace(" ", "_").replace("/", "-")[:50]
    _DEBUG_DIR.mkdir(exist_ok=True)
    try:
        with open(_DEBUG_DIR / f"{prefixo_entrada}_entrada.html", "w", encoding="utf-8") as f:
            f.write(ctx.html)
        page.get_screenshot(path=str(_DEBUG_DIR), name=f"{prefixo_entrada}_entrada.png")
        print(f"   📸 Estado da atividade salvo → debug/{prefixo_entrada}_entrada.*")
    except Exception as e:
        print(f"   ⚠️ Falha ao salvar estado de entrada: {e}")

    tipo = identificar_tipo_atividade(ctx)
    print(f"🔎 [Handlers] Tipo de atividade identificado: {tipo}")

    prefixo = prefixo_entrada

    if tipo == TIPO_FIM_ETAPA:
        sucesso = resolver_fim_etapa(ctx, page)
        if not sucesso:
            print("🐛 [Debug] Handler FIM_ETAPA falhou. Salvando estado para inspeção...")
            dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_fim_etapa")
        return "AVANCOU" if sucesso else "ERRO"

    elif tipo == TIPO_MULTIPLA_ESCOLHA:
        sucesso = resolver_multipla_escolha(ctx, page)
        if not sucesso:
            dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_multipla_escolha")
        return "AVANCOU" if sucesso else "ERRO"

    elif tipo == TIPO_FILL_GAP:
        sucesso = resolver_fill_gap(ctx, page)
        if not sucesso:
            dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_fill_gap")
        return "AVANCOU" if sucesso else "ERRO"

    elif tipo == TIPO_VIDEO_QUIZ:
        sucesso = resolver_video_quiz(ctx, page)
        if not sucesso:
            dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_video_quiz")
        return "AVANCOU" if sucesso else "ERRO"

    elif tipo == TIPO_MATCHING:
        sucesso = resolver_matching(ctx, page)
        if not sucesso:
            dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_matching")
        return "AVANCOU" if sucesso else "ERRO"

    elif tipo == TIPO_CATEGORIZACAO:
        sucesso = resolver_categorizacao(ctx, page)
        if not sucesso:
            dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_categorizacao")
        return "AVANCOU" if sucesso else "ERRO"

    elif tipo == TIPO_TAP_TO_RECORD:
        sucesso = resolver_tap_to_record(ctx, page)
        if not sucesso:
            dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_tap_to_record")
        return "AVANCOU" if sucesso else "ERRO"

    elif tipo == TIPO_COMMUNICATION:
        sucesso = resolver_communication(ctx, page)
        if not sucesso:
            dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_communication")
        return "AVANCOU" if sucesso else "ERRO"

    elif tipo == TIPO_LISTA_ATIVIDADES:
        resultado = resolver_lista_atividades(ctx, page)
        if resultado == "CONCLUIDA":
            return "AVANCOU"
        dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_lista_atividades")
        return "ERRO"

    elif tipo == TIPO_FINAL_TASK:
        resultado = resolver_final_task(ctx, page)
        if resultado == "CONCLUIDA":
            return "AVANCOU"
        # ← única situação onde IA é necessária
        return "PRECISA_IA_FINAL_TASK"

    else:
        print(f"❓ [Handlers] Tipo desconhecido. Salvando debug...")
        dump_debug_iframe(ctx, page, prefixo=f"{prefixo}_desconhecido")
        return "PRECISA_IA"

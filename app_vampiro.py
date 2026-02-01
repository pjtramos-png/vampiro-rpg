import streamlit as st
from openai import OpenAI
import random

# --- 1. CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Vampiro V5: Noite Eterna", page_icon="🦇", layout="wide")

# CSS para o visual Gótico e os Dados Coloridos
st.markdown("""
    <style>
    /* Estilo dos Dados */
    .dado-container { font-family: 'Courier New', monospace; font-size: 22px; }
    .dado-normal { color: #b0b0b0; margin-right: 4px; }
    .dado-fome { color: #ff4b4b; margin-right: 4px; font-weight: bold; }
    .critico { text-shadow: 0 0 8px #ffd700; color: #fff; } /* Brilho dourado no 10 */
    .bestial { text-shadow: 0 0 8px #ff0000; color: #fff; } /* Brilho vermelho no 1 de fome */
    
    /* Ajustes Gerais */
    .stApp { background-color: #0e1117; }
    h1, h2, h3 { color: #fafafa; }
    </style>
    """, unsafe_allow_html=True)

# --- 2. CONEXÃO API (COM SUPORTE A CLOUD) ---
try:
    # Tenta pegar a chave dos Segredos do Streamlit (nuvem)
    # Se você estiver rodando local e não configurou secrets.toml, 
    # ele vai cair no 'except' ou você pode colocar sua chave provisória abaixo.
    api_key = st.secrets["OPENAI_API_KEY"]
except:
    # FALLBACK PARA TESTE LOCAL (Se não tiver secrets configurado)
    # CUIDADO: Não suba isso para o GitHub com sua chave real escrita aqui!
    api_key = "SUA_CHAVE_AQUI_APENAS_PARA_TESTE_LOCAL"

client = OpenAI(api_key=api_key)

# --- 3. MOTOR DE REGRAS V5 ---
def rolar_dados_v5(pool, fome, dificuldade):
    # Separa a pool entre dados normais e de fome
    qtd_fome = min(pool, fome)
    qtd_normais = max(0, pool - qtd_fome)
    
    # Rola os dados
    res_normais = [random.randint(1, 10) for _ in range(qtd_normais)]
    res_fome = [random.randint(1, 10) for _ in range(qtd_fome)]
    todos = res_normais + res_fome
    
    # Calcula Sucessos
    sucessos = sum(1 for d in todos if d >= 6)
    criticos_normais = res_normais.count(10)
    criticos_fome = res_fome.count(10)
    total_10 = criticos_normais + criticos_fome
    
    # Regra de Críticos (Pares de 10 = +2 sucessos extras)
    sucessos += (total_10 // 2) * 2
    
    passou = sucessos >= dificuldade
    eh_critico = (total_10 // 2) >= 1
    
    # Interpretação Narrativa
    status = "FALHA"
    msg_besta = ""
    
    if passou:
        if eh_critico and criticos_fome > 0:
            status = "CRÍTICO BAGUNÇADO"
            msg_besta = "⚠️ A Besta garantiu a vitória, mas causou um desastre colateral."
        elif eh_critico:
            status = "SUCESSO CRÍTICO"
        else:
            status = "SUCESSO"
    else:
        if 1 in res_fome:
            status = "FALHA BESTIAL"
            msg_besta = "⚠️ A Besta reage ao fracasso. Compulsão ou perda de controle."
            
    return status, sucessos, res_normais, res_fome, msg_besta

# --- 4. MEMÓRIA DO JOGO ---
if "messages" not in st.session_state:
    # Ficha Inicial
    st.session_state.personagem = {
        "nome": "Victor", "cla": "Brujah", 
        "atributos": {"Força": 3, "Destreza": 2, "Vigor": 3, "Carisma": 2, "Inteligência": 2, "Raciocínio": 2},
        "habilidades": {"Briga": 3, "Furtividade": 1, "Intimidação": 2, "Política": 1, "Persuasão": 1, "Manha": 2},
        "fome": 1, "humanidade": 7
    }
    
    # Instruções para o Narrador (Prompt Engineering)
    system_prompt = f"""
    Você é o Narrador de Vampiro V5 (São Paulo Gótica).
    Personagem: {st.session_state.personagem['nome']} ({st.session_state.personagem['cla']}).
    
    DIRETRIZES:
    1. JAMAIS descreva as ações ou falas do jogador. Pare a narrativa no momento da reação do NPC.
    2. Seja sensorial: descreva cheiros, sons da chuva, neon refletido no asfalto.
    3. Se o jogador rolar uma FALHA BESTIAL, narre uma complicação sobrenatural (olhos brilhando, presas aparecendo).
    4. Se o jogador rolar um CRÍTICO BAGUNÇADO, narre uma vitória excessivamente violenta ou quebra da Máscara.
    """
    
    st.session_state.messages = [{"role": "system", "content": system_prompt}]
    st.session_state.messages.append({"role": "assistant", "content": "A chuva cai torrencialmente sobre a Liberdade. As lanternas vermelhas balançam com o vento. Victor, você sente o cheiro de sangue misturado com o ozônio. O que você faz?"})

# --- 5. BARRA LATERAL (CONTROLES) ---
with st.sidebar:
    st.header(f"🩸 {st.session_state.personagem['nome']}")
    st.caption(f"Clã {st.session_state.personagem['cla']} | Humanidade {st.session_state.personagem['humanidade']}")
    
    # Controle de Fome
    st.write("---")
    fome_atual = st.slider("🔴 Fome (Hunger)", 0, 5, st.session_state.personagem['fome'])
    st.session_state.personagem['fome'] = fome_atual
    
    # Rolador de Dados
    st.write("---")
    st.subheader("🎲 Teste de Habilidade")
    c1, c2 = st.columns(2)
    attr = c1.selectbox("Atributo", list(st.session_state.personagem['atributos'].keys()))
    hab = c2.selectbox("Habilidade", list(st.session_state.personagem['habilidades'].keys()))
    dif = st.number_input("Dificuldade", 1, 10, 2)
    
    if st.button("ROLAR DADOS", type="primary"):
        # Calcula a Pool
        pool = st.session_state.personagem['atributos'][attr] + st.session_state.personagem['habilidades'][hab]
        
        # Roda a lógica V5
        status, sucs, normais, fome, aviso = rolar_dados_v5(pool, fome_atual, dif)
        
        # Gera o HTML dos dadinhos
        html_dados = "<div class='dado-container'>"
        for d in normais:
            classe = "critico" if d == 10 else ""
            html_dados += f"<span class='dado-normal {classe}'>⚫{d}</span>"
        for d in fome:
            classe = "critico" if d == 10 else ("bestial" if d == 1 else "")
            html_dados += f"<span class='dado-fome {classe}'>🔴{d}</span>"
        html_dados += "</div>"
        
        # Mostra na Sidebar
        st.markdown(html_dados, unsafe_allow_html=True)
        if "SUCESSO" in status:
            st.success(f"{status} ({sucs} vs {dif})")
        else:
            st.error(f"{status} ({sucs} vs {dif})")
            
        if aviso: st.warning(aviso)
        
        # Envia para o Chat (para o Mestre saber o que aconteceu)
        msg_sistema = f"[SISTEMA V5]: O jogador testou {attr} + {hab} (Pool {pool}, Fome {fome_atual}). Resultado: {status}. {aviso}"
        st.session_state.messages.append({"role": "user", "content": msg_sistema})
        st.rerun()

# --- 6. CHAT PRINCIPAL ---
st.title("🧛 Noite Eterna: São Paulo")

# Renderiza histórico
for msg in st.session_state.messages:
    if msg["role"] != "system":
        # Mensagens de sistema ficam destacadas de forma diferente
        if "[SISTEMA V5]" in msg["content"]:
            with st.chat_message("user", avatar="🎲"):
                st.markdown(f"*{msg['content']}*")
        else:
            avatar = "🦇" if msg["role"] == "assistant" else "👤"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"])

# Input do Jogador
if prompt := st.chat_input("Descreva sua ação..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="👤"):
        st.markdown(prompt)

    # Resposta da IA com efeito de digitação
    with st.chat_message("assistant", avatar="🦇"):
        stream = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=st.session_state.messages,
            stream=True
        )
        response = st.write_stream(stream)
    
    st.session_state.messages.append({"role": "assistant", "content": response})
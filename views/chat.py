import streamlit as st
import time
import requests
# from utils.ai_manager import LocalAI # Deprecated

# --- AVATAR ASSETS ---
USER_ICON = "assets/user_avatar.png"
AI_ICON = "assets/ai_avatar.png"

def show_chat_page():
    # st.header("Smart AI Chat Assistant") 
    
    # Initialize Messages
    if "messages" not in st.session_state:
        st.session_state.messages = []
        # Add welcome message
        st.session_state.messages.append({
            "role": "assistant", 
            "content": "Halo! Saya adalah asisten cerdas. Tanyakan saya tentang tren pendapatan, performa payer, atau perbandingan tahunan."
        })

    # Header with Clear Button
    col_head, col_clear = st.columns([5, 1])
    with col_head:
         st.markdown("<h2 style='color: #F8FAFC; margin-bottom: 0;'>💬 Diskusi Analisis Pendapatan</h2>", unsafe_allow_html=True)
         st.markdown("<p style='color: #94A3B8; font-size: 0.9rem;'>Tanyakan insight kepada AI (Powered by LLaMA Local)</p>", unsafe_allow_html=True)
    with col_clear:
        if st.button("Clear Chat", type="secondary"):
            st.session_state.messages = []
            st.rerun()

    # Chat Container (Full Width)
    chat_container = st.container()
    
    with chat_container:
        for message in st.session_state.messages:
            avatar = USER_ICON if message["role"] == "user" else AI_ICON
            with st.chat_message(message["role"], avatar=avatar):
                st.markdown(message["content"])

    # Input Area (Bottom)
    if prompt := st.chat_input("Ketik pertanyaan Anda di sini... (Contoh: Bandingkan BPJS 2018 dan 2019)"):
        # User Message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar=USER_ICON):
            st.markdown(prompt)

        # AI Response (Real LLaMA via Flask)
        with st.chat_message("assistant", avatar=AI_ICON):
            message_placeholder = st.empty()
            message_placeholder.markdown("⏳ Sedang berpikir... (Menghubungi LLaMA)")
            
            try:
                # Prepare payload with history and current dashboard filters
                current_filters = st.session_state.get('current_filters', {})
                payload = {
                    "question": prompt,
                    "history": st.session_state.messages[-5:], # Send last 5 messages
                    "filters": current_filters
                }
                
                # Call Flask API (Unified Endpoint)
                api_url = "http://localhost:5000/api/ai/chat"
                response = requests.post(api_url, json=payload, timeout=180) 
                
                if response.status_code == 200:
                    data = response.json()
                    ai_answer = data.get('answer', 'Maaf, tidak ada jawaban.')
                    
                    # Show response
                    full_response = ai_answer
                    message_placeholder.markdown(full_response)
                else:
                    full_response = f"Gagal menghubungi AI: {response.text}"
                    message_placeholder.error(full_response)
                    
            except requests.exceptions.ConnectionError:
                full_response = "❌ Gagal terhubung ke Backend. Pastikan `backend/server.py` berjalan."
                message_placeholder.error(full_response)
            except Exception as e:
                full_response = f"❌ Error: {str(e)}"
                message_placeholder.error(full_response)

        st.session_state.messages.append({"role": "assistant", "content": full_response})

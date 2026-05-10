import time

class LocalAI:
    def __init__(self):
        """
        Initializes the Local AI handler.
        In a real implementation, this would connect to a local LLM (e.g., Ollama).
        """
        self.model_name = "mistral:latest" # Example model name

    def generate_response(self, prompt, context_data=None):
        """
        Generates a response from the AI.
        
        Args:
            prompt (str): The user's question or prompt.
            context_data (pd.DataFrame): (Optional) Data frame to give context to the AI.
            
        Returns:
            str: The AI's response.
        """
        # --- MOCK IMPLEMENTATION FOR OFFLINE DEMO ---
        # This simulates the delay and response of a local LLM.
        
        time.sleep(1.5) # Simulate processing time
        
        context_info = ""
        if context_data is not None:
            context_info = f" (Data Context: {len(context_data)} rows available)"

        response = f"""
        **[Analisis AI - Mode Offline]**
        
        Halo! Saya adalah asisten cerdas dashboard Anda. 
        
        Anda bertanya: "{prompt}"
        
        Berdasarkan data yang ada{context_info}, saya dapat menyimpulkan bahwa pendapatan rumah sakit menunjukkan tren yang stabil. 
        
        *Catatan: Ini adalah respon simulasi. Untuk mengaktifkan AI sebenarnya, silakan instal Ollama dan jalankan model lokal.*
        """
        
        return response

    def connect_ollama(self, model="llama3"):
        """
        Placeholder function to connect to a real local Ollama instance.
        """
        pass

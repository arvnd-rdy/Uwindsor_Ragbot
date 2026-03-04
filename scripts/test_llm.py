from langchain_ollama import OllamaLLM
import requests

def test_llm():
    print("--- TEST 2: QWEN MODEL (OLLAMA) ---")
    try:
        # Check if Ollama is running
        res = requests.get("http://localhost:11434/")
        if res.status_code == 200:
            print("✅ SUCCESS: Ollama API is running locally.")
        
        # Test generation
        print("Testing model generation (qwen2.5:7b)...")
        llm = OllamaLLM(model="qwen2.5:7b")
        response = llm.invoke("Say 'Hello, I am Qwen!' in one short sentence.")
        if response:
            print(f"✅ SUCCESS: LLM responded: '{response.strip()}'")
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == '__main__':
    test_llm()

"""Quick end-to-end test for the Gemini API key."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from llm_router import get_llm, get_embedding_model

def test_llm():
    print("\n=== LLM Test (gemini-2.5-flash / fast task) ===")
    llm = get_llm("fast")
    response = llm.invoke("Say 'Gemini key works!' and nothing else.")
    print("Response:", response.content)

def test_embeddings():
    print("\n=== Embedding Test (text-embedding-004) ===")
    embed = get_embedding_model()
    vec = embed.embed_query("hello world")
    print(f"Embedding dim: {len(vec)}, first 5 values: {vec[:5]}")

if __name__ == "__main__":
    try:
        test_llm()
        test_embeddings()
        print("\n✅ All checks passed — Gemini key is working.")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback; traceback.print_exc()

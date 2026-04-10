from langchain_openai import ChatOpenAI
from config import OPENAI_API_KEY, LLM_MODEL_NAME

def load_llm(model_name="gpt-3.5-turbo"):
    # 💡 Replace this with your own key
    openai_api_key = OPENAI_API_KEY

    return ChatOpenAI(
        model_name=model_name,
        openai_api_key=openai_api_key,
        temperature=0.7,
        max_tokens=3000
    )

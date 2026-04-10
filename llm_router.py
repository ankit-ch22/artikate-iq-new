"""
LLM Router — selects the right model for each task, with fallback chain.

Active providers (OpenAI only — others commented out):
  deep_reasoning   → GPT-4o-mini → Ollama (phi3.5)
  long_context     → GPT-4o-mini → Ollama (phi3.5)
  fast             → GPT-4o-mini → Ollama (phi3.5)

To re-enable Gemini or Anthropic: uncomment their lines in get_llm() below.

Embedding:
  Primary          → Google text-embedding-004  [commented — no Gemini key active]
  Fallback         → nomic-embed-text (Ollama)
"""
import os


def get_llm(task: str):
    """
    Return a LangChain chat model for the given task type.
    Uses LangChain .with_fallbacks() so Ollama kicks in on runtime errors too.
    """
    if task == "deep_reasoning":
        return _build_with_runtime_fallback([
            _get_openai,
            # _get_sonnet,       # uncomment when ANTHROPIC_API_KEY is ready
            # _get_gemini_flash, # uncomment when GEMINI_API_KEY is ready
            _get_ollama_reasoning,
        ])
    elif task == "long_context":
        return _build_with_runtime_fallback([
            _get_openai,
            # _get_gemini_pro,   # uncomment when GEMINI_API_KEY is ready
            # _get_gemini_flash, # uncomment when GEMINI_API_KEY is ready
            _get_ollama_reasoning,
        ])
    else:  # fast
        return _build_with_runtime_fallback([
            _get_openai,
            # _get_gemini_flash, # uncomment when GEMINI_API_KEY is ready
            _get_ollama_fast,
        ])


def _build_with_runtime_fallback(providers: list):
    """
    Build a model chain that falls back at runtime (not just init time).
    Uses LangChain's .with_fallbacks() so quota/rate-limit errors also
    trigger the next provider automatically.
    """
    available = []
    for provider_fn in providers:
        try:
            available.append(provider_fn())
        except Exception as e:
            print(f"[llm_router] Provider {provider_fn.__name__} unavailable at init: {e} — skipping")

    if not available:
        raise RuntimeError("All LLM providers failed to initialize.")

    primary = available[0]
    fallbacks = available[1:]

    if fallbacks:
        # exceptions_to_handle covers quota/rate-limit/connection errors
        return primary.with_fallbacks(
            fallbacks,
            exceptions_to_handle=(Exception,),
        )
    return primary


def _get_sonnet():
    from langchain_anthropic import ChatAnthropic
    key = os.getenv("ANTHROPIC_API_KEY", "")
    if not key or key == "your_anthropic_api_key_here":
        raise ValueError("ANTHROPIC_API_KEY not set")
    model = ChatAnthropic(
        model=os.getenv("REASONING_LLM_MODEL", "claude-sonnet-4-6"),
        anthropic_api_key=key,
        max_tokens=4096,
    )
    model.invoke("ping")  # will throw 401 if key invalid
    return model


def _get_gemini_pro():
    from langchain_google_genai import ChatGoogleGenerativeAI
    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("GEMINI_API_KEY not set")
    return ChatGoogleGenerativeAI(
        model=os.getenv("PRIMARY_LLM_MODEL", "gemini-2.5-pro"),
        google_api_key=key,
        temperature=0.3,
    )


def _get_gemini_flash():
    from langchain_google_genai import ChatGoogleGenerativeAI
    key = os.getenv("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("GEMINI_API_KEY not set")
    return ChatGoogleGenerativeAI(
        model=os.getenv("FAST_LLM_MODEL", "gemini-2.5-flash"),
        google_api_key=key,
        temperature=0.3,
    )


def _get_openai():
    from langchain_openai import ChatOpenAI
    key = os.getenv("OPENAI_API_KEY", "")
    if not key or key == "your_openai_api_key_here":
        raise ValueError("OPENAI_API_KEY not set")
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        openai_api_key=key,
        temperature=0.3,
        max_tokens=4096,
    )


def _get_ollama_reasoning():
    from langchain_ollama import ChatOllama
    model = os.getenv("OLLAMA_REASONING_MODEL", "gemma4:e2b")  # e4b not downloaded, use e2b
    base_url = os.getenv("OLLAMA_BASE_URL", "http://iqore_ollama:11434")
    return ChatOllama(model=model, base_url=base_url, timeout=300)


def _get_ollama_fast():
    from langchain_ollama import ChatOllama
    model = os.getenv("OLLAMA_FAST_MODEL", "gemma4:e2b")
    base_url = os.getenv("OLLAMA_BASE_URL", "http://iqore_ollama:11434")
    return ChatOllama(model=model, base_url=base_url, timeout=300)


def get_embedding_model():
    """
    Active: nomic-embed-text via Ollama (phi3.5 era — no Gemini key active).
    To switch back to Google: uncomment the block below and comment out the Ollama return.
    """
    # -- Gemini embeddings (uncomment when GEMINI_API_KEY is ready) --
    # try:
    #     key = os.getenv("GEMINI_API_KEY", "")
    #     if not key:
    #         raise ValueError("GEMINI_API_KEY not set")
    #     from langchain_google_genai import GoogleGenerativeAIEmbeddings
    #     return GoogleGenerativeAIEmbeddings(
    #         model=os.getenv("EMBEDDING_MODEL", "models/text-embedding-004"),
    #         google_api_key=key,
    #     )
    # except Exception as e:
    #     print(f"[llm_router] Google embeddings unavailable: {e} — falling back to nomic-embed-text")

    from langchain_ollama import OllamaEmbeddings
    return OllamaEmbeddings(
        model=os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
        base_url=os.getenv("OLLAMA_BASE_URL", "http://iqore_ollama:11434"),
    )

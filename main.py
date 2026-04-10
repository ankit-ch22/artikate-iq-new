import re
import json
import sys
from utils.pdf_utils import load_pdfs_and_create_vectorstore
from utils.chat_utils import load_chats_and_create_vectorstore_from_db, insert_user_chat_to_db
from utils.vector_cache import vector_cache
from utils.embeddings_utils import get_combined_context
from utils.prompt_utils import build_explanation_only_prompt
from utils.llm_utils import load_llm
from utils.general_utils import clean_llm_response_text, parse_brain_map, build_enhanced_prompt
from utils.fallback_utils import generate_personalized_fallback_response, should_use_fallback
from utils.intent_classifier import classify_user_intent
from utils.conversational_prompts import build_conversational_prompt
from config import LLM_MODEL_NAME


# ---- Step 1: Get User Input from Terminal ----
user_input = input("🧠 Enter your topic or question: ").strip()

if not user_input:
    print("⚠️ Please enter a topic or question.")
    exit()

# ---- Step 2: Save User Chat to PostgreSQL ----
insert_user_chat_to_db(user_input)

# ---- Step 3: Load Vectorstores (with caching) ----
topic_db = vector_cache.get_topic_db(
    pdf_folder="topic_pdf",
    persist_dir="vectorstores/topic_chroma"
)
chat_db = vector_cache.get_chat_db(
    persist_dir="vectorstores/user_chroma"
)

# ---- Step 4: Retrieve Combined Context ----
context = get_combined_context(user_input, topic_db, chat_db)
context = context[:3000]  # Truncate if too long

# ---- Step 5: Two-Stage Architecture - Classify Intent First ----
intent = classify_user_intent(user_input)

if intent == "CHAT":
    # Conversational response
    conversational_prompt = build_conversational_prompt(user_input)
    llm = load_llm(LLM_MODEL_NAME)
    try:
        response = llm.invoke(conversational_prompt)
        cleaned_lines = clean_llm_response_text(response.content)
        explanation = "\n".join(cleaned_lines).strip()
    except Exception:
        explanation = "Hi! What topic would you like to explore?"
    print(explanation)
    exit()

# ---- Step 6: Check if Fallback is Needed (for EXPLAIN intent) ----
if should_use_fallback(context, topic_db, chat_db):
    # Use personalized fallback when PDFs are missing or context is insufficient
    explanation = generate_personalized_fallback_response(user_input, llm_model=None)
    print(explanation)
    exit()

# ---- Step 7: Build Base Explanation Prompt with Context ----
base_prompt = build_explanation_only_prompt(context, user_input)

# ---- Step 8: Load Brain Map and Enhance Prompt (optional) ----
enhanced_prompt = base_prompt
cognitive_profile = None
try:
    import os
    brain_map_dir = "user_brain_map"
    if os.path.isdir(brain_map_dir):
        json_files = [
            os.path.join(brain_map_dir, f)
            for f in os.listdir(brain_map_dir)
            if f.lower().endswith('.json')
        ]
        if json_files:
            json_files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            with open(json_files[0], "r", encoding="utf-8") as f:
                brain_map = json.load(f)
            cognitive_profile = parse_brain_map(brain_map)
            if cognitive_profile:
                enhanced_prompt = build_enhanced_prompt(base_prompt, cognitive_profile, user_input)
except Exception:
    # If brain map is missing/invalid, proceed without personalization
    cognitive_profile = None

# ---- Step 9: Load LLM ----
llm = load_llm(LLM_MODEL_NAME)

# ---- Step 10: Generate Explanation from LLM ----
try:
    response = llm.invoke(enhanced_prompt)
except Exception:
    # If LLM fails, try fallback
    explanation = generate_personalized_fallback_response(user_input, llm_model=None)
    print(explanation)
    exit()

# ---- Step 11: Clean and Output Response ----
cleaned_lines = clean_llm_response_text(response.content)
explanation = "\n".join(cleaned_lines).strip()

print(explanation)
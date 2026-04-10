import os
import json
import sys
from openai import OpenAI
from config import OPENAI_API_KEY
from utils.general_utils import parse_brain_map, build_enhanced_prompt, clean_llm_response_text

# Initialize OpenAI Client with environment variable (best practice)
client = OpenAI(api_key=OPENAI_API_KEY)

def load_fallback_prompt():
    """Load the base fallback prompt template."""
    prompt_path = "prompts/question_prompt.txt"
    if not os.path.exists(prompt_path):
        raise FileNotFoundError("Prompt file not found at prompts/question_prompt.txt")
    
    with open(prompt_path, "r", encoding="utf-8") as file:
        return file.read()

def build_personalized_fallback_prompt(query: str, cognitive_profile: dict = None) -> str:
    """
    Build a personalized fallback prompt that incorporates brain map data.
    
    Args:
        query: The user's question/topic
        cognitive_profile: Parsed cognitive profile from brain map
    
    Returns:
        Enhanced prompt with cognitive personalization
    """
    # Base fallback prompt without context
    base_prompt = (
        
        f"Topic: {query}\n\n"
        "🧠 Explanation Instructions:\n"
        "- Write a short, student-friendly explanation based on your general knowledge.\n"
        "- Use short paragraphs or bullet points.\n"
        "- Include key definitions, formulas, or concepts where relevant.\n"
        "- Do NOT include any heading like \"Explanation\". Just write the content directly.\n"
        "- IMPORTANT: Output ONLY the explanation. Do NOT include any MCQs.\n"
        "- CRITICAL: Do NOT include any headings, labels, or section markers like \"Explanation:\", \"**Explanation**\", etc.\n"
        "- Make it informative: include brief background/context, key terms with definitions, and one concise example or application.\n"
        "- For numerical/technical topics: include the main formula(s) with variable meanings, typical units, and a 1–2 line worked mini-example if relevant.\n"
        "- For numerical/technical topics: WRITE AT LEAST ONE EXPLICIT EQUATION LINE USING '=' (e.g., V = IR), and DEFINE EACH SYMBOL USED right after.\n"
        "- For literary topics: give a 4–6 sentence plot/theme summary, MENTION 2–3 KEY CHARACTERS BY NAME WITH THEIR ROLES, and EXPLICITLY STATE THE TONE (e.g., hopeful, bleak).\n\n"
    
        "Domain-agnostic operation:\n"
        "- Do not assume a subject. Infer the genre from the content and adapt accordingly.\n"
        "- Refer to the material generically (e.g., “the document” or “this PDF”).\n\n"
        "Context-usage policy:\n"
        "- Ground your answer strictly in the provided context; do not invent facts.\n"
        "- If context is missing, off-topic, or too thin, ask ONE brief clarifying question (e.g., “Which section/page should I focus on?”) before explaining.\n"
        "- If multiple topics appear, ask which topic/section to tackle first, then proceed.\n\n"
        "For TECHNICAL topics (physics, math, chemistry, biology):\n"
        "- Explain key concepts, definitions, and formulas\n"
        "- Include at least one explicit equation line using '=' and define all symbols\n\n"
        "For LITERARY topics (English, literature, stories):\n"
        "- Summarize the main themes and plot points\n"
        "- Explain key characters and their roles (name at least 2–3)\n"
        "- Explicitly state the tone (e.g., hopeful, bleak, satirical)\n"
        "- Discuss the author's purpose or style\n\n"
        "📚 Note: This explanation is based on general knowledge since no specific context was provided.\n\n"
        "Explanation:"
    )
    
    # If cognitive profile is available, enhance the prompt
    if cognitive_profile:
        enhanced_prompt = build_enhanced_prompt(base_prompt, cognitive_profile, query)
        return enhanced_prompt
    
    return base_prompt

def load_brain_map(user_id: str = None) -> dict:
    """
    Load brain map by discovering the most recent .json in user-specific brain_map directory.
    
    Args:
        user_id: User ID for user-specific brain map loading
    
    Returns:
        Parsed cognitive profile or None if not found
    """
    try:
        if user_id:
            brain_map_dir = os.path.join("users", user_id, "brain_map")
        else:
            brain_map_dir = "user_brain_map"  # Legacy fallback
        
        if not os.path.isdir(brain_map_dir):
            return None
        json_files = [
            os.path.join(brain_map_dir, f)
            for f in os.listdir(brain_map_dir)
            if f.lower().endswith('.json')
        ]
        if not json_files:
            return None
        json_files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        with open(json_files[0], "r", encoding="utf-8") as f:
            brain_map = json.load(f)
        return parse_brain_map(brain_map)
    except Exception:
        return None

def generate_personalized_fallback_response(query: str, llm_model=None, user_id: str = None) -> str:
    """
    Generate a personalized fallback response when PDFs are missing or context is empty.
    
    Args:
        query: The user's question/topic
        llm_model: LLM model instance (if None, will use OpenAI client)
        user_id: User ID for user-specific brain map loading
    
    Returns:
        Personalized explanation based on cognitive profile
    """
    try:
        # Load cognitive profile from user-specific brain map
        cognitive_profile = load_brain_map(user_id)
        
        # Build personalized prompt
        enhanced_prompt = build_personalized_fallback_prompt(query, cognitive_profile)
        
        # Generate response using provided LLM or OpenAI client
        if llm_model:
            response = llm_model.invoke(enhanced_prompt)
            content = response.content
        else:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": enhanced_prompt}],
                max_tokens=500,
                temperature=0.7
            )
            content = response.choices[0].message.content
        
        # Clean and return response
        cleaned_lines = clean_llm_response_text(content)
        explanation = "\n".join(cleaned_lines).strip()
        
        return explanation
        
    except Exception as e:
        # Ultimate fallback - return a simple response
        return f"I apologize, but I'm unable to provide a detailed explanation for '{query}' at the moment. Please try again or ensure your question is clear and specific."

def should_use_fallback(context: str, topic_db=None, chat_db=None, pdf_folder: str = None, user_id: str = None, topic_id: str = None) -> bool:
    """
    Determine if fallback should be used based on PDF availability.
    
    Args:
        context: Retrieved context from vector stores
        topic_db: Topic vector database
        chat_db: Chat vector database
        pdf_folder: Path to PDF folder (user and topic specific) - legacy only
        user_id: User ID for metadata-based PDF checking (preferred)
        topic_id: Topic ID for metadata-based PDF checking (preferred)
    
    Returns:
        True if fallback should be used, False otherwise
    """
    # Check if topic_db (PDF vector store) is None or empty
    if topic_db is None:
        return True
    
    # Check if context is empty or too short (no relevant content found)
    if not context or len(context.strip()) < 50:
        return True
    
    # Prefer metadata-based checking (optimized approach)
    if user_id and topic_id:
        try:
            from utils.metadata_utils import get_pdf_urls
            pdf_urls = get_pdf_urls(user_id, topic_id)
            if not pdf_urls:
                return True
            # If we have PDFs in metadata and topic_db exists, don't use fallback
            return False
        except Exception:
            pass  # Fall through to file-based check
    
    # Fallback to file-based checking (legacy/backward compatibility)
    if pdf_folder and os.path.exists(pdf_folder):
        pdf_files = [f for f in os.listdir(pdf_folder) if f.endswith('.pdf')]
        if not pdf_files:
            return True
    else:
        # Fallback to default location (legacy)
        pdf_folder = "topic_pdf"
        if not os.path.exists(pdf_folder):
            return True
        pdf_files = [f for f in os.listdir(pdf_folder) if f.endswith('.pdf')]
        if not pdf_files:
            return True
    
    # If we have PDFs and topic_db, don't use fallback
    return False
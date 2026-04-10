def build_conversational_prompt(query: str, chat_history: list = None) -> str:
    """
    Build a conversational prompt for greetings/social messages with chat history support.
    
    Args:
        query: The user's current message
        chat_history: List of previous messages in format [{"role": "user/assistant", "content": "..."}, ...]
        
    Returns:
        Conversational prompt string
    """
    # Build conversation context if history exists
    conversation_context = ""
    if chat_history and len(chat_history) > 1:
        # Get previous messages (excluding the current one)
        previous_messages = chat_history[:-1] if chat_history[-1].get('content') == query else chat_history
        
        if previous_messages:
            conversation_context = "\n\nPrevious conversation:\n"
            for msg in previous_messages[-5:]:  # Show last 5 messages for context
                role = msg.get('role', 'user')
                content = msg.get('content', '')
                if role == 'user':
                    conversation_context += f"User: {content}\n"
                elif role == 'assistant':
                    conversation_context += f"Assistant: {content}\n"
            conversation_context += "\n"
    
    return f"""You are a helpful educational assistant. The user has sent a message.

{conversation_context}Current user message: "{query}"

Instructions:
- If this is a greeting or social message, respond with a brief, friendly acknowledgment (1-2 short sentences) and ask what topic they'd like to explore.
- If this is a follow-up to previous conversation, acknowledge the context and respond naturally.
- Keep it conversational and warm.
- Do not explain what greetings mean or provide educational content yet unless specifically asked.

Example response format: "Hi there! What topic would you like to explore?" or "I understand. What would you like to know more about?" """

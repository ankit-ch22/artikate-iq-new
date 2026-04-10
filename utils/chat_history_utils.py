"""
Utilities for normalizing and processing chat history from various payload formats.
"""
from typing import List, Dict, Any, Optional, Tuple


def normalize_chat_history(payload: Any) -> Tuple[List[Dict[str, str]], str, str]:
    """
    Normalize chat history from various payload formats.
    
    Supports:
    - Array format: [{"role": "user", "content": "...", "user_id": "...", "topic_id": "..."}, ...]
    - Object format: {"messages": [...], "topic_id": "..."}
    - Single message format: {"role": "user", "content": "...", "user_id": "...", "topic_id": "..."}
    
    Args:
        payload: The incoming payload (can be list, dict, or other)
        
    Returns:
        Tuple of:
        - messages: List of normalized message dicts with 'role' and 'content' keys
        - user_id: Extracted user_id (or 'default_user' if not found)
        - topic_id: Extracted topic_id (or None if not found)
    """
    messages: List[Dict[str, str]] = []
    user_id: str = 'default_user'
    topic_id: Optional[str] = None
    
    if isinstance(payload, list):
        # Array format: [{"role": "user", "content": "...", "user_id": "...", "topic_id": "..."}, ...]
        for item in payload:
            if isinstance(item, dict) and 'role' in item and 'content' in item:
                # Extract user_id and topic_id from any message (prefer later messages)
                if 'user_id' in item and item['user_id']:
                    user_id = str(item['user_id']).strip()
                if 'topic_id' in item and item['topic_id']:
                    topic_id = str(item['topic_id']).strip()
                
                # Normalize message
                normalized_msg = {
                    'role': str(item['role']).strip().lower(),
                    'content': str(item['content']).strip()
                }
                # Only add non-empty messages
                if normalized_msg['content']:
                    messages.append(normalized_msg)
                    
    elif isinstance(payload, dict):
        # Check for messages array format
        if 'messages' in payload and isinstance(payload['messages'], list):
            # Extract topic_id from top level
            if 'topic_id' in payload and payload['topic_id']:
                topic_id = str(payload['topic_id']).strip()
            
            # Process messages array
            for item in payload['messages']:
                if isinstance(item, dict) and 'role' in item and 'content' in item:
                    # Extract user_id from message
                    if 'user_id' in item and item['user_id']:
                        user_id = str(item['user_id']).strip()
                    if 'topic_id' in item and item['topic_id']:
                        topic_id = str(item['topic_id']).strip()
                    
                    normalized_msg = {
                        'role': str(item['role']).strip().lower(),
                        'content': str(item['content']).strip()
                    }
                    if normalized_msg['content']:
                        messages.append(normalized_msg)
        
        # Check for single message format
        elif 'role' in payload and 'content' in payload:
            if 'user_id' in payload and payload['user_id']:
                user_id = str(payload['user_id']).strip()
            if 'topic_id' in payload and payload['topic_id']:
                topic_id = str(payload['topic_id']).strip()
            
            normalized_msg = {
                'role': str(payload['role']).strip().lower(),
                'content': str(payload['content']).strip()
            }
            if normalized_msg['content']:
                messages.append(normalized_msg)
        
        # Check for query format (legacy)
        elif 'query' in payload:
            if 'user_id' in payload and payload['user_id']:
                user_id = str(payload['user_id']).strip()
            if 'topic_id' in payload and payload['topic_id']:
                topic_id = str(payload['topic_id']).strip()
            
            messages.append({
                'role': 'user',
                'content': str(payload['query']).strip()
            })
    
    # Filter out invalid roles (only 'user' and 'assistant' are valid)
    valid_messages = []
    for msg in messages:
        if msg['role'] in ['user', 'assistant']:
            valid_messages.append(msg)
    
    return valid_messages, user_id, topic_id


def get_last_user_message(messages: List[Dict[str, str]]) -> Optional[str]:
    """
    Get the last user message from the conversation history.
    
    Args:
        messages: List of normalized message dicts
        
    Returns:
        The content of the last user message, or None if not found
    """
    for msg in reversed(messages):
        if msg['role'] == 'user' and msg['content']:
            return msg['content']
    return None


def truncate_history(messages: List[Dict[str, str]], max_messages: int = 30) -> List[Dict[str, str]]:
    """
    Truncate conversation history to keep only the most recent messages.
    Preserves the last user message and maintains conversation pairs.
    
    Args:
        messages: List of normalized message dicts
        max_messages: Maximum number of messages to keep
        
    Returns:
        Truncated list of messages
    """
    if len(messages) <= max_messages:
        return messages
    
    # Keep the last max_messages, but ensure we end with a user message if possible
    truncated = messages[-max_messages:]
    
    # If the first message in truncated list is an assistant message without preceding user,
    # try to include one more message pair
    if truncated and truncated[0]['role'] == 'assistant' and len(messages) > max_messages:
        # Try to get one more message before
        if len(messages) > max_messages:
            truncated = messages[-(max_messages + 1):]
            # If we now start with user, keep it; otherwise drop the first assistant
            if truncated[0]['role'] == 'user':
                pass  # Good, keep it
            else:
                truncated = truncated[1:]  # Drop the orphaned assistant message
    
    return truncated


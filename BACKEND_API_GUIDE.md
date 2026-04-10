# Backend API Integration Guide

## Overview
This guide explains how the backend team can integrate with the Brain Map LLM system using the provided FastAPI endpoints.

## API Base URL
```
http://localhost:8000
```

## Available Endpoints

### 1. Health Check
**GET** `/health`
- **Purpose**: Monitor API health and status
- **Response**: API status, timestamp, and version
- **Use Case**: Health monitoring, load balancer checks

### 2. Upload PDF and Brain Map (Combined)
**POST** `/upload-pdf-and-brain`
- **Purpose**: Receive a PDF and a brain map JSON together
- **Input**: multipart/form-data with fields:
  - `pdf_file`: PDF document (original filename preserved)
  - `brain_map_file`: JSON file (original filename preserved; structure validated)
- **Process**: Stores files under `topic_pdf/` and `user_brain_map/`, refreshes vectorstore
- **Response**: Processing status and stored file paths

#### Request Example
```bash
curl -X POST "http://localhost:8000/upload-pdf-and-brain" \
  -F "pdf_file=@topic.pdf" \
  -F "brain_map_file=@any_brain_map_name.json;type=application/json"
```

#### Response Example
```json
{
  "status": "success",
  "message": "PDF and brain map uploaded successfully",
  "files_stored": {
    "pdf": "topic_pdf/topic.pdf",
    "brain_map": "user_brain_map/any_brain_map_name.json"
  },
  "vector_processing_status": "success",
  "timestamp": "..."
}
```

### 3. Chat (Get Pipeline Answer)
**POST** `/chat`
- **Purpose**: Send the user query as a JSON file; receive the pipeline answer
- **Input**: multipart/form-data with `query_file` (.json). Accepted shapes:
  - `{ "query": "Explain photosynthesis" }`
  - `{ "role": "user", "content": "Explain photosynthesis" }`
  - `[ {"role":"user","content":"hi"}, {"role":"assistant","content":"..."}, {"role":"user","content":"Explain photosynthesis"} ]` (uses the last user message)
- **Process**: Uses latest `.json` in `user_brain_map/` and all PDFs in `topic_pdf/`
- **Response**: Minimal role/content JSON containing the pipeline output

#### Request Example
```bash
curl -X POST "http://localhost:8000/chat" \
  -F "query_file=@query.json;type=application/json"
```

#### Response Example
```json
{ "role": "assistant", "content": "<pipeline output>" }
```

### 4. List Stored Files (Global)
**GET** `/files`
- **Purpose**: Retrieve information about stored PDFs and brain map JSONs
- **Response**: Lists all `.pdf` in `topic_pdf/` and all `.json` in `user_brain_map/`

#### Response Example
```json
{
  "files": {
    "pdf_files": ["topic.pdf"],
    "brain_map_files": ["any_brain_map_name.json"],
    "chat_files": ["..."]
  },
  "timestamp": "..."
}
```

### 5. Delete Stored Files (Global)
**DELETE** `/files`
- **Purpose**: Remove all PDFs and chat JSONs (brain map JSONs are retained)
- **Response**: Deletion status and list of deleted files

## File Storage Structure

The API organizes files in the following structure (folder names fixed, filenames flexible):

```
project_root/
├── topic_pdf/           # Uploaded PDFs (any names)
│   └── <any>.pdf
├── user_brain_map/      # Brain map JSONs (any names)
│   └── <any>.json
└── user_chat/           # (optional) debug/log JSONs if used elsewhere
```

## Integration Flow

### Step 1: User Registration/Assessment
1. User completes cognitive assessment
2. Backend receives brain map JSON
3. Store brain map temporarily or in your database

### Step 2: Document Upload
1. User uploads PDF document
2. Backend calls `/upload-and-process` endpoint
3. API stores PDF and brain map in appropriate folders
4. API processes PDF into vector embeddings
5. API stores user query in chat history

### Step 3: Explanation Generation
1. User asks a question
2. Backend calls `/generate-explanation` endpoint
3. API loads stored brain map for personalization
4. API generates personalized explanation
5. Backend returns explanation to frontend

### Step 4: File Management
- Use `/files/{user_id}` to check stored files
- Use `/files/{user_id}` DELETE to clean up user data

## Error Handling

The API returns appropriate HTTP status codes:
- `200`: Success
- `400`: Bad request (invalid input)
- `404`: Resource not found
- `500`: Internal server error

All error responses include a `detail` field with error description.

## Testing

Use the provided `test_api_endpoints.py` script to test all endpoints:

```bash
python test_api_endpoints.py
```

## Running the API

### Development
```bash
python api.py
```

### Production (using uvicorn)
```bash
uvicorn api:app --host 0.0.0.0 --port 8000
```

## CORS Configuration

The API includes CORS middleware allowing cross-origin requests. Configure `allow_origins` in production for security.

## Database Integration

The API automatically integrates with:
- **ChromaDB**: For vector embeddings (PDFs and chats)
- **PostgreSQL**: For user chat history (if configured)

## Security Considerations

1. **File Validation**: PDF uploads must be `.pdf`; brain map must be `.json`
2. **Filenames**: Original filenames are preserved; discovery is by extension
3. **Input Validation**: Brain map JSON is validated before processing
4. **Error Logging**: All errors are logged to stderr

## Performance Notes

- PDF processing creates vector embeddings automatically
- Brain maps are cached locally for quick access
- Vector search provides fast context retrieval
- LLM responses are personalized based on cognitive profiles

## Support

For technical issues or questions about the API integration, refer to the main project documentation or contact the development team.




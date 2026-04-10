# 🧠 Brain Map LLM Project

An intelligent, personalized educational system that generates explanations based on individual cognitive profiles using Large Language Models (LLMs) and vector embeddings.

## 🎯 What This Project Does

This project creates an AI-powered educational assistant that:
1. **Receives cognitive profiles** (brain maps) from backend systems
2. **Processes PDF documents** (topics, textbooks, study materials)
3. **Generates personalized explanations** based on individual cognitive strengths and weaknesses
4. **Adapts response style** to match user's learning needs and personality
5. **Uses vector search** to find relevant context from both PDFs and chat history
6. **Provides dynamic personalization** based on cognitive assessment results

## 🚀 Features

- **Cognitive Profile Integration**: Receives and parses brain map data for personalization
- **Dynamic Response Generation**: Adapts explanation style based on user's cognitive profile
- **Smart Context Retrieval**: Combines information from PDF documents and chat history
- **Personalized Learning**: Tailors responses to individual strengths and weaknesses
- **Vector Database**: Fast semantic search using ChromaDB
- **PostgreSQL Integration**: Robust data storage for chat history
- **FastAPI Endpoints**: Modern API with automatic documentation

## 🛠️ Technology Stack

- **Python 3.13+**
- **LangChain**: LLM orchestration and prompt management
- **OpenAI API**: GPT models for text generation
- **ChromaDB**: Vector database for semantic search
- **PostgreSQL**: Relational database for chat storage
- **psycopg2**: Database connectivity
- **pypdf**: PDF processing
- **FastAPI**: Modern web framework for API endpoints with automatic documentation

## 📋 Prerequisites

- Python 3.13 or higher
- PostgreSQL database
- OpenAI API key
- Virtual environment (recommended)

## 🔧 Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd brain_map_llm_project
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   Create a `.env` file in the root directory:
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   LLM_MODEL_NAME=gpt-3.5-turbo
   EMBEDDING_MODEL_NAME=text-embedding-ada-002
   DB_NAME=mcqdb
   DB_USER=postgres
   DB_PASSWORD=mysecretpassword
   DB_HOST=localhost
   DB_PORT=5433
   ```

5. **Set up PostgreSQL database**
   ```sql
   CREATE DATABASE mcqdb;
   CREATE TABLE user_chats (
       id SERIAL PRIMARY KEY,
       content TEXT NOT NULL,
       timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

## 📁 Project Structure

```
brain_map_llm_project/
├── main.py                 # Main application entry point (CLI)
├── api.py                 # FastAPI endpoints for backend integration
├── config.py              # Configuration and environment variables
├── requirements.txt        # Python dependencies
├── BACKEND_API_GUIDE.md   # Comprehensive API integration guide
├── prompts/               # LLM prompt templates
│   └── question_prompt.txt
├── topic_pdf/            # PDF documents for topic processing
├── user_chat/            # User interaction samples
├── utils/                # Utility modules
│   ├── chat_utils.py     # Database and chat management
│   ├── embeddings_utils.py # Vector embeddings and search
│   ├── fallback_utils.py # Fallback response generation
│   ├── general_utils.py  # Text cleaning and processing
│   ├── llm_utils.py      # LLM model management
│   ├── pdf_utils.py      # PDF loading and vectorization
│   └── prompt_utils.py   # Prompt management and enhancement
└── vectorstores/         # ChromaDB vector stores
    ├── topic_chroma/     # PDF document vectors
    └── user_chroma/      # User chat vectors
```

## 🧠 Brain Map Integration

### **Brain Map Structure**
The system receives cognitive profile data in JSON format (filename is flexible; any .json is accepted):
```json
{
  "total_score": 41.0,
  "total_attempted": 15,
  "total_incorrect": 3,
  "strongest_dimension": "Working Memory",
  "weakest_dimension": "Emotional Regulation",
  "persona_tags": {
    "Attention_&_Focus": { "tag": "Flexible Focuser", "marks_obtained": 5.5 },
    "Emotional_Regulation": { "tag": "Reactive Sprinter", "marks_obtained": 4.0 },
    "Analytical_Reasoning": { "tag": "Pattern Builder", "marks_obtained": 8.5 },
    "Working_Memory": { "tag": "Info Juggler", "marks_obtained": 13.0 },
    "Processing_Speed": { "tag": "Measured Mover", "marks_obtained": 10.0 }
  },
  "summary": "Cognitive assessment summary..."
}
```

### **Cognitive Profile Analysis**
- **Difficulty Tier Calculation**: `(total_score / total_attempted) × 100`
  - 0-50%: Beginner (detailed, basic concepts)
  - 51-75%: Intermediate (moderate complexity, clear structure)
  - 76-100%: Advanced (concise, assumes prior knowledge)

- **Dimension Analysis**: Identifies strengths and weaknesses across 5 cognitive areas
- **Persona Mapping**: Links cognitive scores to learning personality types

## 🔄 Complete System Flow

### **1. Brain Map Reception**
```
Backend System → Generates cognitive assessment
User uploads → PDF(s) and a brain_map JSON file (any filename) to the API
System saves → PDF(s) in topic_pdf/ and brain_map JSON in user_brain_map/
```

### **2. Cognitive Profile Parsing**
```
Parse brain_map → Extract key metrics
Calculate difficulty tier → Determine response complexity
Analyze dimensions → Identify strengths and weaknesses
Map personas → Understand learning style preferences
```

### **3. Context Retrieval (Existing Pipeline)**
```
Load PDFs from topic_pdf/ → Process and vectorize
Load chat history from PostgreSQL → Generate embeddings
Use get_combined_context() → Retrieve relevant chunks
Combine information → Create comprehensive context
```

### **4. Dynamic Prompt Enhancement**
```
Base prompt → "Explain [topic] based on context"
Add difficulty instructions → Complexity level guidance
Add dimension instructions → Strength/weakness considerations
Add persona instructions → Learning style preferences
Enhanced prompt → Personalized instruction set
```

### **5. Personalized Response Generation**
```
LLM receives → Enhanced prompt + context + cognitive profile
Generates → Response tailored to user's cognitive needs
Validates → Response meets personalization requirements
Returns → Personalized explanation to user
```

### **6. Data Storage**
```
Store in PostgreSQL → topic, timestamp (no brain map storage)
Update vector stores → New chat interactions
Maintain learning history → Track user progress
```

## 🎮 Usage

### Option 1: Command Line Interface
1. **Prepare your PDF documents**
   - Place educational PDFs in the `topic_pdf/` folder
   - The system will automatically process and vectorize them

2. **Run the application**
   ```bash
   python main.py
   ```

3. **Enter your topic or question**
   - Type any educational topic (e.g., "Explain photosynthesis")
   - The system will generate personalized explanations

4. **View the output**
   - **Explanation**: Personalized explanation based on cognitive profile

### Option 2: API Endpoints (Recommended for Backend Integration)

1. **Start the FastAPI server**
   ```bash
   python api.py
   ```
   
   **Or using uvicorn directly:**
   ```bash
   uvicorn api:app --host 0.0.0.0 --port 8000 --reload
   ```

2. **API Endpoints Available**

   **POST `/upload-pdf-and-brain`** - Upload a PDF and a brain map JSON together (multipart/form-data)
   ```bash
   curl -X POST http://localhost:8000/upload-pdf-and-brain \
     -F "pdf_file=@topic.pdf" \
     -F "brain_map_file=@brain_map_any_name.json;type=application/json"
   ```

   Response:
   ```json
   {
     "status": "success",
     "message": "PDF and brain map uploaded successfully",
     "files_stored": { "pdf": "topic_pdf/topic.pdf", "brain_map": "user_brain_map/brain_map_any_name.json" },
     "vector_processing_status": "success",
     "timestamp": "..."
   }
   ```

   **POST `/chat`** - Send the user query as a JSON file (multipart/form-data)
   - Accepts any of these shapes in the uploaded file:
     - `{ "query": "Explain photosynthesis" }`
     - `{ "role": "user", "content": "Explain photosynthesis" }`
     - `[ {"role":"user","content":"hi"}, {"role":"assistant","content":"..."}, {"role":"user","content":"Explain photosynthesis"} ]`
   ```bash
   curl -X POST http://localhost:8000/chat \
     -F "query_file=@query.json;type=application/json"
   ```
   Response:
   ```json
   { "role": "assistant", "content": "<pipeline output>" }
   ```

   **GET `/health`** - Health check
   ```bash
   curl http://localhost:8000/health
   ```

   **GET `/docs`** - Interactive API documentation (Swagger UI)
   ```bash
   # Open in browser: http://localhost:8000/docs
   ```

3. **Backend Integration**
   - Upload PDFs and a brain map JSON via `/upload-pdf-and-brain` (any filenames; discovered by extension)
   - Send query JSON to `/chat`; response is `{ "role": "assistant", "content": "..." }`
   - Use `/docs` (Swagger) for interactive API exploration

## 🔍 How It Works

1. **Input Processing**: Backend sends topic + brain map
2. **Cognitive Analysis**: Parse brain map to understand user profile
3. **Context Retrieval**: Search both PDF content and chat history
4. **Prompt Enhancement**: Build personalized prompt with cognitive instructions
5. **LLM Generation**: Generate explanation considering cognitive needs
6. **Response Validation**: Ensure response meets personalization requirements
7. **Learning**: Store user interaction for future improvements

## 🎨 Example Personalization

### **User A (Beginner - 30% score)**
- **Response Style**: Very detailed, step-by-step, basic concepts
- **Language**: Simple vocabulary, encouraging tone
- **Structure**: Clear headings, many examples, repetition of key points

### **User B (Intermediate - 73% score)**
- **Response Style**: Moderate complexity, clear structure, some advanced concepts
- **Language**: Balanced complexity, encouraging support
- **Structure**: Logical flow, varied examples, progressive complexity

### **User C (Advanced - 85% score)**
- **Response Style**: Concise, assumes prior knowledge, focuses on nuances
- **Language**: Technical terms, complex relationships
- **Structure**: Efficient delivery, advanced insights, cross-references

## 🚨 Troubleshooting

- **LLM API Errors**: Check your OpenAI API key and billing
- **Database Connection**: Verify PostgreSQL is running and credentials are correct
- **PDF Processing**: Ensure PDFs are not corrupted or password-protected
- **Brain Map Issues**: Verify brain map JSON structure and required fields
- **Memory Issues**: Large PDFs may require more RAM
- **API Issues**: Ensure `api.py` is in the root directory (not in routes folder)
- **Function Signature Errors**: Verify all utility functions have correct parameters

## 🔧 Configuration Options

- **LLM Model**: Change `LLM_MODEL_NAME` in `.env` for different GPT versions
- **Embedding Model**: Modify `EMBEDDING_MODEL_NAME` for different embedding quality
- **Database**: Adjust PostgreSQL connection parameters in `.env`
- **Context Length**: Modify the `context[:3000]` limit in `main.py`
- **Personalization**: Adjust difficulty tier thresholds and dimension weights
- **API Port**: Change port in `api.py` if needed (default: 8000)
- **File Storage**: Folder names are fixed (`topic_pdf/`, `user_brain_map/`), filenames are flexible (any `.pdf` / `.json`). The latest `.json` in `user_brain_map/` is used for chat.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📝 License

[Add your license information here]

## 🙏 Acknowledgments

- OpenAI for providing the GPT models
- LangChain team for the excellent framework
- ChromaDB for vector database capabilities

## 📞 Support

For questions or issues:
- Create an issue in the repository
- Check the troubleshooting section above
- Review the configuration options

---

**Happy Learning! 🎓**

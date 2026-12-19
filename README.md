# DocIQ – RAG-Based Document Intelligence System

DocIQ is a full-stack, multi-user Retrieval-Augmented Generation (RAG) web application that enables users to upload PDF documents, index them into a persistent vector database, and ask context-aware questions with source citations and persistent chat history.

---

## Key Features

- **JWT Authentication & Security**: User registration, login, bcrypt password hashing, JWT bearer authentication, and strict user-level isolation across documents, vector embeddings, and chat sessions.
- **PDF Document Management**: Upload PDFs with type/size/magic-byte validation, SHA-256 duplicate detection, processing status tracking (`Processing`, `Completed`, `Failed`), document switching, and cascading deletion (MongoDB + ChromaDB + local file).
- **LangChain RAG Pipeline**:
  1. **Load**: `PyPDFLoader` extracts text page-by-page.
  2. **Split**: `RecursiveCharacterTextSplitter` chunks text while preserving `document_id`, `user_id`, `filename`, and 1-based `page` metadata.
  3. **Embed**: Configurable `HuggingFaceEmbeddings` (`sentence-transformers/all-MiniLM-L6-v2` by default).
  4. **Store**: Persistent `ChromaDB` vector storage with user and document metadata filtering.
  5. **Retrieve**: Semantic similarity search restricted to the authenticated user's selected documents.
  6. **Generate**: Groq API (`llama-3.3-70b-versatile` configurable) grounded strictly in retrieved excerpts with conversation history.
  7. **Cite**: Returns Markdown-formatted answers with document names, page numbers, and source snippets.
- **Persistent Chat Workspace**: ChatGPT-style UI with session history sidebar, document scope selector (all PDFs or specific PDFs), Markdown rendering, expandable source references, and loading states.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, Vite, Tailwind CSS, Axios, React Router v6, Context API, `react-markdown`, `lucide-react` |
| **Backend** | Python 3.11+, FastAPI, LangChain, HuggingFace Embeddings (`sentence-transformers`), Groq API (Llama 3) |
| **Databases & Storage** | MongoDB (users, documents, chat sessions, messages), ChromaDB (persistent vectors), Local filesystem (PDF uploads) |
| **Auth** | JWT (`PyJWT`), `bcrypt` |
| **Testing** | `pytest`, `pytest-asyncio`, `httpx`, `mongomock-motor` |

---

## Project Structure

```text
DocIQ/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── chat/          # ChatMessage, DocumentSelector
│   │   │   ├── common/        # Sidebar, Spinner, StatusBadge
│   │   │   └── documents/     # DocumentCard, DocumentUpload
│   │   ├── context/           # AuthContext
│   │   ├── hooks/             # useAuth
│   │   ├── pages/             # Login, Register, Dashboard, Chat
│   │   ├── routes/            # ProtectedRoute
│   │   ├── services/          # Axios client + auth, document, chat APIs
│   │   ├── utils/             # Formatters
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── .env.example
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   │   ├── endpoints/     # auth.py, documents.py, chat.py
│   │   │   └── router.py
│   │   ├── core/              # config.py, security.py, exceptions.py, logging.py
│   │   ├── db/                # mongodb.py, chroma.py
│   │   ├── models/            # common.py
│   │   ├── schemas/           # auth.py, document.py, chat.py
│   │   ├── services/          # auth_service, document_service, pdf_processor,
│   │   │                      # embedding_service, vector_store_service, rag_service, chat_service
│   │   ├── utils/             # file_utils.py
│   │   └── main.py
│   ├── storage/uploads/
│   ├── chroma_db/
│   ├── tests/                 # conftest.py, test_auth.py, test_documents.py, test_chat_rag.py
│   ├── .env.example
│   ├── pytest.ini
│   └── requirements.txt
├── .gitignore
└── README.md
```

---

## Prerequisites

- **Python 3.11+**
- **Node.js 18+** and **npm**
- **MongoDB** (local instance or MongoDB Atlas URI)
- **Groq API Key** (from [console.groq.com](https://console.groq.com))

---

## Setup & Installation

### 1. Backend Setup

```bash
cd DocIQ/backend
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell)**: `.venv\Scripts\Activate.ps1`
- **macOS / Linux**: `source .venv/bin/activate`

Install dependencies and configure environment variables:

```bash
pip install -r requirements.txt
cp .env.example .env
```

Edit `DocIQ/backend/.env` and set your `JWT_SECRET_KEY`, `MONGODB_URL`, and `GROQ_API_KEY`.

Run the FastAPI server:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API documentation will be available at `http://localhost:8000/docs`.

### 2. Frontend Setup

```bash
cd DocIQ/frontend
npm install
cp .env.example .env
npm run dev
```

The frontend runs at `http://localhost:5173`.

---

## REST API Endpoints

### Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/register` — Register a new user and return a JWT token
- `POST /api/v1/auth/login` — Authenticate user and return a JWT token
- `GET /api/v1/auth/me` — Retrieve the authenticated user's profile

### Documents (`/api/v1/documents`)
- `POST /api/v1/documents/upload` — Upload, validate, parse, chunk, and index a PDF
- `GET /api/v1/documents/` — List all documents owned by the authenticated user
- `GET /api/v1/documents/{document_id}` — Get metadata and status for a specific document
- `DELETE /api/v1/documents/{document_id}` — Delete document metadata, local PDF file, and ChromaDB vectors

### Chat (`/api/v1/chat`)
- `POST /api/v1/chat/sessions` — Create a new chat session
- `GET /api/v1/chat/sessions` — List chat sessions for the authenticated user
- `GET /api/v1/chat/sessions/{session_id}` — Retrieve a session and its persisted messages
- `PATCH /api/v1/chat/sessions/{session_id}` — Update session title or selected document IDs
- `DELETE /api/v1/chat/sessions/{session_id}` — Delete a chat session and its messages
- `POST /api/v1/chat/sessions/{session_id}/messages` — Send a question and receive a RAG-grounded response with source citations

---

## Running Tests

Backend tests use `pytest`, `httpx`, `mongomock-motor`, and an isolated temporary ChromaDB directory so they run without external dependencies:

```bash
cd DocIQ/backend
pytest -v
```

Frontend production build verification:

```bash
cd DocIQ/frontend
npm run build
```

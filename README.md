# Multimodal RAG Document Intelligence System

Ask any question. Get cited answers from any document type — PDF, Word, Image, Excel, PowerPoint.

## Overview
This is an enterprise-grade AI application that allows users to upload any type of document and ask questions in plain English. The system returns accurate, cited answers with source page references. 

It is designed to use **Free APIs** out of the box (Google Gemini 2.0 Flash) and runs locally without expensive cloud dependencies.

## Features
- **Multi-Format Support**: Upload PDFs, Word (.docx), Excel (.xlsx), PowerPoint (.pptx), Images (PNG/JPG), and Text files.
- **Cited Answers**: Every answer includes exact source references (file name and page number).
- **Vision Capabilities**: Uses Gemini Vision to understand charts, diagrams, and scanned images.
- **Real-time Streaming**: Answers stream in real-time (SSE) just like ChatGPT.
- **FastAPI Backend**: Async Python backend.
- **React Frontend**: Modern, dark-mode, glassmorphism UI.

## Local Setup (Development)

### Prerequisites
- Python 3.11+
- Node.js 20+
- Google Gemini API Key (Free at https://aistudio.google.com/apikey)

### 1. Environment Setup
```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 2. Backend Setup
```bash
cd backend
python -m venv venv
# Windows: .\venv\Scripts\activate
# Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API runs at http://localhost:8000
Docs at http://localhost:8000/docs

### 3. Frontend Setup
Open a new terminal:
```bash
cd frontend
npm install
npm run dev
```
Frontend runs at http://localhost:5173

## Production Setup (Docker)

To run the entire stack (Frontend, Backend, Qdrant Vector DB) using Docker:

```bash
docker-compose up -d --build
```
The application will be available at http://localhost.

## Tech Stack
- **Backend**: FastAPI, SQLAlchemy, SQLite (Swappable to PostgreSQL)
- **Frontend**: React, TypeScript, Vite, Tailwind CSS, Zustand, React Query
- **AI/ML**: Google Gemini (LLM & Vision), sentence-transformers (Embeddings), LangChain (Text Splitting)
- **Vector DB**: Qdrant (In-memory for dev, Docker for prod)

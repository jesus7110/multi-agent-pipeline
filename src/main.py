"""Main application entry point with FastAPI REST API."""

from datetime import datetime
from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, AIMessage

from src.orchestration.graph import app as workflow_app
from src.orchestration.state import AgentState
from src.config.settings import get_settings
from src.utils.logging import setup_logging, get_logger
from src.utils.validators import validate_query, validate_session_id
from src.utils.helpers import generate_session_id
from src.preprocessing.knowledge_service import KnowledgeService

# Initialize settings and logging
settings = get_settings()
setup_logging(log_level=settings.log_level)
logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Multi-Agent RAG System",
    description="Intelligent multi-agent system for comprehensive query answering",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session storage (for demo)
# In production, use Redis or database
sessions: Dict[str, Dict[str, Any]] = {}


# Request/Response models
class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    question: str
    session_id: Optional[str] = None


class QueryResponse(BaseModel):
    """Response model for query endpoint."""
    answer: str
    sources: list
    agents_used: list
    metadata: Dict[str, Any]


class SessionResponse(BaseModel):
    """Response model for session endpoint."""
    session_id: str
    turn_count: int
    messages: list
    created_at: str


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Multi-Agent RAG System",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/v1/query", response_model=QueryResponse)
async def process_query(request: QueryRequest):
    """
    Process a user query through the multi-agent system.
    
    Args:
        request: Query request with question and optional session_id
    
    Returns:
        Query response with answer, sources, and metadata
    """
    try:
        # Validate query
        validate_query(request.question)
        
        # Get or create session
        session_id = request.session_id or generate_session_id()
        
        if session_id:
            validate_session_id(session_id)
        
        logger.info(f"Processing query for session {session_id}")
        
        # Load or create session state
        if session_id in sessions:
            # Existing session
            session_state = sessions[session_id]
            messages = session_state.get('messages', [])
            turn_count = session_state.get('turn_count', 0) + 1
        else:
            # New session
            messages = []
            turn_count = 1
            sessions[session_id] = {
                'created_at': datetime.now().isoformat(),
                'messages': messages,
                'turn_count': 0
            }
        
        # Add user message
        messages.append(HumanMessage(content=request.question))
        
        # Create initial state
        initial_state: AgentState = {
            'question': request.question,
            'session_id': session_id,
            'messages': messages,
            'rag_results': None,
            'sql_results': None,
            'web_results': None,
            'web_context': None,
            'reasoning_output': None,
            'agents_needed': None,
            'execution_strategy': None,
            'agents_used': [],
            'final_answer': '',
            'timestamp': datetime.now().isoformat(),
            'turn_count': turn_count,
            'error': None
        }
        
        # Execute workflow
        logger.info("Invoking LangGraph workflow")
        result = workflow_app.invoke(initial_state)
        
        # Extract final answer
        final_answer = result.get('final_answer', 'No answer generated')
        
        # Add AI message to history
        messages.append(AIMessage(content=final_answer))
        
        # Update session
        sessions[session_id]['messages'] = messages
        sessions[session_id]['turn_count'] = turn_count
        sessions[session_id]['last_query'] = datetime.now().isoformat()
        
        # Extract sources
        sources = extract_sources(result)
        
        # Build response
        response = QueryResponse(
            answer=final_answer,
            sources=sources,
            agents_used=result.get('agents_used', []),
            metadata={
                'session_id': session_id,
                'timestamp': result.get('timestamp', datetime.now().isoformat()),
                'turn_count': turn_count
            }
        )
        
        logger.info(f"Query processed successfully for session {session_id}")
        
        return response
    
    except Exception as e:
        logger.error(f"Query processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/session/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """
    Get session details.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Session information
    """
    try:
        validate_session_id(session_id)
        
        if session_id not in sessions:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session = sessions[session_id]
        
        # Format messages
        formatted_messages = []
        for msg in session.get('messages', []):
            formatted_messages.append({
                'role': msg.type,
                'content': msg.content
            })
        
        return SessionResponse(
            session_id=session_id,
            turn_count=session.get('turn_count', 0),
            messages=formatted_messages,
            created_at=session.get('created_at', '')
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/session/{session_id}")
async def delete_session(session_id: str):
    """
    Delete a session.
    
    Args:
        session_id: Session identifier
    
    Returns:
        Success message
    """
    try:
        validate_session_id(session_id)
        
        if session_id in sessions:
            del sessions[session_id]
            logger.info(f"Deleted session {session_id}")
            return {"message": "Session deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Session not found")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def extract_sources(result: Dict[str, Any]) -> list:
    """
    Extract sources from result.
    
    Args:
        result: Workflow result
    
    Returns:
        List of source dictionaries
    """
    sources = []
    
    # RAG sources
    if result.get('rag_results'):
        for doc in result['rag_results']:
            metadata = doc.get('metadata', {})
            sources.append({
                'type': 'internal',
                'source': metadata.get('source', 'Internal Document'),
                'score': doc.get('similarity_score', 0)
            })
    
    # SQL sources
    if result.get('sql_results'):
        sql_data = result['sql_results']
        sources.append({
            'type': 'database',
            'source': 'Internal Database',
            'query': sql_data.get('query', '')
        })
    
    # Web sources
    if result.get('web_results'):
        for web_result in result['web_results']:
            sources.append({
                'type': 'web',
                'source': web_result.get('title', 'Web Source'),
                'url': web_result.get('url', ''),
                'score': web_result.get('quality_score', 0)
            })
    
    # Citations (if from synthesizer)
    if result.get('citations'):
        # Use citations instead
        sources = result['citations']
    
    return sources


# Initialize knowledge service
knowledge_service = KnowledgeService()


# Knowledge Management API Endpoints

class KnowledgeFileResponse(BaseModel):
    """Response model for knowledge file operations."""
    id: int
    filename: str
    status: str
    message: Optional[str] = None


class KnowledgeFileInfo(BaseModel):
    """Detailed knowledge file information."""
    id: int
    filename: str
    original_filename: str
    file_path: str
    file_size: int
    file_type: str
    status: str
    total_chunks: int
    processed_chunks: int
    metadata: Dict[str, Any]
    error_message: Optional[str]
    created_at: Optional[str]
    updated_at: Optional[str]
    processed_at: Optional[str]


class KnowledgeFileList(BaseModel):
    """Response model for file listing."""
    files: List[KnowledgeFileInfo]
    count: int
    limit: int
    offset: int


@app.post("/api/v1/knowledge", response_model=KnowledgeFileResponse)
async def upload_knowledge_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Upload a PDF file for knowledge base processing.
    
    Args:
        file: PDF file to upload
        background_tasks: FastAPI background tasks
    
    Returns:
        File information with processing status
    """
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are supported"
            )
        
        # Read file content
        content = await file.read()
        
        # Upload file
        result = knowledge_service.upload_file(
            file_content=content,
            original_filename=file.filename,
            file_type=file.content_type or "application/pdf"
        )
        
        # Queue processing in background
        file_id = result['id']
        background_tasks.add_task(knowledge_service.process_file, file_id)
        
        logger.info(f"Queued file {file_id} for background processing")
        
        return KnowledgeFileResponse(
            id=result['id'],
            filename=result['filename'],
            status=result['status'],
            message=result['message']
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"File upload failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/knowledge", response_model=KnowledgeFileList)
async def list_knowledge_files(
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """
    Get list of all knowledge files.
    
    Args:
        status: Optional status filter (QUEUED, PROCESSING, AVAILABLE, FAILED)
        limit: Maximum number of results
        offset: Pagination offset
    
    Returns:
        List of knowledge files with metadata
    """
    try:
        result = knowledge_service.list_files(status, limit, offset)
        
        return KnowledgeFileList(
            files=[KnowledgeFileInfo(**f) for f in result['files']],
            count=result['count'],
            limit=result['limit'],
            offset=result['offset']
        )
    
    except Exception as e:
        logger.error(f"Failed to list files: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/knowledge/{file_id}", response_model=KnowledgeFileInfo)
async def get_knowledge_file(file_id: int):
    """
    Get detailed information about a specific knowledge file.
    
    Args:
        file_id: Knowledge file ID
    
    Returns:
        Detailed file information
    """
    try:
        file_info = knowledge_service.get_file(file_id)
        
        if not file_info:
            raise HTTPException(status_code=404, detail="File not found")
        
        return KnowledgeFileInfo(**file_info)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get file info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/knowledge/{file_id}")
async def delete_knowledge_file(file_id: int):
    """
    Delete a knowledge file and its associated chunks.
    
    Args:
        file_id: Knowledge file ID
    
    Returns:
        Success message
    """
    try:
        deleted = knowledge_service.delete_file(file_id)
        
        if not deleted:
            raise HTTPException(status_code=404, detail="File not found")
        
        return {"message": "File deleted successfully", "file_id": file_id}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete file: {e}")
        raise HTTPException(status_code=500, detail=str(e))



if __name__ == "__main__":
    import uvicorn
    
    logger.info("Starting Multi-Agent RAG System")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")
    
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )

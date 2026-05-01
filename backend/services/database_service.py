"""
Database Service Module

This module handles all interactions with the application's database,
which is used to store conversation history and other persistent data.
It uses SQLAlchemy for ORM and SQLite as the database backend.
"""

import asyncio
import json
import os
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, create_engine, Column, Integer, String, Text, DateTime, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker, declarative_base

def canonicalize(obj):
    """
    Sắp xếp các dictionary theo key để đảm bảo JSON string luôn giống nhau 
    cho cùng một nội dung dữ liệu.
    """
    if isinstance(obj, dict):
        return {k: canonicalize(v) for k, v in sorted(obj.items())}
    if isinstance(obj, list):
        return [canonicalize(i) for i in obj]
    return obj

from backend.config.constants import get_data_dir
from backend.utils.enhanced_logging import get_logger
from backend.utils.timezone_utils import get_hanoi_now

# --- Configuration ---
DATABASE_DIR = get_data_dir()
DATABASE_URL = f"sqlite:///{os.path.join(DATABASE_DIR, 'conversations.db')}"

# --- Setup ---
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
logger = get_logger(__name__)


# --- ORM Model ---
class Message(Base):
    """
    SQLAlchemy model for storing individual messages (user or system).
    This represents the primitive unit of communication.
    """
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    trace_id = Column(String, index=True, nullable=False)
    conversation_id = Column(Integer, index=True, nullable=False)
    role = Column(String, nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)  # The actual message text
    content_type = Column(String)  # "text", "html", "audio", "image"
    timestamp = Column(DateTime(timezone=True), default=get_hanoi_now)
    
    def __repr__(self):
        return f"<Message(id={self.id}, role='{self.role}', content='{self.content[:30]}...')>"


class Conversation(Base):
    """
    SQLAlchemy model for storing basic conversation metadata.
    This model focuses on primitive fields only.
    """
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    trace_id = Column(String, index=True, nullable=False)
    session_id = Column(String, index=True)
    user_id = Column(String, index=True)
    timestamp = Column(DateTime(timezone=True), default=get_hanoi_now)
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, trace_id='{self.trace_id}')>"


class ProcessingStep(Base):
    """
    SQLAlchemy model for storing individual processing steps.
    This allows capturing the full graph execution flow in atomic units.
    """
    __tablename__ = "processing_steps"
    
    id = Column(Integer, primary_key=True, index=True)
    trace_id = Column(String, index=True, nullable=False)  # Links to the conversation trace
    node_name = Column(String)  # The graph node name (agent name) that processed this step
    step_type = Column(String)  # "intent_detection", "agent_call", "tool_call", etc.
    input_data = Column(Text)  # Input for this processing step
    output_data = Column(Text)  # Output from this processing step
    execution_time_ms = Column(Integer)  # How long this individual step took
    step_order = Column(Integer)  # Order of execution within the trace
    parent_step_id = Column(Integer, nullable=True)  # For hierarchical steps (e.g., tool calls within agent)
    timestamp = Column(DateTime(timezone=True), default=get_hanoi_now)
    
    def __repr__(self):
        return f"<ProcessingStep(id={self.id}, node_name='{self.node_name}', step_type='{self.step_type}')>"


class ApiCallLog(Base):
    """
    SQLAlchemy model for logging API gateway calls for performance analytics.
    """
    __tablename__ = "api_call_logs"

    id = Column(Integer, primary_key=True, index=True)
    adapter_name = Column(String, index=True)
    operation = Column(String, index=True)
    url = Column(String)
    type = Column(String)
    input_json = Column(Text)
    output_json = Column(Text)
    success = Column(Boolean, default=False)
    cached = Column(Boolean, default=False)
    start_time = Column(DateTime(timezone=True))
    end_time = Column(DateTime(timezone=True))
    time_executed = Column(Integer)
    created_at = Column(DateTime(timezone=True), default=get_hanoi_now)

    def __repr__(self):
        return f"<ApiCallLog(id={self.id}, adapter='{self.adapter_name}', op='{self.operation}', success={self.success}, cached={self.cached})>"


# --- Database Operations ---
def init_db():
    """
    Initializes the database and creates tables if they don't exist.
    This function should be called on application startup.
    Also applies lightweight migrations for SQLite as needed.
    """
    try:
        # Ensure the data directory exists
        os.makedirs(DATABASE_DIR, exist_ok=True)
        
        logger.info("Initializing database and creating tables...")
        Base.metadata.create_all(bind=engine)

        logger.info("Database tables created successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}", exc_info=True)
        raise

def get_db():
    """
    Dependency to get a database session.
    Ensures the session is closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Query Functions ---
def get_conversation_by_id(conversation_id: int):
    """
    Retrieves a complete conversation by ID, including all messages and processing steps.
    
    Args:
        conversation_id: The ID of the conversation to retrieve.
        
    Returns:
        dict: A dictionary containing the complete conversation data.
    """
    import json
    
    db = SessionLocal()
    try:
        # Get the base conversation
        conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not conversation:
            return None
        
        # Get all messages for this conversation
        messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.timestamp).all()
        
        # Get all processing steps for this trace
        steps = db.query(ProcessingStep).filter(
            ProcessingStep.trace_id == conversation.trace_id
        ).order_by(ProcessingStep.step_order).all()
        
        # Build a structured representation of the processing steps
        processing_steps = []
        for step in steps:
            step_data = {
                'id': step.id,
                'node_name': step.node_name,
                'step_type': step.step_type,
                'input': json.loads(str(step.input_data)) if step.input_data else {},
                'output': json.loads(str(step.output_data)) if step.output_data else {},
                'execution_time_ms': step.execution_time_ms,
                'step_order': step.step_order,
                'parent_step_id': step.parent_step_id,
                'timestamp': step.timestamp.isoformat()
            }
            processing_steps.append(step_data)
        
        # Format messages
        formatted_messages = []
        for msg in messages:
            formatted_messages.append({
                'id': msg.id,
                'role': msg.role,
                'content': msg.content,
                'content_type': msg.content_type,
                'timestamp': msg.timestamp.isoformat()
            })
        
        # Build the complete conversation object
        result = {
            'id': conversation.id,
            'trace_id': conversation.trace_id,
            'session_id': conversation.session_id,
            'user_id': conversation.user_id,
            'timestamp': conversation.timestamp.isoformat(),
            'messages': formatted_messages,
            'processing_steps': processing_steps,
            'execution_time_ms': sum(step.execution_time_ms for step in steps) if steps else None
        }
        
        return result
    except SQLAlchemyError as e:
        logger.error(f"Database error while retrieving conversation: {e}", exc_info=True)
        return None
    finally:
        db.close()


def get_conversations_by_user(user_id: str, limit: int = 10, offset: int = 0):
    """
    Retrieves a list of conversations for a specific user.
    
    Args:
        user_id: The ID of the user.
        limit: Maximum number of conversations to return.
        offset: Number of conversations to skip.
        
    Returns:
        list: A list of conversation summaries.
    """
    db = SessionLocal()
    try:
        # Get conversations for this user with pagination
        conversations = db.query(Conversation).filter(
            Conversation.user_id == user_id
        ).order_by(Conversation.timestamp.desc()).offset(offset).limit(limit).all()
        
        results = []
        for conversation in conversations:
            # Get the first user message and system response for each conversation
            user_message = db.query(Message).filter(
                Message.conversation_id == conversation.id,
                Message.role == 'user'
            ).order_by(Message.timestamp).first()
            
            assistant_message = db.query(Message).filter(
                Message.conversation_id == conversation.id,
                Message.role == 'assistant'
            ).order_by(Message.timestamp).first()
            
            # Add basic conversation summary to results
            results.append({
                'id': conversation.id,
                'trace_id': conversation.trace_id,
                'session_id': conversation.session_id,
                'user_query': user_message.content if user_message else None,
                'system_answer': assistant_message.content if assistant_message else None,
                'timestamp': conversation.timestamp.isoformat()
            })
            
        return results
    except SQLAlchemyError as e:
        logger.error(f"Database error while retrieving user conversations: {e}", exc_info=True)
        return []
    finally:
        db.close()


def get_conversation_analytics(start_date=None, end_date=None):
    """
    Retrieves analytics data for conversations within a specified time period.
    
    Args:
        start_date: The start date for the analytics period.
        end_date: The end date for the analytics period.
        
    Returns:
        dict: A dictionary containing analytics data.
    """
    from sqlalchemy import func
    from sqlalchemy.sql import text
    
    db = SessionLocal()
    try:
        # Set up the query with date filters if provided
        query = db.query(Conversation)
        if start_date:
            query = query.filter(Conversation.timestamp >= start_date)
        if end_date:
            query = query.filter(Conversation.timestamp <= end_date)
            
        # Get total conversation count
        total_conversations = query.count()
        
        # Get most common processing nodes (agents)
        node_counts = db.query(
            ProcessingStep.node_name, 
            func.count(ProcessingStep.id).label('count')
        ).filter(
            ProcessingStep.trace_id.in_(query.with_entities(Conversation.trace_id))
        ).group_by(
            ProcessingStep.node_name
        ).order_by(
            text('count DESC')
        ).limit(10).all()
        
        # Average execution time
        avg_execution_time = db.query(
            func.avg(ProcessingStep.execution_time_ms)
        ).filter(
            ProcessingStep.trace_id.in_(query.with_entities(Conversation.trace_id))
        ).scalar()
        
        # Format the results
        results = {
            'total_conversations': total_conversations,
            'avg_execution_time_ms': float(avg_execution_time) if avg_execution_time else 0,
            'top_nodes': [{'node': node, 'count': count} for node, count in node_counts]
        }
        
        return results
    except SQLAlchemyError as e:
        logger.error(f"Database error while retrieving analytics: {e}", exc_info=True)
        return {
            'total_conversations': 0,
            'total_tool_calls': 0,
            'avg_execution_time_ms': 0,
            'top_nodes': [],
            'top_tools': []
        }
    finally:
        db.close()


def get_or_create_conversation(
    trace_id: str,
    session_id: str,
    user_id: str
) -> Optional[int]:
    """
    Get existing conversation by trace_id or create a new one.
    
    Args:
        trace_id: The trace ID for the request.
        session_id: The session ID for the conversation.
        user_id: The ID of the user.
        
    Returns:
        int: The conversation ID.
    """
    db = SessionLocal()
    try:
        # Check if conversation already exists
        existing_conversation = db.query(Conversation).filter(
            Conversation.trace_id == trace_id
        ).first()
        
        if existing_conversation:
            return existing_conversation.id
            
        # Create new conversation
        conversation = Conversation(
            trace_id=trace_id,
            session_id=session_id,
            user_id=user_id,
            timestamp=get_hanoi_now()
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        
        logger.info(f"Created new conversation with ID {conversation.id} for trace {trace_id}")
        return conversation.id
        
    except SQLAlchemyError as e:
        logger.error(f"Database error while creating conversation: {e}", exc_info=True)
        db.rollback()
        return None
    finally:
        db.close()


def save_processing_step_realtime(
    trace_id: str,
    node_name: str,
    step_type: str,
    input_data: dict,
    output_data: dict = None,
    execution_time_ms: int = None,
    parent_step_id: int = None
) -> Optional[int]:
    """
    Save a processing step in real-time during execution.
    
    Args:
        trace_id: The trace ID for the request.
        node_name: The graph node (agent) name.
        step_type: Type of step (agent_call, tool_call, etc.).
        input_data: Input data for this step.
        output_data: Output data from this step (None if not completed).
        execution_time_ms: Execution time in milliseconds.
        parent_step_id: ID of parent step for hierarchical tracking.
        
    Returns:
        int: The processing step ID.
    """
    import json
    
    db = SessionLocal()
    try:
        # Get current step order
        max_order = db.query(func.max(ProcessingStep.step_order)).filter(
            ProcessingStep.trace_id == trace_id
        ).scalar() or 0
        
        # Create processing step
        step = ProcessingStep(
            trace_id=trace_id,
            node_name=node_name,
            step_type=step_type,
            input_data=json.dumps(input_data, ensure_ascii=False) if input_data else None,
            output_data=json.dumps(output_data, ensure_ascii=False) if output_data else None,
            execution_time_ms=execution_time_ms,
            step_order=max_order + 1,
            parent_step_id=parent_step_id,
            timestamp=get_hanoi_now()
        )
        
        db.add(step)
        db.commit()
        db.refresh(step)
        
        logger.debug(f"Saved processing step {step.id} for trace {trace_id}: {node_name} ({step_type})")
        return step.id
        
    except SQLAlchemyError as e:
        logger.error(f"Database error while saving processing step: {e}", exc_info=True)
        db.rollback()
        return None
    finally:
        db.close()


def update_processing_step_completion(
    step_id: int,
    output_data: dict,
    execution_time_ms: int
) -> bool:
    """
    Update a processing step with completion data.
    
    Args:
        step_id: The processing step ID to update.
        output_data: Output data from the completed step.
        execution_time_ms: Execution time in milliseconds.
        
    Returns:
        bool: True if successful, False otherwise.
    """
    import json
    
    db = SessionLocal()
    try:
        step = db.query(ProcessingStep).filter(ProcessingStep.id == step_id).first()
        if not step:
            logger.error(f"Processing step {step_id} not found")
            return False
            
        step.output_data = json.dumps(output_data, ensure_ascii=False) if output_data else None
        step.execution_time_ms = execution_time_ms
        
        db.commit()
        logger.debug(f"Updated processing step {step_id} with completion data")
        return True
        
    except SQLAlchemyError as e:
        logger.error(f"Database error while updating processing step: {e}", exc_info=True)
        db.rollback()
        return False
    finally:
        db.close()



def save_conversation(
    trace_id: str,
    session_id: str,
    user_id: str,
    user_query: str,
    system_answer: str,
    augmented_query: str = None,
    processed_by_agents: list = None,
    processing_steps: list = None,
    execution_graph: str = None,
    intent_classification: str = None,
    execution_time_ms: int = None,
    metadata: dict = None
):
    """
    Saves a complete conversation record to the database using the new normalized schema.
    This function breaks down the conversation into primitive components and stores them
    in the appropriate tables.

    Args:
        trace_id: The trace ID for the request.
        session_id: The session ID for the conversation.
        user_id: The ID of the user.
        user_query: The query sent by the user.
        system_answer: The answer generated by the system.
        augmented_query: User query enhanced with context, system prompts.
        processed_by_agents: List of agents that processed the query.
         processing_steps: List of processing steps with detailed execution data.
        execution_graph: JSON representation of the execution graph.
        intent_classification: Classification of the user's intent.
        execution_time_ms: Total execution time in milliseconds.
        metadata: Additional metadata for the conversation.

    Returns:
        int: The conversation ID if successful, None if failed.
    """
    import json
    
    db = SessionLocal()
    try:
        # Step 1: Get or create the conversation record
        conversation = db.query(Conversation).filter(
            Conversation.trace_id == trace_id
        ).first()
        
        if not conversation:
            # Create new conversation if it doesn't exist
            conversation = Conversation(
                trace_id=trace_id,
                session_id=session_id,
                user_id=user_id,
                timestamp=get_hanoi_now()
            )
            db.add(conversation)
            db.flush()  # Flush to get the conversation_id
        
        conversation_id = conversation.id
        
        # Step 2: Add the user and system messages
        user_message = Message(
            trace_id=trace_id,
            conversation_id=conversation_id,
            role="user",
            content=user_query,
            content_type="text",
            timestamp=get_hanoi_now()
        )
        db.add(user_message)
        
        system_message = Message(
            trace_id=trace_id,
            conversation_id=conversation_id,
            role="assistant",
            content=system_answer,
            content_type="text",
            timestamp=get_hanoi_now()
        )
        db.add(system_message)
        
        # Step 3: Add processing steps if available
        if processing_steps:
            for i, step in enumerate(processing_steps):
                # Extract step information
                node_name = step.get('node_name', '')
                step_type = step.get('step_type', '')
                input_data = json.dumps(step.get('input', {}), ensure_ascii=False)
                output_data = json.dumps(step.get('output', {}), ensure_ascii=False)
                step_time_ms = step.get('execution_time_ms', 0)
                parent_id = step.get('parent_step_id')
                
                # Create ProcessingStep record
                processing_step = ProcessingStep(
                    trace_id=trace_id,
                    node_name=node_name,
                    step_type=step_type,
                    input_data=input_data,
                    output_data=output_data,
                    execution_time_ms=step_time_ms,
                    step_order=i,
                    parent_step_id=parent_id,
                    timestamp=get_hanoi_now()
                )
                db.add(processing_step)
                db.flush()  # Get the step_id
        
        # Commit all changes
        db.commit()
        logger.info(f"Successfully saved conversation with trace_id: {trace_id} to normalized schema", 
                    extra={
                        'extra_fields': {
                            'event': 'conversation_saved_db',
                            'trace_id': trace_id,
                            'conversation_id': conversation_id,
                            'agents_involved': len(processed_by_agents) if processed_by_agents else 0
                        }
        })
        return conversation_id
    except SQLAlchemyError as e:
        logger.error(f"Database error while saving conversation: {e}", 
                     exc_info=True, 
                     extra={
                        'extra_fields': {
                            'event': 'db_save_error',
                            'trace_id': trace_id
                        }
                     })
        db.rollback()
        return None
    finally:
        db.close()



def save_api_call_log(
    adapter_name: str,
    operation: str,
    url: str,
    type: str,
    input_data: dict,
    output_data,
    success: bool,
    cached: bool,
    start_time: datetime,
    end_time: datetime
) -> Optional[int]:
    """
    Save an API call log entry with performance and payload details.

    Returns:
        int: The log entry ID if successful, None otherwise.
    """
    db = SessionLocal()
    try:
        # Compute execution time in milliseconds for convenience in SELECTs
        try:
            duration_ms = int((end_time - start_time).total_seconds() * 1000) if (start_time and end_time) else None
        except Exception:
            duration_ms = None

        log_entry = ApiCallLog(
            adapter_name=adapter_name,
            operation=operation,
            url=url,
            type=type,
            input_json=json.dumps(input_data, ensure_ascii=False, default=str) if input_data is not None else None,
            output_json=json.dumps(canonicalize(output_data), ensure_ascii=False, default=str) if output_data is not None else None,
            success=success,
            cached=cached,
            start_time=start_time,
            end_time=end_time,
            time_executed=duration_ms,
            created_at=get_hanoi_now()
        )
        db.add(log_entry)
        db.commit()
        db.refresh(log_entry)
        logger.debug(f"Saved API call log {log_entry.id} for {adapter_name}.{operation}")
        return log_entry.id
    except SQLAlchemyError as e:
        logger.error(f"Database error while Saving API call log: {e}", exc_info=True)
        db.rollback()
        return None
    finally:
        db.close()


# --- Async wrappers to avoid blocking event loop ---
async def get_or_create_conversation_async(trace_id: str, session_id: str, user_id: str) -> int:
    return await asyncio.to_thread(get_or_create_conversation, trace_id, session_id, user_id)


async def save_processing_step_realtime_async(
    trace_id: str,
    node_name: str,
    step_type: str,
    input_data: dict,
    output_data: Optional[dict] = None,
    execution_time_ms: Optional[int] = None,
    parent_step_id: Optional[int] = None,
) -> int:
    return await asyncio.to_thread(
        save_processing_step_realtime,
        trace_id,
        node_name,
        step_type,
        input_data,
        output_data,
        execution_time_ms,
        parent_step_id,
    )


async def update_processing_step_completion_async(step_id: int, output_data: dict, execution_time_ms: int) -> bool:
    return await asyncio.to_thread(update_processing_step_completion, step_id, output_data, execution_time_ms)


async def save_conversation_async(
    *,
    trace_id: str,
    session_id: str,
    user_id: str,
    user_query: str,
    system_answer: str,
    augmented_query: str | None = None,
    processed_by_agents: list | None = None,
    processing_steps: list | None = None,
    execution_graph: str | None = None,
    intent_classification: str | None = None,
    execution_time_ms: int | None = None,
    metadata: dict | None = None,
) -> int:
    return await asyncio.to_thread(
        save_conversation,
        trace_id,
        session_id,
        user_id,
        user_query,
        system_answer,
        augmented_query,
        processed_by_agents,
        processing_steps,
        execution_graph,
        intent_classification,
        execution_time_ms,
        metadata,
    )


async def save_api_call_log_async(
    *,
    adapter_name: str,
    operation: str,
    url: str,
    type: str,
    input_data: dict,
    output_data,
    success: bool,
    cached: bool,
    start_time: datetime,
    end_time: datetime,
) -> int:
    return await asyncio.to_thread(
        save_api_call_log,
        adapter_name,
        operation,
        url,
        type,
        input_data,
        output_data,
        success,
        cached,
        start_time,
        end_time,
    )

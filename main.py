from typing import TypedDict, Annotated, Optional
from langgraph.graph import add_messages, StateGraph, END, START
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_tavily import TavilySearch
from dotenv import load_dotenv
from uuid import uuid4
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import asyncio
import json
from langchain_core.runnables import RunnableConfig

from graph import Graph # Import the compiled graph

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def generate_chat_res(message: str, thread_id: Optional[str] = None):
    is_new_conversation = thread_id is None
    
    if is_new_conversation:
        new_thread_id = str(uuid4())
        config: RunnableConfig = {"configurable": {"thread_id": new_thread_id}}
        yield f"data: {json.dumps({'type': 'checkpoint', 'thread_id': new_thread_id})}\n\n"
    else:
        config = {"configurable": {"thread_id": thread_id}}
    
    # Initial status
    yield f"data: {json.dumps({'type': 'status', 'message': 'Processing your request...'})}\n\n"
    
    try:
        events = Graph.astream_events(
            {"messages": [HumanMessage(content=message)]},
            version="v2",
            config=config
        )
        
        current_response = ""
        is_searching = False
        search_complete = False
        is_writing = False
        
        async for event in events:
            event_kind = event.get("event", "")
            event_name = event.get("name", "")
            event_data = event.get("data", {})
            
            # Handle tool calling (searching)
            if event_kind == "on_chat_model_stream" and event_name == "chatbot":
                chunk = event_data.get("chunk", {})
                if chunk.get("tool_calls") and not is_searching:
                    is_searching = True
                    yield f"data: {json.dumps({'type': 'status', 'message': 'Searching the internet...'})}\n\n"
                    await asyncio.sleep(0.1)  # Small delay for UX
            
            # Handle tool execution
            if event_kind == "on_tool_start":
                tool_name = event_data.get("input", {}).get("query", "information")
                yield f"data: {json.dumps({'type': 'status', 'message': f'Reading sources about: {tool_name}'})}\n\n"
                await asyncio.sleep(0.5)  # Simulate reading time
            
            # Handle tool completion
            if event_kind == "on_tool_end" and not search_complete:
                search_complete = True
                is_searching = False
                yield f"data: {json.dumps({'type': 'status', 'message': 'Writing response...'})}\n\n"
                is_writing = True
                await asyncio.sleep(0.3)
            
            # Handle streaming response from the model
            if event_kind == "on_chat_model_stream" and event_name == "chatbot":
                chunk = event_data.get("chunk", {})
                
                # Handle content streaming
                if "content" in chunk and chunk["content"]:
                    if not is_writing and search_complete:
                        is_writing = True
                        yield f"data: {json.dumps({'type': 'status', 'message': 'Writing response...'})}\n\n"
                    
                    current_response += chunk["content"]
                    yield f"data: {json.dumps({'type': 'token', 'content': chunk['content']})}\n\n"
                    await asyncio.sleep(0.002)  # Control typing speed
            
            # Handle final AI message
            if event_kind == "on_chain_end" and event_name == "chatbot":
                output = event_data.get("output", {})
                messages = output.get("messages", [])
                
                if messages:
                    last_message = messages[-1]
                    if isinstance(last_message, AIMessage) and not last_message.tool_calls:
                        # If we haven't streamed the content yet (fallback)
                        if not current_response and last_message.content:
                            content = last_message.content
                            yield f"data: {json.dumps({'type': 'status', 'message': 'Writing response...'})}\n\n"
                            
                            # Stream character by character for typing effect
                            for char in content:
                                yield f"data: {json.dumps({'type': 'token', 'content': char})}\n\n"
                                await asyncio.sleep(0.02)
                        
                        # Signal completion
                        yield f"data: {json.dumps({'type': 'complete', 'message': 'Response complete'})}\n\n"
                        break
        
        # Fallback completion signal
        if current_response or search_complete:
            yield f"data: {json.dumps({'type': 'complete', 'message': 'Response complete'})}\n\n"
        
    except Exception as e:
        yield f"data: {json.dumps({'type': 'error', 'message': f'An error occurred: {str(e)}'})}\n\n"
    
    finally:
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

@app.get("/chat/{message}")
async def chat(message: str, thread_id: Optional[str] = Query(None)):
    return StreamingResponse(
        generate_chat_res(message, thread_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
        }
    )

@app.get("/")
async def root():
    return {"message": "Streaming Chatbot API is running!"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
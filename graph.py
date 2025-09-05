from typing import TypedDict, Annotated, Optional
from langgraph.graph import add_messages, StateGraph, END, START
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_tavily import TavilySearch
from dotenv import load_dotenv
from uuid import uuid4
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

load_dotenv()

llm = ChatGroq(model="llama-3.1-8b-instant")

search_tool = TavilySearch(max_results=5, topic="general")

tools = [search_tool]
memory = MemorySaver()
llm = llm.bind_tools(tools)

class ChatState(TypedDict):
    messages: Annotated[list, add_messages]

async def model(state: ChatState):
    result = await llm.ainvoke(state["messages"])
    return {"messages": [result]}

async def tool_router(state: ChatState):
    last_msg = state["messages"][-1]
    if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
        return "tool_node"
    else:
        return END

tool_node = ToolNode(tools=tools)

graph = StateGraph(ChatState)
graph.add_node("chatbot", model)
graph.add_node("tool_node", tool_node)
graph.set_entry_point("chatbot")

graph.add_conditional_edges(
    "chatbot",
    tool_router,
    {
        "tool_node": "tool_node",
        END: END,
    }
)
graph.add_edge("tool_node", "chatbot")

Graph = graph.compile(checkpointer=memory)

"""
The agent: sends the user's message to a Groq-hosted LLM along with a list of
available tools. The model decides whether to answer directly or call a tool
(or several). We execute whatever it asks for, feed the results back, and let
it produce a final answer. Every tool call is recorded in `trace` so the
frontend can show *why* the agent did what it did.
"""

import os
import json
import re
from dotenv import load_dotenv
from groq import Groq

from tools.rag_tool import search_knowledge_base
from tools.search_tool import web_search
from tools.calculator_tool import calculate
from tools.weather_tool import get_weather

load_dotenv()

client = Groq(api_key=os.environ["GROQ_API_KEY"])

MODEL = "llama-3.1-8b-instant"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": (
                "Search the local document knowledge base. Use this for questions "
                "about topics covered in the uploaded documents, e.g. concepts, "
                "definitions, or explanations that would live in reference material."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the live web. Use this for current events, real-time facts, "
                "or anything that would NOT be in a static local knowledge base."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Evaluate a mathematical expression. Use for any arithmetic or numeric computation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "A math expression, e.g. '23 * 47 + 12'",
                    }
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": (
                "Get the current weather for a specific named location. Use this "
                "instead of web_search whenever the question is specifically "
                "about weather, temperature, or conditions in a place."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "A city or place name, e.g. 'Kannur' or 'Bangalore, India'",
                    }
                },
                "required": ["location"],
            },
        },
    },
]

AVAILABLE_FUNCTIONS = {
    "search_knowledge_base": search_knowledge_base,
    "web_search": web_search,
    "calculate": calculate,
    "get_weather": get_weather,
}


def _looks_malformed(text: str) -> bool:
    """Catch cases where the model echoes tool-call syntax as its answer
    instead of a normal reply."""
    if not text:
        return True
    if "<function=" in text:
        return True
    if text.strip().startswith('{"query"') or text.strip().startswith('{"expression"'):
        return True
    if any(f"<{name}" in text for name in AVAILABLE_FUNCTIONS):
        return True
    return False


# Matches things like: <function=web_search>{"query": "..."}</function>
_FUNCTION_TAG = re.compile(r"<function=(\w+)>\s*(\{.*?\})\s*</function>", re.DOTALL)
# Matches things like: <web_search>{"query": "..."}</web_search>
_NAMED_TAG = re.compile(
    r"<(" + "|".join(AVAILABLE_FUNCTIONS.keys()) + r")>\s*(\{.*?\})\s*</\1>",
    re.DOTALL,
)


def _extract_fake_tool_calls(text: str):
    """If the model wrote out tool-call syntax as plain text instead of a real
    tool call, pull out (name, args) pairs so we can actually run them."""
    calls = []
    for pattern in (_FUNCTION_TAG, _NAMED_TAG):
        for name, raw_args in pattern.findall(text):
            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError:
                continue
            if name in AVAILABLE_FUNCTIONS:
                calls.append((name, args))
    return calls

MAX_TOOL_ROUNDS = 2  # safety limit so the agent can't loop forever


def run_agent(user_message: str, history: list | None = None) -> dict:
    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful assistant with access to tools. Use a tool "
                "whenever it would give you a more accurate or current answer "
                "than your own knowledge. For weather questions, always use "
                "get_weather instead of web_search. If no tool is needed, "
                "answer directly. "
                "Once a tool has returned results, use them to write a normal, "
                "direct answer in plain English — do not call the same tool "
                "again with a slightly different query, and never output raw "
                "function-call syntax as your answer. Use the earlier turns of "
                "the conversation for context (e.g. if the user says 'it' or "
                "'that', check what they were just talking about)."
            ),
        }
    ]

    if history:
        messages.extend(history)

    messages.append({"role": "user", "content": user_message})

    trace = []

    for round_index in range(MAX_TOOL_ROUNDS):
        allow_tools = round_index == 0  # only let the model call tools once

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS if allow_tools else None,
            tool_choice="auto" if allow_tools else "none",
            max_tokens=1024,
        )

        response_message = response.choices[0].message
        tool_calls = response_message.tool_calls

        if not tool_calls:
            if _looks_malformed(response_message.content):
                fake_calls = _extract_fake_tool_calls(response_message.content)

                if fake_calls:
                    # The model "wrote" a tool call as text instead of a real
                    # one — actually run whatever it asked for, for real.
                    for name, args in fake_calls:
                        real_output = AVAILABLE_FUNCTIONS[name](**args)
                        trace.append(
                            {"tool": name, "input": args, "output": str(real_output)[:600]}
                        )
                    tool_summary = "\n\n".join(
                        f"[{t['tool']}] {t['output']}" for t in trace
                    )
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "Here are the real tool results:\n\n"
                                + tool_summary
                                + "\n\nWrite your final answer in plain English "
                                "based on this. Do not output any tool syntax."
                            ),
                        }
                    )
                    final = client.chat.completions.create(
                        model=MODEL, messages=messages, tool_choice="none"
                    )
                    final_answer = final.choices[0].message.content
                    if _looks_malformed(final_answer):
                        final_answer = tool_summary
                    return {"answer": final_answer, "trace": trace}

                # No parseable fake call — just ask it to try again in plain English
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Please answer in plain English using the information "
                            "already gathered above. Do not call any more tools "
                            "and do not output function-call syntax."
                        ),
                    }
                )
                retry = client.chat.completions.create(model=MODEL, messages=messages)
                retry_answer = retry.choices[0].message.content
                if _looks_malformed(retry_answer):
                    retry_answer = (
                        "Here's what I found:\n\n"
                        + "\n\n".join(f"[{t['tool']}] {t['output']}" for t in trace)
                        if trace
                        else "I couldn't produce a clean answer for that — try rephrasing the question."
                    )
                return {"answer": retry_answer, "trace": trace}
            return {"answer": response_message.content, "trace": trace}

        messages.append(response_message)

        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            function_to_call = AVAILABLE_FUNCTIONS.get(function_name)

            if function_to_call is None:
                function_response = f"Unknown tool: {function_name}"
            else:
                function_response = function_to_call(**function_args)

            trace.append(
                {
                    "tool": function_name,
                    "input": function_args,
                    "output": str(function_response)[:600],
                }
            )

            messages.append(
                {
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": str(function_response),
                }
            )

        messages.append(
            {
                "role": "user",
                "content": (
                    "You now have the tool results above. Write your final answer "
                    "in plain English based on them. Do not call any tool again."
                ),
            }
        )

    # If we hit the round limit, force a final answer without further tool calls
    messages.append(
        {
            "role": "user",
            "content": (
                "Please answer in plain English using the information already "
                "gathered above. Do not call any more tools and do not output "
                "function-call syntax."
            ),
        }
    )
    final_response = client.chat.completions.create(model=MODEL, messages=messages)
    answer = final_response.choices[0].message.content
    if _looks_malformed(answer):
        answer = (
            "I found relevant information but had trouble phrasing a clean "
            "final answer. Here's what the tools returned:\n\n"
            + "\n\n".join(f"[{t['tool']}] {t['output']}" for t in trace)
        )
    return {"answer": answer, "trace": trace}
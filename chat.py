import asyncio
import json
import os
import sys
from datetime import datetime

from dotenv import load_dotenv
from groq import Groq
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

load_dotenv()  # loads GROQ_API_KEY from .env
MODEL = "openai/gpt-oss-120b"
groq = Groq(api_key=os.environ["GROQ_API_KEY"])


async def chat():
    # 1. Describe how to start the MCP server: run assistant_server.py
    #    with the same Python that is running this file (your .venv).
    params = StdioServerParameters(command=sys.executable, args=["assistant_server.py"])

    # 2. Start the server and open a session (a two-way connection) with it.
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 3. Ask the server which tools it has, and convert them into the
            #    format Groq expects (name, description, parameters).
            mcp_tools = (await session.list_tools()).tools
            tools = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description or "",
                        "parameters": t.inputSchema,
                    },
                }
                for t in mcp_tools
            ]

            # 4. The conversation history. The first message is the system prompt:
            #    instructions for the model, including today's date.
            now = datetime.now().strftime("%A, %d %B %Y, %H:%M")
            messages = [
                {
                    "role": "system",
                    "content": (
                        f"You are Pooja's personal assistant. Current date and time: {now}. "
                        "Use the available tools to manage her notes and her to-do tasks. "
                        "When she gives a due date or time, convert it to YYYY-MM-DDTHH:MM using today's date above. "
                        "Never invent notes or tasks: only report what the tools return. "
                        "Keep replies short and plain."
                    ),
                }
            ]
            print("Assistant ready. Type 'quit' to exit.")

            # 5. Outer loop: one pass per thing you type.
            while True:
                user_text = input("\nYou: ").strip()
                if user_text.lower() in ("quit", "exit"):
                    break
                if not user_text:
                    continue

                messages.append({"role": "user", "content": user_text})

                # 6. Inner loop: keep asking Groq until it answers in plain text.
                #    Groq may call a tool, read the result, then call another tool.
                while True:
                    response = groq.chat.completions.create(
                        model=MODEL, messages=messages, tools=tools
                    )
                    msg = response.choices[0].message

                    # No tool requested: this is the final answer, show it.
                    if not msg.tool_calls:
                        messages.append({"role": "assistant", "content": msg.content or ""})
                        print("Assistant:", msg.content)
                        break

                    # Groq wants tools: save its request in the history first.
                    messages.append(
                        {
                            "role": "assistant",
                            "content": msg.content or "",
                            "tool_calls": [
                                {
                                    "id": tc.id,
                                    "type": "function",
                                    "function": {
                                        "name": tc.function.name,
                                        "arguments": tc.function.arguments,
                                    },
                                }
                                for tc in msg.tool_calls
                            ],
                        }
                    )

                    # Run each requested tool on the MCP server and add its result
                    # to the history, so Groq can read it on the next pass.
                    for tc in msg.tool_calls:
                        args = json.loads(tc.function.arguments or "{}")
                        print(f"  [tool] {tc.function.name}({args})")
                        result = await session.call_tool(tc.function.name, args)
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc.id,  # links the result to the request
                                "content": result.content[0].text,
                            }
                        )


if __name__ == "__main__":
    asyncio.run(chat())
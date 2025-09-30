"""
AI Agent module for text-based conversations with OpenAI GPT models.
This module is independent and prepared for future MCP server integration.
"""

import os
from typing import List, Dict, Optional
from openai import OpenAI


class AIAgent:
    """
    Standalone AI Agent for conversational interactions with OpenAI's GPT models.
    Maintains conversation context and prepared for MCP server integration.
    """

    def __init__(
        self, 
        model: str = "gpt-5-mini",
        system_prompt: Optional[str] = None,
        max_history: int = 50
    ):
        """
        Initialize the AI Agent.

        Args:
            model: OpenAI model to use (default: gpt-5-mini)
            system_prompt: Optional system prompt to set agent behavior
            max_history: Maximum number of messages to keep in context (default: 50)
        """
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.model = model
        self.max_history = max_history

        # Conversation history for context management
        self.conversation_history: List[Dict[str, str]] = []

        # Set system prompt if provided
        if system_prompt:
            self.conversation_history.append({
                "role": "system",
                "content": system_prompt
            })

        # MCP server integration placeholders
        self._mcp_server = None  # Placeholder for future MCP server instance
        self._mcp_tools = []  # Placeholder for MCP tools registry

        print(f"AI Agent initialized with model: {self.model}")

    # ===== MCP SERVER INTEGRATION POINTS =====
    # These methods are prepared for future MCP server integration

    def _setup_mcp_server(self, server_config: Dict):
        """
        Placeholder for MCP server setup.
        Will be implemented when MCP server is added.

        Args:
            server_config: Configuration for MCP server
        """
        # TODO: Initialize MCP server connection
        # self._mcp_server = MCPServer(**server_config)
        pass

    def _register_mcp_tool(self, tool_name: str, tool_handler):
        """
        Placeholder for registering MCP tools.

        Args:
            tool_name: Name of the tool
            tool_handler: Handler function for the tool
        """
        # TODO: Register tools with MCP server
        # self._mcp_tools.append({"name": tool_name, "handler": tool_handler})
        pass

    def _invoke_mcp_tool(self, tool_name: str, parameters: Dict):
        """
        Placeholder for invoking MCP tools.

        Args:
            tool_name: Name of the tool to invoke
            parameters: Parameters for the tool

        Returns:
            Tool execution result
        """
        # TODO: Invoke tool through MCP server
        # return self._mcp_server.invoke_tool(tool_name, parameters)
        pass

    # ===== CORE CONVERSATION METHODS =====

    def chat(self, user_message: str) -> str:
        """
        Send a message to the AI and get a response while maintaining context.

        Args:
            user_message: The user's message

        Returns:
            The AI's response
        """
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })

        # Trim history if it exceeds max_history
        self._trim_history()

        try:
            # Call OpenAI API with conversation history
            response = self.client.chat.completions.create(
                model=self.model,
                messages=self.conversation_history,
                temperature=0.7,
                max_tokens=1000
            )

            # Extract assistant's response
            assistant_message = response.choices[0].message.content

            # Add assistant's response to history
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })

            return assistant_message

        except Exception as e:
            error_msg = f"Error communicating with OpenAI: {e}"
            print(error_msg)
            return f"I apologize, but I encountered an error: {str(e)}"

    def _trim_history(self):
        """Trim conversation history to max_history, keeping system prompt."""
        if len(self.conversation_history) > self.max_history:
            # Keep system prompt if it exists
            system_messages = [msg for msg in self.conversation_history if msg["role"] == "system"]
            other_messages = [msg for msg in self.conversation_history if msg["role"] != "system"]

            # Keep most recent messages
            trimmed_messages = other_messages[-(self.max_history - len(system_messages)):]
            self.conversation_history = system_messages + trimmed_messages

    def clear_context(self):
        """Clear conversation history, keeping only the system prompt."""
        system_messages = [msg for msg in self.conversation_history if msg["role"] == "system"]
        self.conversation_history = system_messages
        print("Conversation context cleared.")

    def get_context_length(self) -> int:
        """Get the current number of messages in the conversation history."""
        return len(self.conversation_history)

    def get_conversation_summary(self) -> List[Dict[str, str]]:
        """Get a summary of the current conversation history."""
        return [
            {
                "role": msg["role"],
                "content": msg["content"][:100] + "..." if len(msg["content"]) > 100 else msg["content"]
            }
            for msg in self.conversation_history
        ]

    def set_system_prompt(self, system_prompt: str):
        """
        Set or update the system prompt.

        Args:
            system_prompt: New system prompt
        """
        # Remove existing system prompts
        self.conversation_history = [msg for msg in self.conversation_history if msg["role"] != "system"]

        # Add new system prompt at the beginning
        self.conversation_history.insert(0, {
            "role": "system",
            "content": system_prompt
        })
        print("System prompt updated.")


# Demo function to showcase the agent
def demo_conversation():
    """
    Demonstration of the AI Agent capabilities.
    Run this to test the agent independently.
    """
    print("=" * 50)
    print("AI Agent Demo - Text-based conversation with GPT")
    print("=" * 50)

    # Initialize agent with a custom system prompt
    agent = AIAgent(
        model="gpt-4o-mini",
        system_prompt="You are a helpful and friendly AI assistant. Keep responses concise but informative."
    )

    # Example conversation
    print("\n--- Starting conversation ---\n")

    # First message
    print("User: Hello! Who are you?")
    response = agent.chat("Hello! Who are you?")
    print(f"Agent: {response}\n")

    # Second message (context is maintained)
    print("User: What can you help me with?")
    response = agent.chat("What can you help me with?")
    print(f"Agent: {response}\n")

    # Third message (context is still maintained)
    print("User: Can you remember what I asked you first?")
    response = agent.chat("Can you remember what I asked you first?")
    print(f"Agent: {response}\n")

    # Show context info
    print(f"--- Context Info ---")
    print(f"Total messages in context: {agent.get_context_length()}")

    print("\n--- Conversation Summary ---")
    for msg in agent.get_conversation_summary():
        print(f"{msg['role']}: {msg['content']}")

    print("\n" + "=" * 50)
    print("Demo completed. Agent is ready for MCP integration.")
    print("=" * 50)


if __name__ == "__main__":
    # Run demo if executed directly
    demo_conversation()

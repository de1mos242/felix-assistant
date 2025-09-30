"""
AI Agent module for text-based conversations with OpenAI GPT models.
This module is independent and prepared for future MCP server integration.
"""

import os
import json
import logging
from typing import List, Dict, Optional, Any
from openai import OpenAI
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AIAgent:
    """
    Standalone AI Agent for conversational interactions with OpenAI's GPT models.
    Maintains conversation context and prepared for MCP server integration.
    Includes Spotify integration for song search.
    """

    def __init__(
        self, 
        model: str = "gpt-4o-mini",
        system_prompt: Optional[str] = None,
        max_history: int = 50,
        enable_spotify: bool = True
    ):
        """
        Initialize the AI Agent.

        Args:
            model: OpenAI model to use (default: gpt-4o-mini)
            system_prompt: Optional system prompt to set agent behavior
            max_history: Maximum number of messages to keep in context (default: 50)
            enable_spotify: Enable Spotify integration for song search (default: True)
        """
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.model = model
        self.max_history = max_history
        self.enable_spotify = enable_spotify

        # Initialize Spotify client if enabled
        self.spotify = None
        if self.enable_spotify:
            try:
                # Check for credentials with both naming conventions
                client_id = os.getenv("SPOTIFY_CLIENT_ID") or os.getenv("SPOTIPY_CLIENT_ID")
                client_secret = os.getenv("SPOTIFY_CLIENT_SECRET") or os.getenv("SPOTIPY_CLIENT_SECRET")

                logger.debug(f"Checking Spotify credentials: client_id={'set' if client_id else 'not set'}, client_secret={'set' if client_secret else 'not set'}")

                if client_id and client_secret:
                    auth_manager = SpotifyClientCredentials(
                        client_id=client_id,
                        client_secret=client_secret
                    )
                    self.spotify = spotipy.Spotify(auth_manager=auth_manager)
                    logger.info("Spotify integration enabled successfully")
                    print("Spotify integration enabled")
                else:
                    logger.warning("Spotify credentials not found in environment variables")
                    print("Warning: Spotify credentials not found. Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET")
                    print("You can either:")
                    print("  1. Create a .env file with SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET")
                    print("  2. Set them as environment variables in your system")
                    print("  3. Export them in your terminal: export SPOTIFY_CLIENT_ID='your_id'")
                    self.enable_spotify = False
            except Exception as e:
                print(f"Failed to initialize Spotify: {e}")
                self.enable_spotify = False

        # Conversation history for context management
        self.conversation_history: List[Dict[str, str]] = []

        # Set default system prompt with Spotify capabilities if none provided
        if not system_prompt and self.enable_spotify:
            system_prompt = (
                "You are a helpful AI assistant with access to Spotify. "
                "You can search for songs when users ask about music. "
                "Use the search_spotify_songs function to find songs they're looking for."
            )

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

    # ===== SPOTIFY INTEGRATION =====

    def _get_spotify_tools(self) -> List[Dict[str, Any]]:
        """
        Define Spotify tools for OpenAI function calling.

        Returns:
            List of tool definitions
        """
        if not self.enable_spotify:
            return []

        return [
            {
                "type": "function",
                "function": {
                    "name": "search_spotify_songs",
                    "description": "Search for songs on Spotify by song name, artist, or keywords",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The search query (song name, artist, or keywords)"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "Number of results to return (default: 5, max: 20)",
                                "minimum": 1,
                                "maximum": 20
                            }
                        },
                        "required": ["query"]
                    }
                }
            }
        ]

    def search_spotify_songs(self, query: str, limit: int = 5) -> str:
        """
        Search Spotify for songs.

        Args:
            query: Search query (song name, artist, or keywords)
            limit: Number of results to return

        Returns:
            Formatted search results as string
        """
        logger.info(f"Spotify search fired with query: '{query}' (limit: {limit})")

        if not self.spotify:
            return "Spotify is not available. Please configure Spotify credentials."

        try:
            results = self.spotify.search(q=query, type="track", limit=limit)
            items = results["tracks"]["items"]

            if not items:
                return f"No songs found for '{query}'"

            output = f"Found {len(items)} song(s) for '{query}':\n\n"
            for i, track in enumerate(items, 1):
                artists = ", ".join([artist["name"] for artist in track["artists"]])
                output += f"{i}. {track['name']} by {artists}\n"
                output += f"   Album: {track['album']['name']}\n"
                output += f"   URL: {track['external_urls']['spotify']}\n\n"

            return output

        except Exception as e:
            return f"Error searching Spotify: {str(e)}"

    def _execute_function_call(self, function_name: str, arguments: Dict[str, Any]) -> str:
        """
        Execute a function call from OpenAI.

        Args:
            function_name: Name of the function to execute
            arguments: Function arguments

        Returns:
            Function execution result as string
        """
        if function_name == "search_spotify_songs":
            return self.search_spotify_songs(**arguments)
        else:
            return f"Unknown function: {function_name}"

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
        Supports function calling for Spotify integration.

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
            # Get tools if Spotify is enabled
            tools = self._get_spotify_tools() if self.enable_spotify else None

            if tools:
                logger.info(f"Spotify tools enabled, sending {len(tools)} tool(s) to OpenAI")
            else:
                logger.info("No tools enabled for this request")

            # Call OpenAI API with conversation history
            api_params = {
                "model": self.model,
                "messages": self.conversation_history,
                "temperature": 0.7,
                "max_tokens": 1000
            }

            if tools:
                api_params["tools"] = tools
                api_params["tool_choice"] = "auto"

            logger.debug(f"Calling OpenAI API with model: {self.model}")
            response = self.client.chat.completions.create(**api_params)

            response_message = response.choices[0].message

            # Log whether tool calls were made
            if hasattr(response_message, 'tool_calls') and response_message.tool_calls:
                logger.info(f"Model requested {len(response_message.tool_calls)} tool call(s)")
            else:
                logger.debug("Model did not request any tool calls")

            # Check if the model wants to call a function
            if hasattr(response_message, 'tool_calls') and response_message.tool_calls:
                # Add assistant's response with tool calls to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": response_message.content,
                    "tool_calls": [
                        {
                            "id": tool_call.id,
                            "type": tool_call.type,
                            "function": {
                                "name": tool_call.function.name,
                                "arguments": tool_call.function.arguments
                            }
                        }
                        for tool_call in response_message.tool_calls
                    ]
                })

                # Execute each tool call
                for tool_call in response_message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)

                    logger.info(f"Executing function: {function_name} with args: {function_args}")
                    print(f"Calling function: {function_name} with args: {function_args}")

                    # Execute the function
                    function_response = self._execute_function_call(function_name, function_args)
                    logger.debug(f"Function {function_name} returned: {function_response[:100]}...")

                    # Add function response to history
                    self.conversation_history.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": function_name,
                        "content": function_response
                    })

                # Get final response from the model
                second_response = self.client.chat.completions.create(
                    model=self.model,
                    messages=self.conversation_history,
                    temperature=0.7,
                    max_tokens=1000
                )

                assistant_message = second_response.choices[0].message.content

                # Add final response to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": assistant_message
                })

                return assistant_message

            else:
                # No function call, just return the response
                assistant_message = response_message.content

                # Add assistant's response to history
                self.conversation_history.append({
                    "role": "assistant",
                    "content": assistant_message
                })

                return assistant_message

        except Exception as e:
            error_msg = f"Error communicating with OpenAI: {e}"
            logger.error(error_msg, exc_info=True)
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
    Demonstration of the AI Agent capabilities with Spotify song search.
    Run this to test the agent independently.
    """
    print("=" * 50)
    print("AI Agent Demo - Text-based conversation with GPT + Spotify")
    print("=" * 50)

    # Initialize agent with Spotify integration
    agent = AIAgent(
        model="gpt-4o-mini",
        enable_spotify=True
    )

    # Example conversation
    print("\n--- Starting conversation ---\n")

    # First message
    # print("User: Hello! What can you do?")
    # response = agent.chat("Hello! What can you do?")
    # print(f"Agent: {response}\n")

    # Second message - test Spotify song search
    q1 = "Do you know a song Ich bin der brennende comet"
    print(f"User: {q1}")
    response = agent.chat(q1)
    print(f"Agent: {response}\n")

    # Third message - context is maintained
    q2 = "I want to hear a song from scooter about we are going to party tonight"
    print(f"User: {q2}")
    response = agent.chat(q2)
    print(f"Agent: {response}\n")

    # Show context info
    print(f"--- Context Info ---")
    print(f"Total messages in context: {agent.get_context_length()}")

    print("\n" + "=" * 50)
    print("Demo completed. Agent is ready for MCP integration.")
    print("=" * 50)


if __name__ == "__main__":
    # Run demo if executed directly
    demo_conversation()

import os
import json
import anthropic
from pydantic import BaseModel, Field

class Agent:
    def __init__(self, client, get_user_message, tools=None):
        self.client = client
        self.get_user_message = get_user_message
        self.tools = tools or []

    def run(self):
        conversation = []
        print("Chat with Claude (use 'ctrl-d' to quit)")

        read_user_input = True
        while True:
            if read_user_input:
                print("\033[94mYou\033[0m: ", end="")
                user_input, ok = self.get_user_message()
                if not ok:
                    break

                user_message = {"role": "user", "content": [{"type": "text", "text": user_input}]}
                conversation.append(user_message)

            message = self.run_inference(conversation)
            conversation.append({"role": "assistant", "content": message.content})
            
            tool_results = []
            for content in message.content:
                if content.type == "text":
                    print(f"\033[93mClaude\033[0m: {content.text}")
                elif content.type == "tool_use":
                    result = self.execute_tool(content.id, content.name, json.dumps(content.input))
                    tool_results.append(result)
    
            if not tool_results:
                read_user_input = True
                continue

            read_user_input = False
            conversation.append({"role": "user", "content": tool_results})

    def execute_tool(self, tool_id, name, input_data):
        for tool in self.tools:
            if tool.name == name:
                print(f"\033[92mtool\033[0m: {name}({input_data})")
                result, error = tool.function(input_data)
                if error:
                    return {"type": "tool_result", "tool_use_id": tool_id, "content": error, "is_error": True}
                return {"type": "tool_result", "tool_use_id": tool_id, "content": result, "is_error": False}
        return {"type": "tool_result", "tool_use_id": tool_id, "content": "tool not found", "is_error": True}

    def run_inference(self, conversation):
        tools = [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.input_schema,
            } for tool in self.tools
        ]

        message = self.client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            messages=conversation,
            tools=tools
        )
        return message

class ToolDefinition:
    def __init__(self, name, description, input_schema, function):
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.function = function
        


class ReadFileInput(BaseModel):
    path: str = Field(description="The relative path of a file in the working directory.")


def read_file(input_data):
    input_dict = json.loads(input_data)
    path = input_dict["path"]

    try:
        with open(path, 'r') as file:
            content = file.read()
        return content, None
    except Exception as e:
        return "", str(e)

read_file_definition = ToolDefinition(
    name="read_file",
    description="Read the contents of a given relative file path. Use this when you want to see what's inside a file. Do not use this with directory names.",
    input_schema=ReadFileInput.model_json_schema(),
    function=read_file
)

class ListFilesInput(BaseModel):
    path: str | None = Field(default="", description="Optional relative path to list files from. Defaults to current directory if not provided.")

def list_files(input_data):
    input_dict = json.loads(input_data) if input_data else {}
    path = input_dict.get("path", ".")

    try:
        files = []
        for root, dirs, filenames in os.walk(path):
            rel_path = os.path.relpath(root, path) if path != "." else "."
            if rel_path != ".":
                files.append(rel_path + "/")
            for fname in filenames:
                rel_file_path = os.path.join(rel_path, fname) if rel_path != "." else fname
                files.append(rel_file_path)
        return json.dumps(files), None
    except Exception as e:
        return "", str(e)

list_files_definition = ToolDefinition(
    name="list_files",
    description="List files and directories at a given path. If no path is provided, list files in the current directory.",
    input_schema=ListFilesInput.model_json_schema(),
    function=list_files

)
    


def main():
    client = anthropic.Anthropic()

    def get_user_message():
        try:
            user_input = input()
            return user_input, bool(user_input)
        except EOFError:
            return "", False

    tools = [read_file_definition, list_files_definition]
    agent = Agent(client, get_user_message, tools)
    agent.run()


if __name__ == "__main__":
    main()

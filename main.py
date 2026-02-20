import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types
import argparse
from prompts import system_prompt
from functions.call_function import available_functions, call_function
from config import MAX_ITERS



def main():
    parser = argparse.ArgumentParser(description='Chat with Gemini API')
    parser.add_argument('user_prompt', type=str, help='User prompt to send to Gemini API')
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()

    load_dotenv()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("API KEY NOT FOUND")
    
    client = genai.Client(api_key=api_key)
    messages = [types.Content(role="user", parts=[types.Part(text=args.user_prompt)])]

    if args.verbose:
        print(f"User prompt: {args.user_prompt}")
    
    
    for _ in range(MAX_ITERS):
        try:
            response = generate_content(client, messages, args.verbose)
            if response:
                print("Response:")
                print(response)
                return
        except Exception as e:
            print(f"Error in generate_content: {e}")
        

    print(f"Maximum iterations ({MAX_ITERS}) reached")
    sys.exit(1)





def generate_content(client,messages,verbose):
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=messages,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=[available_functions],
            temperature=0,
            ),
        )
    
    if response.usage_metadata == None:
        raise RuntimeError("Usage metadata is None")
    
    if verbose:
        print(f"Prompt tokens: {response.usage_metadata.prompt_token_count}")
        print(f"Response tokens: {response.usage_metadata.candidates_token_count}")

    if response.candidates:
        for candidate in response.candidates:
            if candidate.content:
                messages.append(candidate.content)

    if not response.function_calls:
        return response.text

    function_responses = []

    for function_call in response.function_calls:
        result = call_function(function_call, verbose)
        if (
            not result.parts
            or not result.parts[0].function_response
            or not result.parts[0].function_response.response
        ):
            raise RuntimeError(f"Empty function response for {function_call.name}")
        if verbose:
            print(f"-> {result.parts[0].function_response.response}")
        function_responses.append(result.parts[0])

    messages.append(types.Content(role="user", parts=function_responses))

    
    


if __name__ == "__main__":
    main()

# Santiago Saldaña Subías - A01708446 (05/12/2026)
# Diego Perea León - A01708350
# Console interface of the crafting agent. Run it from the root of the repo with: python src/main.py
# Add --json to also print the full structured answer.

import os
import sys
import json

from dotenv import load_dotenv


# Colors for the console.
BOLD = '\033[1m'  # Bold text.
GREEN = '\033[92m'  # Green text (answers).
YELLOW = '\033[93m'  # Yellow text (warnings).
reset = '\033[0m'  # Back to normal.

# Label shown above every answer, so the user always knows the answer comes from an AI.
AI_LABEL = '[Respuesta generada por IA, datos de Minecraft Java 1.21. Puede equivocarse.]'

# Words that close the program.
EXIT_WORDS = ['salir', 'exit', 'quit', 'q']


# Function to print one result of the agent.
def show_result(result, show_json):
    answer = result['answer']

    # We print the answer text with the AI label (transparency obligation, see the governance document).
    print(f'\n{AI_LABEL}')
    print(f'{GREEN}{answer.answer}{reset}')

    # If there are materials we print them as a list.
    if answer.materials:
        print(f'\n{BOLD}Materiales:{reset}')
        for material in answer.materials:
            print(f'  - {material.count} x {material.item}')

    # If there are steps we print them numbered.
    if answer.steps:
        print(f'\n{BOLD}Pasos:{reset}')
        for idx, step in enumerate(answer.steps, start=1):
            print(f'  {idx}. {step}')

    # We print the tools used, the tokens and any warning (useful to see what the agent did).
    tools_used = [call['name'] for call in result['tool_calls']]
    print(f'\n[tools: {tools_used or "none"} | tokens in/out: {result["usage"]["input_tokens"]}/'
          f'{result["usage"]["output_tokens"]} | {result["latency_s"]} s | status: {result["status"]}]')
    if result['warnings']:
        print(f'{YELLOW}[warnings: {result["warnings"]}]{reset}')

    # If the user asked for it we print the whole JSON.
    if show_json:
        print(json.dumps(answer.model_dump(), indent=2, ensure_ascii=False))


# Main function.
def main():

    # We load the API key from the .env file and check that it exists.
    load_dotenv()
    if not (os.getenv('GEMINI_API_KEY') or os.getenv('GOOGLE_API_KEY')):
        print('\nError. GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.')
        return

    # We import the agent here so the error above shows before the client is created.
    from agent import CraftingAgent
    agent = CraftingAgent()
    show_json = '--json' in sys.argv

    print('=' * 60)
    print(f'{BOLD}  Minecraft Crafting Agent{reset} (Java 1.21, model: {agent.model})')
    print('  Pregunta sobre recetas, materiales, bloques, mobs o comida.')
    print("  Escribe 'salir' para terminar.")
    print('=' * 60)

    # We keep asking until the user writes an exit word.
    while True:
        question = input('\n> ')
        if question.lower().strip() in EXIT_WORDS:
            print('\nBye.')
            return
        show_result(agent.ask(question), show_json)


# We check if this is being executed in main.
if __name__ == '__main__':

    # We start the program and exit cleanly with Ctrl+C.
    try:
        main()
    except KeyboardInterrupt:
        print('\n\nProgram closed by the user.')

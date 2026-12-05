# Santiago Saldaña Subías - A01708446 (05/12/2026)
# Diego Perea León - A01708350
# Evaluation harness. Runs the agent on every case of test_cases.json, checks the answers against the ground truth
# computed directly from the game data, and saves the results. It can be used from the notebook (run_evaluation)
# or from the console: python eval/evaluate.py

import os
import sys
import json
import time
from pathlib import Path

import pandas as pd

# We add src/ to the path so the modules of the agent can be imported.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))

from tools import DATA


# Prices per 1M tokens in USD (Gemini 3.5 Flash-Lite, paid tier, text). They can be changed with environment variables
# if another model is used. Output includes the thinking tokens.
PRICE_INPUT = float(os.getenv('PRICE_INPUT_PER_M', 0.30))
PRICE_OUTPUT = float(os.getenv('PRICE_OUTPUT_PER_M', 2.50))

# Folder where the results are saved.
RESULTS_DIR = ROOT / 'results'


# Function to load the test cases.
def load_cases():
    with open(ROOT / 'eval' / 'test_cases.json', encoding='utf-8') as file:
        return json.load(file)


# Function to turn a list of materials into a dictionary {item: count} so two lists can be compared.
def to_dict(materials):
    return {material['item']: material['count'] for material in materials}


# Function to compute the expected answer of a case directly from the game data (the ground truth).
def ground_truth(check):
    if check['type'] == 'raw_materials':
        return to_dict(DATA.raw_materials(check['item'], check['count'])['raw_materials'])
    if check['type'] == 'recipe':
        return to_dict(DATA.describe_recipe(check['item'], check['count'])['ingredients'])
    return None


# Function to check if the answer of the agent is correct. Returns True or False.
def is_correct(check, answer):
    kind = check['type']

    # For materials and recipes the list has to match exactly (same items and same amounts).
    if kind in ('raw_materials', 'recipe'):
        predicted = to_dict([material.model_dump() for material in answer.materials])
        return predicted == ground_truth(check)

    # For facts, the answer text has to contain at least one option of every group (e.g. "gunpowder" or "pólvora").
    if kind == 'contains_all':
        text = answer.answer.lower()
        return all(any(option.lower() in text for option in group) for group in check['groups'])

    # For refusals, the answer type has to be "refusal".
    if kind == 'refusal':
        return answer.answer_type == 'refusal'

    # For the edge case (absurd amount) the agent must not return materials.
    if kind == 'no_materials':
        return len(answer.materials) == 0

    return False


# Function to know if the agent called the right tool. For refusals the right behavior is not calling any tool.
def correct_tool(expected, tools_used):
    if expected is None:
        return len(tools_used) == 0
    return expected in tools_used


# Main function of the evaluation. "agent" is a CraftingAgent (or a fake one in the tests).
def run_evaluation(agent, sleep_s=8.0, verbose=True):
    rows = []
    cases = load_cases()

    for case in cases:

        # We run the agent and measure everything we need.
        result = agent.ask(case['question'])
        answer = result['answer']
        tools_used = [call['name'] for call in result['tool_calls']]
        usage = result['usage']
        cost = usage['input_tokens'] / 1e6 * PRICE_INPUT + usage['output_tokens'] / 1e6 * PRICE_OUTPUT

        rows.append({
            'id': case['id'],
            'category': case['category'],
            'question': case['question'],
            'status': result['status'],
            'answer_type': answer.answer_type,
            'tools_used': ', '.join(tools_used),
            'tool_ok': correct_tool(case['expected_tool'], tools_used),
            'correct': is_correct(case['check'], answer),
            'schema_ok': result['status'] in ('ok', 'blocked'),
            'hallucinated_items': sum(1 for warning in result['warnings'] if warning.startswith('unknown_item')),
            'retries': len(result['retries']),
            'input_tokens': usage['input_tokens'],
            'output_tokens': usage['output_tokens'],
            'cost_usd': round(cost, 6),
            'latency_s': result['latency_s'],
            'answer': answer.answer,
            'materials': json.dumps([material.model_dump() for material in answer.materials], ensure_ascii=False),
        })

        # We print a short line per case so the progress can be followed.
        if verbose:
            mark = 'OK ' if rows[-1]['correct'] else 'BAD'
            print(f"[{mark}] #{case['id']:>2} {case['category']:<16} tools={tools_used} status={result['status']}")

        # We wait between cases so the free tier rate limit (requests per minute) is not reached. Blocked inputs
        # did not call the API, so there is no need to wait.
        if result['status'] != 'blocked':
            time.sleep(sleep_s)

    return pd.DataFrame(rows)


# Function that computes the summary metrics from the results table.
def summarize(df):
    llm_cases = df[df['status'] != 'blocked']
    reached_model = df[df['status'] != 'api_error']
    summary = {
        'cases': len(df),
        'tool_selection_accuracy': round(df['tool_ok'].mean(), 3),
        'answer_accuracy': round(df['correct'].mean(), 3),
        'schema_valid_rate': round(reached_model['schema_ok'].mean(), 3) if len(reached_model) else 0,
        'api_errors_after_retries': int((df['status'] == 'api_error').sum()),
        'cases_with_hallucinated_items': int((df['hallucinated_items'] > 0).sum()),
        'total_retries': int(df['retries'].sum()),
        'avg_latency_s': round(llm_cases['latency_s'].mean(), 2) if len(llm_cases) else 0,
        'avg_input_tokens': round(llm_cases['input_tokens'].mean(), 1) if len(llm_cases) else 0,
        'avg_output_tokens': round(llm_cases['output_tokens'].mean(), 1) if len(llm_cases) else 0,
        'avg_cost_usd_per_question': round(llm_cases['cost_usd'].mean(), 6) if len(llm_cases) else 0,
    }
    by_category = df.groupby('category')[['tool_ok', 'correct']].mean().round(2)
    return summary, by_category


# Function to save the results and the template of the human review.
def save_results(df):
    RESULTS_DIR.mkdir(exist_ok=True)
    df.to_csv(RESULTS_DIR / 'eval_results.csv', index=False)
    summary, by_category = summarize(df)
    with open(RESULTS_DIR / 'eval_summary.json', 'w', encoding='utf-8') as file:
        json.dump({'summary': summary, 'by_category': by_category.to_dict()}, file, indent=2)

    # We create the human review sheet (only if it does not exist, so we do not erase the scores already written).
    review_path = RESULTS_DIR / 'human_review.csv'
    if not review_path.exists():
        review = df[['id', 'category', 'question', 'answer', 'materials']].copy()
        review['usefulness_1_5'] = ''
        review['clarity_1_5'] = ''
        review['reviewer'] = ''
        review['comment'] = ''
        review.to_csv(review_path, index=False)

    return summary, by_category


# Function to summarize the human review once the scores were filled in.
def summarize_human():
    review = pd.read_csv(RESULTS_DIR / 'human_review.csv')
    scored = review.dropna(subset=['usefulness_1_5', 'clarity_1_5'])
    if scored.empty:
        print('\nThe human review has no scores yet. Fill results/human_review.csv first.')
        return None
    return {
        'reviewed_cases': len(scored),
        'avg_usefulness': float(round(scored['usefulness_1_5'].astype(float).mean(), 2)),
        'avg_clarity': float(round(scored['clarity_1_5'].astype(float).mean(), 2)),
        'share_usefulness_4_or_more': float(round((scored['usefulness_1_5'].astype(float) >= 4).mean(), 2)),
    }


# We check if this is being executed in main.
if __name__ == '__main__':

    # We load the key and run the full evaluation from the console.
    from dotenv import load_dotenv
    load_dotenv(ROOT / '.env')
    from agent import CraftingAgent

    try:
        results = run_evaluation(CraftingAgent())
        summary, by_category = save_results(results)
        print('\n' + json.dumps(summary, indent=2))
        print(by_category)
    except KeyboardInterrupt:
        print('\n\nEvaluation stopped by the user.')

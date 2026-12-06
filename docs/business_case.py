# Santiago Saldaña Subías - A01708446 (05/12/2026)
# Diego Perea León - A01708350
# Financial model of the business case (TCO, benefits, ROI, NPV, payback and sensitivity) for a Minecraft server
# network that adopts the crafting agent. Every assumption is in ASSUMPTIONS so it can be changed and re-run.
# Run with: python docs/business_case.py

import json


# Assumptions of the base scenario (monthly values in USD, 1 USD = 18 MXN approx.).
ASSUMPTIONS = {
    # Support side.
    'support_questions_per_month': 6000,  # Gameplay questions that reach the helpers (Discord tickets and in-game).
    'share_answerable': 0.55,  # Share that are about recipes, materials, blocks, mobs or food.
    'deflection_rate': 0.70,  # Share of those that the agent solves without a human.
    'minutes_per_question': 6,  # Average time of a helper per question.
    'helper_cost_per_hour': 6.0,  # Paid moderators/helpers (about MXN 108/h).

    # Retention side (new players that quit because they do not know how to progress).
    'new_players_per_month': 3000,
    'retention_uplift_pp': 0.015,  # +1.5 percentage points of day-30 retention.
    'paying_share': 0.08,  # Share of retained players that buy a rank or cosmetic.
    'revenue_per_paying_player_month': 8.0,
    'months_retained': 6,  # Average months that an extra retained player keeps paying.

    # Usage and costs.
    'agent_questions_per_month': 30000,  # Total use (support + players asking directly with /craft).
    'cost_per_question': 0.00135,  # Gemini 3.5 Flash-Lite, average measured in the evaluation.
    'cloud_per_month': 10.0,  # Cloud Run, logs and Secret Manager.
    'dev_hours': 120, 'integration_hours': 60, 'dev_cost_per_hour': 15.0,
    'legal_privacy_review': 600.0,  # Privacy notice, terms and parental consent flow (one time).
    'maintenance_hours_per_month': 10,  # Data updates, eval re-runs, human review sample, incidents.

    # Finance.
    'annual_discount_rate': 0.15,
    'months': 36,
}

# Adoption ramp (phase 1 pilot, phase 2 Discord + server, phase 3 full).
def adoption(month):
    if month <= 3:
        return 0.3
    if month <= 6:
        return 0.7
    return 1.0


# Function that builds the monthly cash flows and the main indicators.
def run_model(a):

    # One-time investment (month 0).
    investment = (a['dev_hours'] + a['integration_hours']) * a['dev_cost_per_hour'] + a['legal_privacy_review']

    # Monthly benefit at full adoption.
    deflected_hours = (a['support_questions_per_month'] * a['share_answerable'] * a['deflection_rate']
                       * a['minutes_per_question'] / 60)
    support_savings = deflected_hours * a['helper_cost_per_hour']
    retention_revenue = (a['new_players_per_month'] * a['retention_uplift_pp'] * a['paying_share']
                         * a['revenue_per_paying_player_month'] * a['months_retained'])

    # Monthly operating cost at full adoption.
    api_cost = a['agent_questions_per_month'] * a['cost_per_question']
    maintenance = a['maintenance_hours_per_month'] * a['dev_cost_per_hour']

    # We build the flows month by month (benefits and API cost scale with adoption, fixed costs do not).
    monthly_rate = (1 + a['annual_discount_rate']) ** (1 / 12) - 1
    flows = [-investment]
    for month in range(1, a['months'] + 1):
        level = adoption(month)
        benefit = (support_savings + retention_revenue) * level
        cost = api_cost * level + a['cloud_per_month'] + maintenance
        flows.append(benefit - cost)

    # NPV, ROI over the horizon and payback (first month where the cumulative flow is positive).
    npv = sum(flow / (1 + monthly_rate) ** month for month, flow in enumerate(flows))
    total_benefit = sum((support_savings + retention_revenue) * adoption(m) for m in range(1, a['months'] + 1))
    total_cost = investment + sum(api_cost * adoption(m) + a['cloud_per_month'] + maintenance
                                  for m in range(1, a['months'] + 1))
    roi = (total_benefit - total_cost) / total_cost
    cumulative = 0
    payback = None
    for month, flow in enumerate(flows):
        cumulative += flow
        if cumulative >= 0 and payback is None:
            payback = month

    return {'investment': round(investment, 2), 'support_savings_month': round(support_savings, 2),
            'deflected_hours_month': round(deflected_hours, 1), 'retention_revenue_month': round(retention_revenue, 2),
            'api_cost_month': round(api_cost, 2), 'maintenance_month': maintenance,
            'tco_36m': round(total_cost, 2), 'benefit_36m': round(total_benefit, 2), 'roi_36m': round(roi, 3),
            'npv': round(npv, 2), 'payback_month': payback}


# Function for the one-at-a-time sensitivity (each variable -30% and +30%, the rest stays in the base case).
def sensitivity(a, variables, change=0.3):
    rows = []
    for variable in variables:
        low = dict(a, **{variable: a[variable] * (1 - change)})
        high = dict(a, **{variable: a[variable] * (1 + change)})
        rows.append({'variable': variable, 'npv_-30%': run_model(low)['npv'], 'npv_+30%': run_model(high)['npv']})
    return sorted(rows, key=lambda row: -abs(row['npv_+30%'] - row['npv_-30%']))


# Scenarios (each one changes several variables at the same time). The conservative one assumes fewer answerable
# questions (30%) that take helpers less time (3 min).
SCENARIOS = {
    'pessimistic': {'deflection_rate': 0.45, 'retention_uplift_pp': 0.005, 'agent_questions_per_month': 50000,
                    'support_questions_per_month': 4000},
    'conservative': {'share_answerable': 0.30, 'minutes_per_question': 3, 'deflection_rate': 0.65},
    'base': {},
    'optimistic': {'deflection_rate': 0.80, 'retention_uplift_pp': 0.025, 'support_questions_per_month': 8000},
}


# We check if this is being executed in main.
if __name__ == '__main__':

    # We print the base case, the scenarios and the sensitivity.
    print(json.dumps(run_model(ASSUMPTIONS), indent=2))
    for name, changes in SCENARIOS.items():
        result = run_model(dict(ASSUMPTIONS, **changes))
        print(f"{name:<12} NPV={result['npv']:>10} ROI={result['roi_36m']:>7} payback={result['payback_month']}")
    print()
    for row in sensitivity(ASSUMPTIONS, ['deflection_rate', 'support_questions_per_month', 'helper_cost_per_hour',
                                         'retention_uplift_pp', 'cost_per_question', 'agent_questions_per_month',
                                         'dev_cost_per_hour', 'maintenance_hours_per_month']):
        print(row)

    # Break-even: minimum deflection rate (with no retention benefit) that gives NPV >= 0.
    for rate in [x / 100 for x in range(0, 101)]:
        if run_model(dict(ASSUMPTIONS, deflection_rate=rate, retention_uplift_pp=0))['npv'] >= 0:
            print(f'\nBreak-even deflection rate without retention benefit: {rate:.0%}')
            break

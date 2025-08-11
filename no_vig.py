import pandas as pd
from collections import defaultdict

# Breakeven true hit rate for PrizePicks 6-man flex (~54.2%)
BREAKEVEN_HIT_RATE = 0.542

def american_to_prob(odds):
    """Convert American odds to implied probability (with vig)."""
    if odds < 0:
        return abs(odds) / (abs(odds) + 100)
    else:
        return 100 / (odds + 100)

def no_vig_prob(over_odds, under_odds):
    """
    Calculate no-vig probabilities for Over and Under.
    :return: (over_prob, under_prob) as decimals (0–1)
    """
    over_imp = american_to_prob(over_odds)
    under_imp = american_to_prob(under_odds)
    total_imp = over_imp + under_imp
    over_no_vig = over_imp / total_imp
    under_no_vig = under_imp / total_imp
    return over_no_vig, under_no_vig

# Load data
prizepicks = pd.read_csv('prizepicks.csv')
oddsapi = pd.read_csv('oddsapi.csv')

profitable_picks = []

# Step 1: Build a hashmap for fast lookup
odds_lookup = defaultdict(list)
for _, row in oddsapi.iterrows():
    key = (row['player_name'], row['market_display'], row['line'])
    odds_lookup[key].append(row)

# Step 2: Loop through prizepicks and find matching odds
for _, pick in prizepicks.iterrows():
    key = (pick['player_name'], pick['stat_type'], pick['line_score'])
    matches = odds_lookup.get(key, [])

    # Group odds by bookmaker and prop_type
    bookmaker_odds = defaultdict(dict)
    for match in matches:
        bookmaker = match['bookmaker']
        prop_type = match['prop_type'].lower()
        bookmaker_odds[bookmaker][prop_type] = match['odds']

    # Track all no-vig probabilities and raw odds across books
    over_probs, over_odds_raw = [], []
    under_probs, under_odds_raw = [], []

    for odds in bookmaker_odds.values():
        if 'over' in odds and 'under' in odds:
            over_odds = odds['over']
            under_odds = odds['under']

            over_prob, under_prob = no_vig_prob(over_odds, under_odds)

            # Skip extreme probabilities (data issues)
            if over_prob >= 0.99 or under_prob >= 0.99:
                continue

            over_probs.append(over_prob)
            under_probs.append(under_prob)
            over_odds_raw.append(over_odds)
            under_odds_raw.append(under_odds)

    # Skip if no valid pairs found
    if not over_probs or not under_probs:
        continue

    # Average no-vig probabilities and odds across all books
    avg_over_prob = sum(over_probs) / len(over_probs)
    avg_under_prob = sum(under_probs) / len(under_probs)
    avg_over_odds = sum(over_odds_raw) / len(over_odds_raw)
    avg_under_odds = sum(under_odds_raw) / len(under_odds_raw)

    # Check if either side clears the breakeven threshold
    if avg_over_prob >= BREAKEVEN_HIT_RATE:
        profitable_picks.append({
            'player': pick['player_name'],
            'team': pick['team'],
            'stat': pick['stat_type'],
            'line': pick['line_score'],
            'prop_type': 'Over',
            'avg_true_hit_rate': round(avg_over_prob * 100, 2),
            'avg_odds': round(avg_over_odds, 2)
        })
    if avg_under_prob >= BREAKEVEN_HIT_RATE:
        profitable_picks.append({
            'player': pick['player_name'],
            'team': pick['team'],
            'stat': pick['stat_type'],
            'line': pick['line_score'],
            'prop_type': 'Under',
            'avg_true_hit_rate': round(avg_under_prob * 100, 2),
            'avg_odds': round(avg_under_odds, 2)
        })

# Step 3: Print results
profitable_picks = sorted(profitable_picks, key=lambda x: -x['avg_true_hit_rate'])

for pick in profitable_picks:
    print(f"{pick['player']} ({pick['team']}) - {pick['prop_type']} {pick['line']} {pick['stat']} "
          f"| Avg True Hit Rate: {pick['avg_true_hit_rate']}% | Avg Odds: {pick['avg_odds']}")

import pandas as pd
from collections import defaultdict

CUTOFF = 130
profitable_picks = []

# Load data
prizepicks = pd.read_csv('prizepicks.csv')
oddsapi = pd.read_csv('oddsapi.csv')

# Step 1: Build a hashmap for fast lookup
odds_lookup = defaultdict(list)
for _, row in oddsapi.iterrows():
    key = (row['player_name'], row['market_display'], row['line'])
    odds_lookup[key].append(row)

# Step 2: Loop through prizepicks and find matching odds
for _, pick in prizepicks.iterrows():
    key = (pick['player_name'], pick['stat_type'], pick['line_score'])
    matches = odds_lookup.get(key, [])

    # Separate Over and Under odds
    over_odds = []
    under_odds = []
    over_books = []
    under_books = []

    for match in matches:
        odds = match['odds']
        if odds < 0 and abs(odds) >= CUTOFF:
            if match['prop_type'].lower() == 'over':
                over_odds.append(odds)
                over_books.append(match['bookmaker'])
            elif match['prop_type'].lower() == 'under':
                under_odds.append(odds)
                under_books.append(match['bookmaker'])

    # Add to profitable_picks if 3+ books meet cutoff for Over
    if len(over_odds) >= 3:
        profitable_picks.append({
            'player': pick['player_name'],
            'team': pick['team'],
            'stat': pick['stat_type'],
            'line': pick['line_score'],
            'prop_type': 'Over',
            'odds': over_odds,
            'bookmaker': over_books
        })

    # Add to profitable_picks if 3+ books meet cutoff for Under
    if len(under_odds) >= 3:
        profitable_picks.append({
            'player': pick['player_name'],
            'team': pick['team'],
            'stat': pick['stat_type'],
            'line': pick['line_score'],
            'prop_type': 'Under',
            'odds': under_odds,
            'bookmaker': under_books
        })

# Step 3: Print results
sorted_profitable_picks = sorted(profitable_picks, key=lambda x: sum(abs(o) for o in x['odds']) / len(x['odds']))

for pick in sorted_profitable_picks:
    print(f"{pick['player']} ({pick['team']}) - {pick['prop_type']} {pick['line']} {pick['stat']} "
          f"({pick['odds']} - {pick['bookmaker']})")

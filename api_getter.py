import argparse
import json
import requests
import pandas as pd
from datetime import datetime
from typing import List, Dict

# Obtain the api key that was passed in from the command line
parser = argparse.ArgumentParser(description='MLB Props Fetcher')
parser.add_argument('--api-key', type=str, default='')
args = parser.parse_args()

# An api key is emailed to you when you sign up to a plan
# Get a free API key at https://api.the-odds-api.com/
API_KEY = args.api_key or 'YOUR_API_KEY_HERE'

# Sport key
SPORT = 'baseball_mlb'

# Bookmaker regions
BOOKMAKERS = 'betmgm,draftkings,bovada,pinnacle'

# Odds markets
MARKETS = 'batter_hits,batter_total_bases,batter_runs_scored,batter_hits_runs_rbis,batter_strikeouts,pitcher_strikeouts,pitcher_earned_runs,pitcher_outs,totals_1st_1_innings'

# Odds format
ODDS_FORMAT = 'american'

# Date format
DATE_FORMAT = 'iso'

def get_market_display_name(market_key: str) -> str:
    """Convert market key to display name"""
    market_names = {
        'batter_hits': 'Hits',
        'batter_total_bases': 'Total Bases',
        'batter_runs_scored': 'Runs',
        'batter_hits_runs_rbis': 'Hits+Runs+RBIs',
        'batter_strikeouts': 'Hitter Strikeouts',
        'pitcher_strikeouts': 'Pitcher Strikeouts',
        'pitcher_earned_runs': 'Earned Runs Allowed',
        'pitcher_outs': 'Pitching Outs',
        'totals_1st_1_innings': '1st Inning Runs Allowed'
    }
    return market_names.get(market_key, market_key)

def format_props_data(all_odds: List[Dict]) -> List[Dict]:
    """Format the odds data into a structured format for CSV"""
    formatted_props = []

    for game_data in all_odds:
        home_team = game_data.get('home_team')
        away_team = game_data.get('away_team')

        for bookmaker in game_data.get('bookmakers', []):
            bookmaker_name = bookmaker.get('title')
            last_update = bookmaker.get('last_update')

            for market in bookmaker.get('markets', []):
                market_key = market.get('key')
                market_display = get_market_display_name(market_key)

                for outcome in market.get('outcomes', []):
                    prop = {
                        'home_team': home_team,
                        'away_team': away_team,
                        'market_display': market_display,
                        'bookmaker': bookmaker_name,
                        'player_name': outcome.get('description', 'Unknown'),
                        'prop_type': outcome.get('name', 'Unknown'),  # Over/Under
                        'line': outcome.get('point'),
                        'odds': outcome.get('price'),
                        'last_update': last_update
                    }

                    formatted_props.append(prop)

    return formatted_props

def filter_standard_props(props: List[Dict]) -> List[Dict]:
    """Filter for standard over/under props (similar to PrizePicks standard odds)"""
    standard_props = []

    for prop in props:
        if prop['prop_type'].lower() in ['over', 'under']:
            standard_props.append(prop)

    return standard_props

def save_to_csv(props_data: List[Dict], filename: str = "oddsapi.csv") -> str:
    """Save props data to a fixed CSV file"""
    df = pd.DataFrame(props_data)
    
    # Drop unneeded columns
    df = df.drop(columns=['game_id', 'matchup', 'commence_time', 'market'], errors='ignore')
    
    # Sort by bookmaker, then player
    if not df.empty:
        df = df.sort_values(['market_display', 'player_name'])
    
    df.to_csv(filename, index=False)
    return filename

def print_summary_stats(props: List[Dict]) -> None:
    """Print summary statistics"""
    if not props:
        print("No props data to summarize.")
        return

    df = pd.DataFrame(props)

    print(f"\nSummary Statistics:")
    print(f"Total props: {len(props)}")
    print(f"Unique players: {df['player_name'].nunique()}")

    print(f"\nProps by market:")
    market_counts = df['market_display'].value_counts()
    for market, count in market_counts.items():
        print(f"  {market}: {count}")

    print(f"\nProp types:")
    prop_type_counts = df['prop_type'].value_counts()
    for prop_type, count in prop_type_counts.items():
        print(f"  {prop_type}: {count}")

def main():
    all_odds_data = []

    print("Fetching MLB events...")

    events_response = requests.get(f'https://api.the-odds-api.com/v4/sports/{SPORT}/events', params={
        'api_key': API_KEY,
    })

    if events_response.status_code != 200:
        print(f'Failed to get sports: status_code {events_response.status_code}, response body {events_response.text}')
        return

    events_json = events_response.json()
    if len(events_json) == 0:
        print('No events found')
        return

    print(f"Found {len(events_json)} MLB games. Fetching odds...")

    for i, event in enumerate(events_json, 1):
        event_id = event['id']
        home_team = event.get('home_team', 'Unknown')
        away_team = event.get('away_team', 'Unknown')

        print(f"  {i}/{len(events_json)}: {away_team} @ {home_team}")

        odds_response = requests.get(f'https://api.the-odds-api.com/v4/sports/{SPORT}/events/{event_id}/odds', params={
            'api_key': API_KEY,
            'bookmakers': BOOKMAKERS,
            'markets': MARKETS,
            'oddsFormat': ODDS_FORMAT,
            'dateFormat': DATE_FORMAT,
        })

        if odds_response.status_code != 200:
            print(f'    Failed to get odds: status_code {odds_response.status_code}, response body {odds_response.text}')
            continue

        odds_json = odds_response.json()
        all_odds_data.append(odds_json)

        remaining = odds_response.headers.get('x-requests-remaining', 'Unknown')
        used = odds_response.headers.get('x-requests-used', 'Unknown')
        print(f"    API Credits - Remaining: {remaining}, Used: {used}")

    if not all_odds_data:
        print("No odds data retrieved.")
        return

    print(f"\nProcessing {len(all_odds_data)} games of odds data...")

    formatted_props = format_props_data(all_odds_data)
    standard_props = filter_standard_props(formatted_props)

    if not standard_props:
        print("No standard Over/Under props found.")
        return

    filename = save_to_csv(standard_props)
    print(f"\nData saved to: {filename}")

    print_summary_stats(standard_props)

    print(f"\nSample props (first 5):")
    for i, prop in enumerate(standard_props[:5], 1):
        print(f"  {i}. {prop['player_name']} - {prop['market_display']} {prop['prop_type']} {prop['line']} "
              f"({prop['odds']})")

if __name__ == "__main__":
    main()

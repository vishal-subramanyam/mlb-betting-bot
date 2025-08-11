import requests
import json
from datetime import datetime
import pandas as pd
from typing import Dict, List, Optional

class PrizePicksMLBFetcher:
    def __init__(self):
        self.base_url = "https://api.prizepicks.com"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
    
    def get_leagues(self) -> Dict:
        """Fetch available leagues to find MLB league ID"""
        try:
            response = self.session.get(f"{self.base_url}/leagues")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Error fetching leagues: {e}")
            return {}
    
    def get_mlb_props(self) -> Dict:
        """Fetch MLB player props from PrizePicks"""
        try:
            response = self.session.get(f"{self.base_url}/projections")
            response.raise_for_status()
            data = response.json()
            mlb_props = self.filter_mlb_props(data)
            return mlb_props
        except requests.RequestException as e:
            print(f"Error fetching MLB props: {e}")
            return {}
    
    def filter_mlb_props(self, data: Dict) -> Dict:
        """Filter the data for MLB-related props"""
        mlb_data = {
            'projections': [],
            'players': {},
            'leagues': {},
            'stat_types': {}
        }
        
        if 'data' not in data:
            return mlb_data
            
        projections = data['data']
        included = data.get('included', [])
        
        for item in included:
            item_type = item.get('type')
            item_id = item.get('id')
            if item_type == 'new_player':
                mlb_data['players'][item_id] = item['attributes']
            elif item_type == 'league':
                mlb_data['leagues'][item_id] = item['attributes']
            elif item_type == 'stat_type':
                mlb_data['stat_types'][item_id] = item['attributes']
        
        for projection in projections:
            if projection.get('type') == 'projection':
                relationships = projection.get('relationships', {})
                league_data = relationships.get('league', {}).get('data')
                if league_data:
                    league_id = league_data.get('id')
                    league_info = mlb_data['leagues'].get(league_id, {})
                    if ('MLB' in league_info.get('name', '').upper() or 
                        'BASEBALL' in league_info.get('name', '').upper()):
                        mlb_data['projections'].append(projection)
        
        return mlb_data
    
    def format_props_data(self, mlb_data: Dict) -> List[Dict]:
        """Format the MLB props data into a readable structure"""
        formatted_props = []
        
        for projection in mlb_data['projections']:
            attrs = projection.get('attributes', {})
            relationships = projection.get('relationships', {})
            
            player_data = relationships.get('new_player', {}).get('data')
            player_id = player_data.get('id') if player_data else None
            player_info = mlb_data['players'].get(player_id, {}) if player_id else {}
            
            stat_type_data = relationships.get('stat_type', {}).get('data')
            stat_type_id = stat_type_data.get('id') if stat_type_data else None
            stat_type_info = mlb_data['stat_types'].get(stat_type_id, {}) if stat_type_id else {}
            
            prop = {
                'player_name': player_info.get('display_name', 'Unknown'),
                'team': player_info.get('team', 'Unknown'),
                'position': player_info.get('position', 'Unknown'),
                'stat_type': stat_type_info.get('name', 'Unknown'),
                'line_score': attrs.get('line_score'),
                'odds_type': attrs.get('odds_type'),
                'description': attrs.get('description', '')
            }
            
            if prop['odds_type'] == 'standard':
                formatted_props.append(prop)

        return formatted_props
    
    def save_to_csv(self, props_data: List[Dict], filename: str = "prizepicks.csv") -> str:
        """Save props data to a fixed CSV file"""
        df = pd.DataFrame(props_data)
        df.to_csv(filename, index=False)
        return filename
    
    def run(self, save_csv: bool = True) -> Dict:
        """Main method to fetch and process MLB props"""
        print("Fetching MLB player props from PrizePicks...")
        self.get_leagues()  # optional context
        mlb_data = self.get_mlb_props()
        
        if not mlb_data['projections']:
            print("No MLB props found.")
            return {'props': [], 'raw_data': mlb_data}
        
        formatted_props = self.format_props_data(mlb_data)
        print(f"Found {len(formatted_props)} MLB prop bets")
        
        if save_csv and formatted_props:
            filename = self.save_to_csv(formatted_props)
            print(f"Data saved to {filename}")
        
        if formatted_props:
            print("\nSample props:")
            for i, prop in enumerate(formatted_props[:5]):
                print(f"{i+1}. {prop['player_name']} ({prop['team']}) - {prop['stat_type']}: {prop['line_score']}")
        
        return {
            'props': formatted_props,
            'raw_data': mlb_data,
            'total_count': len(formatted_props)
        }

def main():
    fetcher = PrizePicksMLBFetcher()
    result = fetcher.run(save_csv=True)
    
    print(f"\nSummary:")
    print(f"Total MLB props found: {result['total_count']}")
    
    if result['props']:
        stat_counts = {}
        for prop in result['props']:
            stat = prop['stat_type']
            stat_counts[stat] = stat_counts.get(stat, 0) + 1
        
        print("\nProps by stat type:")
        for stat, count in sorted(stat_counts.items()):
            print(f"  {stat}: {count}")

if __name__ == "__main__":
    main()

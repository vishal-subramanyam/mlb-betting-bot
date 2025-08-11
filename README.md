# mlb-betting-bot
A bot to gather all MLB player props data and calculate the most profitable plays

How to use:
1. Get an API key from The Odds API (https://api.the-odds-api.com)
2. Input the API key into the api_getter.py file
3. Run the prizepicks_fetcher and api_getter files to gather MLB player prop data from PrizePicks and other books. These will generate CSVs containing all the odds that were fetched
4. Run either main.py for profitable plays, or run no_vig.py for no vig profitable plays

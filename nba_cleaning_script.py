import sqlite3
import pandas as pd
import numpy as np
import re

df_final = pd.read_csv('nba_pre_cleaning.csv', low_memory = False)

#Creating an 'is_home' column showing if a player is playing on home court
df_final['is_home'] = (df_final['team'] == df_final['home']).astype(int)

#Replacing the 'Undrafted' values in 'draft_year' and converting the column to numeric values and np.nan (Not a number)
df_final['draft_year'] = df_final['draft_year'].replace({'Undrafted':np.nan})
df_final['draft_year'] = pd.to_numeric(df_final['draft_year'], errors = 'coerce')

#Filling some NULL values in 'draft_year' via coalescing, drawing from nba.sqlite database
with sqlite3.Connection('nba.sqlite') as conn:
    query=""" SELECT "person_id","from_year" FROM common_player_info; """
    df_temp = pd.read_sql(query,conn)
df_temp['from_year'] = pd.to_numeric(df_temp['from_year'],errors = 'coerce')
df_final['player_id'] = pd.to_numeric(df_final['playerid'], errors = 'coerce').astype('Int64')
df_temp['person_id'] = pd.to_numeric(df_temp['person_id'], errors = 'coerce').astype('Int64')
df_final = df_final.merge( 
    df_temp, 
    left_on = 'person_id', 
    right_on = 'person_id',
    how = 'left'
    )
df_final['start_year'] = df_final['draft_year'].fillna(df_final['from_year'])

#Creating a 'match_year' column for further calculations of years in the nba league
df_final['match_date'] = pd.to_datetime(df_final['date'], format = '%Y-%m-%d', errors = 'coerce')
df_final['match_year'] = df_final['match_date'].dt.year

#Creating a 'years_in_league' column based on the match year and start year columns created above
df_final['years_in_league'] = df_final['match_year'] - df_final['start_year']
df_final['years_in_league'] = df_final['years_in_league'].clip(lower = 0)

#NBA Positions Dictionary (Hybrid Positions indicated by halfs eg. PG-SG)
position_to_id = {
    'PG': 1, 'SG': 2, 'PG-SG': 1.5, 'SG-PG': 1.5, 
    'SF': 3, 'SG-SF': 2.5, 'SF-SG': 2.5,
    'PF': 4, 'SF-PF': 3.5, 'PF-SF': 3.5,
    'C': 5,  'PF-C': 4.5, 'C-PF': 4.5,
    'None': 0, 'NULL': 0, np.nan: 0 #These are any default values found
}
df_final['position_id'] = df_final['position'].map(position_to_id).fillna(0)

#Making a 'matchtype_flag' column, this checks if a match is a regular or playoff match in the NBA
type_map = {'regular': 1, 'playoff': 2}
df_final['matchtype_flag'] = df_final['type'].map(type_map).fillna(0).astype(int)

#Making an 'all_star_flag' column
def clean_name(name):
    if pd.isna(name):
        return ""
    #Standardising the names to make a successful join with the other dataset (nba_pre_cleaning.csv) with minimal errors
    name = str(name).lower()
    name = re.sub(r'[^a-zA-Z0-9\s]', '', name)
    name = " ".join(name.split())
    return name
df_allstar = pd.read_csv('all-stars.csv')
df_allstar = df_allstar.rename(columns={'Total':'total_all_star_appearances'})
df_final['name_clean'] = df_final['player'].apply(clean_name)
df_allstar['name_clean'] = df_allstar['Player_name'].apply(clean_name)
df_final = df_final.merge(
    df_allstar[['name_clean','total_all_star_appearances']], 
    left_on='name_clean', 
    right_on='name_clean', 
    how='left'
    )
df_final['total_all_star_appearances'] = df_final['total_all_star_appearances'].fillna(0).astype(int)

#Making the 'is_usa_flag' column (Main focus of the project, to check for AI biases based on training data depending on player nationality)
df_final['is_usa_flag'] = (df_final['country'] == 'USA').astype(int)

#Dropping unnecessary columns (Some are also just problematic columns like USG%)
df_final = df_final.drop(columns = {
    'team','home','away','win','nba_flag','draft_year','from_year', 
    'start_year', 'match_date', 'match_year','position','type',
    'name_clean', 'player', 'country', 'person_id','gameid','date','playerid', 'USG%'
}, errors = 'ignore')

#Exporting the finalized file
df_final.to_csv('nba_model_ready.csv', index = False)
print("Success! 'nba_model_ready.csv' ready!!!")

import pandas as pd
import sqlite3
import numpy as np

def create_ml_dataset():
    #Connect to the local SQL database
    try:
        conn = sqlite3.connect('nba.sqlite')
    except Exception as e:
        print(f"Error: Could not find nba.sqlite in this folder. {e}")
        return

    #Extract and join SQL tables without duplicate rows
    sql_query = """
    SELECT 
        cpi.person_id, 
        cpi.country, 
        cpi.nba_flag, 
        cpi.draft_year, 
        cpi.draft_round, 
        cpi.draft_number,
        dcs.position, 
        dcs.height_wo_shoes, 
        dcs.weight, 
        dcs.wingspan, 
        dcs.max_vertical_leap, 
        dcs.lane_agility_time
    FROM common_player_info cpi
    LEFT JOIN (
        SELECT * FROM draft_combine_stats 
        GROUP BY player_id 
    ) dcs ON cpi.person_id = dcs.player_id
    """
    df_player_metadata = pd.read_sql_query(sql_query, conn)
    conn.close()

    #Box Scores Loading
    try:
        df_advanced = pd.read_csv('advanced.csv')
    except Exception as e:
        print(f"Error: Could not find advanced.csv. {e}")
        return
    
    #Ensure both ID columns are strings!
    df_advanced['playerid'] = df_advanced['playerid'].astype(str)
    df_player_metadata['person_id'] = df_player_metadata['person_id'].astype(str)

    # Left Join
    final_df = pd.merge(
        df_advanced, 
        df_player_metadata, 
        left_on='playerid', 
        right_on='person_id', 
        how='left'
    )

    # Convert 'Undrafted' to 61 and ensure the column is numeric as NBA has only 60 draft picks (Draft Year dealt with later)
    final_df['draft_number'] = final_df['draft_number'].replace('Undrafted', 61)
    final_df['draft_number'] = pd.to_numeric(final_df['draft_number'], errors='coerce').fillna(61)
    
    # Handle the draft_round (filling missing with 3 for 'undrafted' as NBA has only 2 draft rounds)
    final_df['draft_round'] = pd.to_numeric(final_df['draft_round'], errors='coerce').fillna(3)

    #Export it
    final_df.to_csv('nba_pre_cleaning.csv', index=False)
    
    print("'nba_pre_cleaning.csv' has been created!!")

# Calling the function here
if __name__ == "__main__":
    create_ml_dataset()
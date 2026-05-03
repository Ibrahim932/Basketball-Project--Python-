SELECT 'DROP TABLE IF EXISTS ' || name || ';' 
FROM sqlite_master 
WHERE type = 'table' 
  AND name NOT IN ('common_player_info', 'draft_combine_stats')
  AND name NOT LIKE 'sqlite_%';

VACUUM; -- Not doing this will result in sqlite storing the empty data as free space without giving it back to the OS
select table_name, string_agg(column_name, ', ' order by ordinal_position) cols
from `football-data-pipeline-gcp.marts.INFORMATION_SCHEMA.COLUMNS`
where table_name in (select table_name from `football-data-pipeline-gcp.marts.INFORMATION_SCHEMA.COLUMNS`
  where regexp_contains(column_name, r'rank|points|standing|final_position'))
group by 1 order by 1

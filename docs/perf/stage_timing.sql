-- Reusable per-stage timing probe for CityAgent pipeline.
-- Reconstructs single-turn wall time from llm_usage_records timestamps.
-- A "turn" = calls within 60s of each other (idle between turns removed).
-- Run: docker exec -i ca-postgres psql -U dash -d dash -f - < docs/perf/stage_timing.sql
--   or paste into: docker exec -i ca-postgres psql -U dash -d dash
-- Adjust the interval / org filter as needed. Re-run after each phase to prove deltas.

WITH ordered AS (
  SELECT report_id, scope, model_id, prompt_tokens, cache_read_tokens, created_at,
         extract(epoch FROM (created_at - lag(created_at)
           OVER (PARTITION BY report_id ORDER BY created_at))) AS gap
  FROM llm_usage_records
  WHERE created_at > now() - interval '4 days'
    AND report_id IS NOT NULL
    -- AND organization_id = 'b2bec83d-691b-4064-92dc-f51d9c8f2fd6'  -- optional scope
),
marked AS (  -- start a new turn when gap is null or > 60s
  SELECT *, sum(CASE WHEN gap IS NULL OR gap > 60 THEN 1 ELSE 0 END)
             OVER (PARTITION BY report_id ORDER BY created_at) AS turn_no
  FROM ordered
),
inturn AS (  -- delta only WITHIN a turn = clean stage wall time
  SELECT scope, model_id, prompt_tokens, cache_read_tokens,
         extract(epoch FROM (created_at - lag(created_at)
           OVER (PARTITION BY report_id, turn_no ORDER BY created_at))) AS stage_s
  FROM marked
)
SELECT scope,
       count(*)                      n,
       round(avg(prompt_tokens))     avg_in,
       round(avg(cache_read_tokens)) avg_cache,
       round(avg(stage_s)::numeric,1) avg_s,
       round((percentile_cont(0.95) WITHIN GROUP (ORDER BY stage_s))::numeric,1) p95_s
FROM inturn
WHERE stage_s IS NOT NULL AND stage_s <= 60   -- drop idle artifacts
GROUP BY scope
ORDER BY avg_s DESC;

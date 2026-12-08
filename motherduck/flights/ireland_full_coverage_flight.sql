-- BIEP v3 Ireland Full-Coverage Analytical View (valid DuckDB / DuckLake SQL)
-- Replaces legacy non-executable `CREATE FLIGHT` pseudo-SQL.
-- Expects DuckLake (`lake`) and/or Lance Namespace (`lance_ns`) attached via
-- `cianfhoghlaim.dlt_common.duckdb_lance.lakehouse_connection`.

WITH ireland_docs AS (
    SELECT
        subject,
        education_phase,
        language,
        COUNT(*) AS document_count,
        MAX(fetched_at) AS last_fetched_at
    FROM education.official_documents
    WHERE jurisdiction = 'ireland'
    GROUP BY subject, education_phase, language
)
SELECT
    subject,
    education_phase,
    language,
    document_count,
    last_fetched_at
FROM ireland_docs
ORDER BY education_phase, subject, language;

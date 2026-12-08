-- BIEP v3 England Full-Coverage Analytical View (valid DuckDB / DuckLake SQL)
-- Replaces legacy non-executable `CREATE FLIGHT` pseudo-SQL.

WITH england_docs AS (
    SELECT
        subject,
        exam_board,
        education_phase,
        COUNT(*) AS document_count,
        MAX(fetched_at) AS last_fetched_at
    FROM education.official_documents
    WHERE jurisdiction = 'england'
    GROUP BY subject, exam_board, education_phase
)
SELECT
    subject,
    exam_board,
    education_phase,
    document_count,
    last_fetched_at
FROM england_docs
ORDER BY education_phase, exam_board, subject;

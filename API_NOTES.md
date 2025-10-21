# API Usage Notes

## Search Service (Tavily Integration)
The search functionality is powered by Tavily.

### Endpoints
- `GET /search`: Perform a medical search.
  - Query Params: `q` (string)
  - Returns: List of reliable medical sources.

### Integration Notes
- Ensure queries are sanitized.
- Results are filtered by trusted medical sources only.

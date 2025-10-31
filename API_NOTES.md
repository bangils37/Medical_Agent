# API Usage Notes

## Search Service (Tavily Integration)
The search functionality is powered by Tavily.

### Endpoints
- `GET /search`: Perform a medical search.
  - Query Params: `q` (string)
  - Returns: List of reliable medical sources.

### Medical Intent Categories
The system classifies user queries into 12 distinct intents:
1. `SYMPTOM_CHECK`: Analyzing symptoms.
2. `LAB_INTERPRETATION`: Reading test results.
3. `MEDICATION_INFO`: Drug details and interactions.
4. `TREATMENT_ADVICE`: General care guidelines.
5. `EMERGENCY`: Critical situations.
6. `FIND_SPECIALIST`: Referral guidance.
7. `DIET_NUTRITION`: Nutritional advice.
8. `PREVENTIVE_CARE`: Vaccination/screening info.
9. `CHRONIC_MANAGEMENT`: Long-term condition tracking.
10. `MEDICAL_PROCEDURE`: Explaining surgeries/tests.
11. `INSURANCE_BILLING`: General policy info (non-legal).
12. `GENERAL_HEALTH`: General wellness queries.

### Integration Notes
- Ensure queries are sanitized.
- Results are filtered by trusted medical sources only.

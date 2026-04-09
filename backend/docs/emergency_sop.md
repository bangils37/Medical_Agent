# Standard Operating Procedures (SOP) for Medical Emergencies

## 1. Detection
The system uses `MedicalService.detect_medical_intent` to identify emergency situations based on keywords and LLM analysis.
Emergency categories include:
- `emergency`: Immediate life-threatening situations.
- `high_urgency`: Severe symptoms requiring prompt medical attention.

## 2. Response Protocol
When an emergency is detected:
1. **Bypass LLM**: The system must NOT use the LLM to generate a response to avoid latency and hallucination risks.
2. **Immediate Guidance**: Return a hard-coded response using `MedicalService.handle_emergency_response`.
3. **Hotline Prominence**: Ensure the 115 hotline is clearly visible.

## 3. Escalation
In future versions, the system should:
- Trigger automated alerts to medical staff (if applicable).
- Provide location-based directions to the nearest hospital.

## 4. Legal Compliance
All emergency responses must include the standard medical disclaimer.

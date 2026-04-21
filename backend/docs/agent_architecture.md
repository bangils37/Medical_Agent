# Medical Agent Architecture (New)

## Overview
Starting from Month 5 (Feb 2026), we are migrating the medical logic from a procedural service-based approach to an agentic approach using LangGraph.

## Core Components

### 1. `SubAgent` Base Class
Defined in `backend/agents/base.py`. This is the abstract base class for all agents in the system. It provides:
- A standardized `arun` method.
- Tool registration capabilities.
- Integration points for the main orchestrator graph.

### 2. `MedicalAgent`
Defined in `backend/agents/medical_agent/agent.py`. This class encapsulates all medical-specific logic, including:
- Intent detection.
- Emergency response handling.
- Medical disclaimer generation.
- Response formatting.

### 3. `HouseholdState`
Defined in `backend/app/core/state.py`. This is the shared state object used by LangGraph to pass data between nodes.

## Migration Strategy
- **Phase 1:** Wrap existing `MedicalService` logic into `MedicalAgent`. (Completed)
- **Phase 2:** Implement LangGraph workflow inside `MedicalAgent`. (In Progress)
- **Phase 3:** Introduce specialized nodes (Reasoning, Retrieval, etc.).

# Medical Agent Frontend

Medical-grade industrial AI interface built with React + Vite + Tailwind CSS.

## Design System: Industrial Medical
The design identity is centered around high-reliability and precision.
- **Colors**:
  - `industrial-blue`: Primary background/accents.
  - `electric-blue`: Interaction highlights.
- **Typography**: Be Vietnam Pro (Clean, professional, high readability).
- **Visual Style**: Glassmorphism with circuit-inspired backgrounds.

## Installation
1. Clone the repository.
2. Install dependencies:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```

> [!NOTE]
> This project uses Vite 6. If you encounter issues with Node.js versions, ensure you are using Node 18+.

## Search & Error Handling
- **Search Logic**: Queries are optimized by appending relevant medical keywords automatically.
- **Error Handling**: 
  - Implementation of exponential backoff for handling rate limits (429 errors) from upstream APIs.
  - Context window management to prevent token overflow.
  - Reliable link filtering (top 5 results).

## Features
- Real-time medical chat interface.
- Industrial UI components.
- Responsive design for medical tablets/desktops.

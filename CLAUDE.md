# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Personal Dietitian — a FastAPI-based backend that provides a dietary assistant API. Currently implements image upload with multi-layer validation (extension, file size, magic bytes, extension-content consistency). The project uses Chinese for user-facing messages and code comments.

## Project Structure

```
backend/       — FastAPI application
  main.py      — App entry point, all upload logic and validation
  tests/       — pytest test suite
  requirements.txt
frontend/      — Next.js 14 (React 18, TypeScript, Tailwind, shadcn/ui, Zustand, Recharts, react-webcam)
  app/         — App Router: layout, page, globals.css
  components/  — ui (Button), api-status
  lib/         — utils (cn)
  .env.local   — NEXT_PUBLIC_API_URL（ .env.local.example）
```

## Language Convention

User-facing messages (API error/success messages) and code comments are written in Chinese. Keep this convention when adding new code.

## Commands

### Backend

```bash
pip install -r backend/requirements.txt                                  
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000           
python backend/main.py                                                   
pytest backend/tests/                                                   
pytest backend/tests/test_upload.py::TestUploadImageSuccess::test_upload_valid_jpeg  
```

### Frontend

```bash
cd frontend && npm install                                               
cd frontend && npm run dev                                              
cd frontend && npm run build && npm run start                            
cd frontend && npm run lint                                             
cd frontend && npx shadcn@latest add <组件名>                             
```

## Architecture

- **Single-module backend**: All API routes, Pydantic models, validation logic, and constants live in `main.py`. The validation pipeline runs sequentially: extension → file size → magic bytes → extension-content match.
- **Image validation**: Uses magic byte signatures (not MIME type headers) to verify actual file content. `EXT_TYPE_MAP` maps extensions to content types for consistency checks. Allowed: `.jpg`, `.jpeg`, `.png`; size range: 1 KB–10 MB.
- **File storage**: Uploaded files are saved to an `uploads/` directory with UUID-generated filenames.
- **Validation error codes** (enum `ValidationErrorCode`): `FILE_EMPTY`, `FILE_TOO_SMALL`, `FILE_TOO_LARGE`, `INVALID_EXTENSION`, `INVALID_CONTENT`, `EXTENSION_MISMATCH`. Failed validations return HTTP 200 with `{"success": false, "error": {code, message, details}}`.
- **Frontend → Backend**: `NEXT_PUBLIC_API_URL` env var (default `http://localhost:8000`). `GET /` for health check; `POST /upload/image` (FormData, field `file`) for image upload. See `components/api-status.tsx` for fetch pattern.
- **Frontend UI stack**: Next.js 14 App Router, shadcn/ui components (CVA + Radix), Tailwind with CSS-variable theming (light/dark). Zustand, Recharts, and react-webcam are included as dependencies but not yet used.
- **Test setup**: `conftest.py` adds the project root to `sys.path`. Tests use `fastapi.testclient.TestClient` with synthetic image data (magic byte headers + padding). An autouse fixture cleans up uploaded files after each test.

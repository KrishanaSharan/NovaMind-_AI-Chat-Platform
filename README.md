# AI Chat Platform

AI Chat Platform, also named Nova AI in the user-facing screens, is a full-stack AI workspace built with FastAPI, SQLAlchemy, MySQL or SQLite, vanilla JavaScript, HTML, and CSS. The project brings multiple AI features into one platform: authenticated chat, guest chat, PDF question answering, image and visual generation, YouTube video summarization, YouTube frame capture, browser voice support, and an admin dashboard.

The main goal of this project is to provide a simple but complete AI productivity platform where users can create an account, chat with different AI models, upload documents, generate creative media, summarize YouTube videos, and manage their activity from a clean web interface.

## Project Overview

This application is divided into two main parts:

- Backend: A FastAPI REST API that handles authentication, database operations, AI provider calls, PDF processing, image generation, YouTube transcript processing, video downloading, frame capture, and admin endpoints.
- Frontend: A static HTML, CSS, and JavaScript interface with pages for landing, login, signup, email verification, password reset, chat, admin, OAuth callback, and YouTube summarization.

The backend exposes API routes under `/api/...`, while the frontend communicates with those routes using JavaScript.

## Key Features

- User signup and login with JWT authentication.
- Email verification support through SMTP.
- Forgot password and reset password flow.
- Google OAuth login support.
- Optional two-factor authentication using TOTP.
- User profile update and account deletion.
- Guest chat with a limited number of messages.
- Authenticated chat with saved chat history.
- AI model and provider selection.
- PDF upload, text extraction, listing, deletion, and PDF question answering.
- Image generation with multiple generation modes.
- AI prompt enhancement for image and video prompts.
- SVG roadmap generation for learning roadmap visuals.
- Animated SVG fallback for video-style generation.
- YouTube transcript extraction and AI summarization.
- Custom YouTube summary requirements, such as short summary, detailed notes, Hindi output, key points, or timestamp-wise summary.
- Important timestamp extraction from YouTube summaries.
- YouTube video download and frame capture at selected timestamps.
- Static serving of generated images, SVGs, and captured YouTube frames.
- Browser voice API status endpoint.
- Admin dashboard endpoints for users, statistics, account status updates, and login logs.
- Model usage logging.
- Login logging.
- Basic security middleware and rate limiting support.
- Render deployment guidance.

## AI Providers and Models

The chat system supports multiple AI providers through a common backend service:

- Gemini: `gemini-2.5-flash`, `gemini-2.5-flash-lite`, `gemini-2.5-pro`
- Groq: `llama-3.1-8b-instant`, `llama-3.3-70b-versatile`, `openai/gpt-oss-20b`, `openai/gpt-oss-120b`
- OpenRouter: `openrouter/free`
- Ollama: `llama3.2`, `mistral:latest`, `qwen2.5`, `mistral`

The PDF question-answering feature uses the same AI service and defaults to Ollama with Mistral.

## Image and Video Generation

The image generation module supports several visual generation paths:

- SVG roadmap generation for structured learning roadmaps.
- Gemini image generation using `gemini-2.5-flash-image`.
- Pollinations image generation with FLUX, GPT Image, and Turbo style options.
- Seedream generation when an API key is configured.
- Animated SVG video fallback.
- Seedance and Veo-style video options when the required API key is available.

Generated files are stored in `backend/static/generated` and can be served through the FastAPI static route.

## YouTube Summarizer

The YouTube module accepts a YouTube URL and user requirement, extracts the video ID, fetches the transcript, sends the transcript to the selected AI model, and returns:

- Video title placeholder.
- Main summary.
- Key points.
- Timestamp notes.
- Raw AI summary.
- Important timestamps for frame capture.

The frame capture feature downloads the YouTube video temporarily, captures images at selected timestamps, saves the frames in `backend/static/youtube_frames`, returns public image URLs, and then cleans up the temporary downloaded video.

## Authentication and Security

The authentication system includes:

- Password hashing.
- JWT access tokens.
- Email verification tokens.
- Password reset tokens.
- Google OAuth callback handling.
- TOTP-based two-factor authentication setup, verification, and disable flow.
- User activity cleanup when an account is deleted.

The project also includes security middleware setup and `slowapi` in the backend dependencies for rate limiting support.

## Admin Features

The admin API provides endpoints for:

- Admin login.
- Listing users.
- Viewing user, verification, chat, and usage statistics.
- Enabling or disabling user accounts.
- Viewing login logs.

The backend also creates a default admin record during startup when no admin user exists in the `admin_users` table.

## Database

The project uses SQLAlchemy ORM. It can connect to:

- MySQL using `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME`.
- SQLite or another supported database through `DATABASE_URL`.

Main database tables include:

- `users`
- `email_verifications`
- `password_resets`
- `chats`
- `messages`
- `api_keys`
- `model_usage`
- `generated_images`
- `uploaded_files`
- `admin_users`
- `login_logs`

## Tech Stack

- FastAPI for the backend API.
- Uvicorn as the ASGI server.
- SQLAlchemy for database models and queries.
- PyMySQL for MySQL database connection.
- Pydantic for request and response schemas.
- python-jose for JWT handling.
- Passlib and bcrypt for password hashing.
- HTTPX for async API calls to AI providers.
- pypdf for PDF text extraction.
- yt-dlp and transcript utilities for YouTube workflows.
- HTML, CSS, and vanilla JavaScript for the frontend.

## Project Structure

```text
ai-chat-platform/
  backend/
    app/
      middleware/
        security.py
      models/
        user.py
      routes/
        admin.py
        auth.py
        chats.py
        health.py
        images.py
        pdfs.py
        voice.py
        youtube.py
      schemas/
        auth.py
        chat.py
        youtube.py
      services/
        ai_service.py
        frame_capture.py
        youtube_downloader.py
        youtube_summary.py
        youtube_transcript.py
      utils/
        auth_utils.py
        email_utils.py
        totp_utils.py
      config.py
      database.py
      main.py
    static/
      generated/
      youtube_frames/
    uploads/
    .env.example
    database.sql
    requirements.txt
  frontend/
    assets/
      css/
      js/
    admin.html
    chat.html
    forgot-password.html
    index.html
    login.html
    oauth-callback.html
    reset-password.html
    signup.html
    verify-email.html
    youtube-summarizer.html
  README.md
```

## Environment Variables

Create `backend/.env` from `backend/.env.example` and configure the values needed for your local setup.

Important variables include:

- `DATABASE_URL`
- `DB_HOST`
- `DB_PORT`
- `DB_USER`
- `DB_PASSWORD`
- `DB_NAME`
- `SECRET_KEY`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `FRONTEND_URL`
- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USER`
- `SMTP_PASSWORD`
- `SMTP_FROM`
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REDIRECT_URI`
- `GEMINI_API_KEY`
- `GROQ_API_KEY`
- `OPENROUTER_API_KEY`
- `OLLAMA_BASE_URL`
- `SEEDREAM_API_KEY`
- `POLLINATIONS_API_KEY`

## Backend Setup

1. Create a MySQL database named `ai_chat_platform`, or configure `DATABASE_URL` for another supported database.
2. Import `backend/database.sql` if you are using the provided SQL setup.
3. Create and configure `backend/.env`.
4. Install backend dependencies:

```bash
cd backend
pip install -r requirements.txt
```

5. Start the backend server:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:

```text
http://localhost:8000
```

## Frontend Setup

Open the `frontend` folder with a static server, such as VS Code Live Server, or serve it with any local static file server.

The main pages are:

- `index.html`
- `login.html`
- `signup.html`
- `chat.html`
- `youtube-summarizer.html`
- `admin.html`

## Render Deployment Guide

1. Create a Render web service for the backend.
2. Set the build command:

```bash
pip install -r backend/requirements.txt
```

3. Set the start command:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 10000
```

4. Add the required environment variables from `backend/.env.example`.
5. Push the project to GitHub and connect the repository to Render.

## Summary

AI Chat Platform is a complete AI assistant web application that combines conversation, document understanding, media generation, YouTube learning tools, authentication, and admin management. It is designed as a practical full-stack project for learning how modern AI features can be integrated into a real web platform using FastAPI, SQLAlchemy, JavaScript, and external AI APIs.

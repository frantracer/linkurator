# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Linkurator is a Next.js web application that helps users categorize their YouTube subscriptions into topics and view videos from channels in those categories. The frontend connects to a separate backend service for data and authentication.

## Development Commands

- `yarn dev` - Start development server (requires backend running on localhost:9000)
- `yarn build` - Build production version
- `yarn start` - Start production server
- `yarn lint` - Run ESLint
- `yarn test` - Run Jest tests
- `yarn run audit` - Check dependencies for known vulnerabilities (audit-ci; allowlist in `audit-ci.jsonc`)
- `yarn coverage` - Run tests with coverage report
- `yarn install` - Install dependencies

## Architecture

### Tech Stack
- **Framework**: Next.js 14 with App Router
- **Styling**: Tailwind CSS + DaisyUI components
- **State Management**: React Query (@tanstack/react-query) for server state
- **Internationalization**: next-intl
- **Testing**: Jest + React Testing Library
- **Type Safety**: TypeScript

### Project Structure

**Configuration**:
- `configuration.ts` - Every URL the app uses, as functions: `webPaths` (relative frontend routes, e.g. `webPaths.topic(id)`, turned absolute with `webUrl()`) and `apiPaths` (absolute backend URLs, e.g. `apiPaths.topicItems(id)`). Query strings are appended by the caller. Never concatenate route strings outside this file
- Environment-aware: localhost:9000 for dev API, api.linkurator.com for prod

**Components** (Atomic Design Pattern):
- `components/atoms/` - Basic UI components (Button, Input, etc.)
- `components/molecules/` - Composite components (SearchBar, Card, etc.) 
- `components/organism/` - Complex feature components (modals, grids, etc.)

**Core Directories**:
- `app/` - Next.js App Router pages and layouts
- `entities/` - TypeScript interfaces/types
- `hooks/` - Custom React hooks for data fetching and state
- `services/` - API service functions
- `utilities/` - Helper functions
- `i18n/` - Internationalization config
- `messages/` - Translation files (en.json, es.json)

### Key Patterns

**Data Fetching**: All API calls use React Query hooks (prefix `use*`) that handle caching, loading states, and error handling.

**Routing**: Uses Next.js App Router with dynamic segments like `[[...id]]` for flexible routing.

**Styling**: Combines Tailwind utility classes with DaisyUI component classes.

**Authentication**: Integrates with backend OAuth flow via redirects to API endpoints.

## Development Notes

- Backend dependency: Requires [linkurator-backend](https://github.com/frantracer/linkurator-backend) running locally
- Uses MSW (Mock Service Worker) for testing (public/mockServiceWorker.js)
- Deploys to Vercel on main branch pushes

## Backend API References

- Backend schema is available in http://localhost:9000/openapi.json
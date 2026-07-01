# Sequence Diagrams

## 1. Authentication

```mermaid
sequenceDiagram
    actor U as Participant
    participant FE as React SPA
    participant API as FastAPI
    participant DB as PostgreSQL

    U->>FE: Enter email + password
    FE->>API: POST /auth/login
    API->>DB: Look up user by email
    DB-->>API: User (hashed password)
    API->>API: verify_password (bcrypt)
    API->>API: create_access_token (JWT)
    API->>DB: Insert audit_log (user.login)
    API-->>FE: { access_token, user }
    FE->>FE: Persist token (localStorage)
    FE-->>U: Redirect to instructions
```

## 2. Assessment lifecycle

```mermaid
sequenceDiagram
    actor U as Participant
    participant FE as React SPA
    participant API as FastAPI
    participant AS as AssessmentService
    participant CS as ClaudeService
    participant C as Claude API
    participant DB as PostgreSQL

    U->>FE: Start assessment
    FE->>API: POST /assessment/start
    API->>AS: start(user)
    AS->>DB: Create Assessment + Session
    AS->>CS: generate_question(civic, medium, [])
    CS->>C: messages.create
    C-->>CS: question JSON
    CS->>CS: validate + dedup
    CS->>DB: log generation
    AS->>DB: persist Question
    API-->>FE: Q1 (no answer key) + progress

    loop For each of 15 questions
        U->>FE: Select option (1–4) + continue
        FE->>API: POST /assessment/answer
        API->>AS: answer(question, option)
        AS->>DB: Insert Response (+ points)
        AS->>AS: next_difficulty(correct?)
        AS->>DB: update section difficulty cursor
        API-->>FE: { is_assessment_complete }
        alt more questions remain
            FE->>API: POST /assessment/next
            API->>AS: next_question()
            AS->>CS: generate_question(section, difficulty, used[])
            CS->>C: messages.create
            C-->>CS: question JSON
            AS->>DB: persist Question
            API-->>FE: next question + progress
        end
    end

    FE->>API: POST /assessment/finish
    API->>AS: finish()
    AS->>AS: compute_score (weighted, per-section)
    AS->>DB: persist Score, mark completed
    API-->>FE: ScoreResponse
    FE-->>U: Results dashboard (radar, breakdown)

    U->>FE: Review answers
    FE->>API: GET /assessment/review
    API-->>FE: Questions + correct answers + explanations
```

## 3. Question generation with retry & fallback

```mermaid
sequenceDiagram
    participant AS as AssessmentService
    participant CS as ClaudeService
    participant RL as Redis (rate limit + cache)
    participant C as Claude API
    participant DB as PostgreSQL

    AS->>CS: generate_question(section, difficulty, existing[])
    CS->>RL: enforce generation rate limit
    CS->>RL: cache get (assessment + prompt hash)
    alt cache hit (valid, non-duplicate)
        RL-->>CS: cached raw response
    else miss
        loop up to CLAUDE_MAX_RETRIES
            CS->>C: messages.create(system, user[+novelty nudge])
            C-->>CS: text
            CS->>CS: extract JSON → GeneratedQuestion.validate
            alt invalid or duplicate
                Note over CS: retry
            else valid & unique
                CS->>RL: cache set (raw)
            end
        end
        opt all retries failed / no API key
            CS->>CS: offline fallback bank
        end
    end
    CS->>DB: insert ClaudeGenerationLog (tokens, cost, latency, outcome)
    CS-->>AS: GenerationOutcome (validated question)
```

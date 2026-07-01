# Entity-Relationship Diagram

The schema has nine entities. `Assessment` is the aggregate root for an attempt;
`AssessmentSession` holds live runtime/adaptive state; `ClaudeGenerationLog`,
`PromptVersion`, and `AuditLog` provide the operational/audit surface.

```mermaid
erDiagram
    USER ||--o{ ASSESSMENT : takes
    ASSESSMENT ||--|| ASSESSMENT_SESSION : has
    ASSESSMENT ||--o{ QUESTION : contains
    ASSESSMENT ||--o{ RESPONSE : records
    ASSESSMENT ||--o| SCORE : produces
    QUESTION ||--o| RESPONSE : answered_by
    ASSESSMENT ||--o{ CLAUDE_GENERATION_LOG : logs
    PROMPT_VERSION ||--o{ CLAUDE_GENERATION_LOG : used_by

    USER {
        uuid id PK
        string email UK
        string full_name
        string hashed_password
        string role "participant|admin"
        bool is_active
        datetime created_at
        datetime updated_at
    }

    ASSESSMENT {
        uuid id PK
        uuid user_id FK
        string status "in_progress|completed|abandoned"
        datetime started_at
        datetime completed_at
    }

    ASSESSMENT_SESSION {
        uuid id PK
        uuid assessment_id FK,UK
        string session_token UK
        string current_section
        int section_index
        json section_difficulty "section -> next difficulty"
        datetime last_activity_at
        string ip_address
        string user_agent
    }

    QUESTION {
        uuid id PK
        uuid assessment_id FK
        string section
        int section_order
        int global_order
        text question_text
        json options "4 strings"
        int correct_option "0-based"
        string difficulty
        string category
        text explanation
        text learning_objective
        string content_hash
        json token_signature
    }

    RESPONSE {
        uuid id PK
        uuid assessment_id FK
        uuid question_id FK,UK
        int selected_option
        bool is_correct
        int points_awarded
        int time_taken_ms
        datetime answered_at
    }

    SCORE {
        uuid id PK
        uuid assessment_id FK,UK
        int raw_score
        int max_score
        float percentage
        int correct_count
        int total_questions
        string competency_level
        int completion_time_seconds
        json section_scores
        json difficulty_distribution
    }

    PROMPT_VERSION {
        uuid id PK
        string name
        string section "nullable"
        int version
        text system_prompt
        text user_prompt_template
        bool is_active
        text notes
    }

    CLAUDE_GENERATION_LOG {
        uuid id PK
        uuid assessment_id FK "nullable"
        uuid prompt_version_id FK "nullable"
        string section
        string requested_difficulty
        string model
        bool success
        int attempts
        bool used_fallback
        bool was_duplicate_rejected
        text error_message
        text raw_response
        int input_tokens
        int output_tokens
        float estimated_cost_usd
        int latency_ms
        json extra
    }

    AUDIT_LOG {
        uuid id PK
        uuid user_id "loose ref"
        string action
        string resource_type
        string resource_id
        string ip_address
        string user_agent
        text detail
        json extra
    }
```

Notes:

- `AUDIT_LOG.user_id` is intentionally **not** a foreign key so audit history
  survives user deletion.
- `QUESTION.correct_option` and `RESPONSE.selected_option` are zero-based
  indices into `QUESTION.options`.
- Every table also carries `created_at` / `updated_at` (omitted above for the
  operational tables for brevity).

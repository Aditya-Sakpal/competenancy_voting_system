// Shared TypeScript types mirroring the backend API contracts.

export type Section = "civic_knowledge" | "policy_reasoning" | "critical_thinking";
export type Difficulty = "easy" | "medium" | "hard" | "expert";
export type AssessmentStatus = "in_progress" | "completed" | "abandoned";
export type UserRole = "participant" | "admin";

export interface User {
  id: string;
  email: string;
  full_name: string | null;
  role: UserRole;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface QuestionPublic {
  id: string;
  section: Section;
  section_order: number;
  global_order: number;
  question_text: string;
  options: string[];
  difficulty: Difficulty;
  category: string;
}

export interface ProgressInfo {
  current_section: Section;
  section_display: string;
  section_number: number;
  total_sections: number;
  question_number_in_section: number;
  questions_per_section: number;
  overall_answered: number;
  overall_total: number;
  current_difficulty: Difficulty;
  section_time_limit_seconds: number;
  section_seconds_remaining: number;
}

export interface StartResponse {
  assessment_id: string;
  session_token: string;
  status: AssessmentStatus;
  progress: ProgressInfo;
  question: QuestionPublic;
}

export interface CurrentQuestionResponse {
  assessment_id: string;
  status: AssessmentStatus;
  progress: ProgressInfo | null;
  question: QuestionPublic | null;
  is_complete: boolean;
}

export interface AnswerResponse {
  recorded: boolean;
  answered_count: number;
  total_questions: number;
  is_section_complete: boolean;
  is_assessment_complete: boolean;
}

export interface SectionScore {
  section: Section;
  section_display: string;
  raw: number;
  max: number;
  percentage: number;
  correct: number;
  total: number;
}

export interface ScoreResponse {
  assessment_id: string;
  status: AssessmentStatus;
  raw_score: number;
  max_score: number;
  percentage: number;
  correct_count: number;
  total_questions: number;
  competency_level: string;
  completion_time_seconds: number | null;
  section_scores: SectionScore[];
  difficulty_distribution: Record<string, { attempted: number; correct: number }>;
  strengths: string[];
  weaknesses: string[];
}

export interface ReviewQuestion {
  id: string;
  section: Section;
  section_display: string;
  global_order: number;
  question_text: string;
  options: string[];
  correct_option: number;
  selected_option: number | null;
  is_correct: boolean;
  difficulty: Difficulty;
  category: string;
  explanation: string;
  learning_objective: string;
  points_awarded: number;
}

export interface ReviewResponse {
  assessment_id: string;
  questions: ReviewQuestion[];
}

// ----- Admin -----

export interface TokenUsageSummary {
  total_generations: number;
  successful_generations: number;
  failed_generations: number;
  total_input_tokens: number;
  total_output_tokens: number;
  estimated_cost_usd: number;
  average_attempts: number;
  fallback_count: number;
  duplicate_rejections: number;
}

export interface StatisticsResponse {
  total_users: number;
  total_assessments: number;
  completed_assessments: number;
  in_progress_assessments: number;
  average_score_percentage: number | null;
  average_completion_seconds: number | null;
  score_distribution: Record<string, number>;
  section_average_percentages: Record<string, number>;
  difficulty_distribution: Record<string, number>;
  token_usage: TokenUsageSummary;
}

export interface GenerationLogEntry {
  id: string;
  assessment_id: string | null;
  section: Section;
  requested_difficulty: Difficulty;
  model: string;
  success: boolean;
  attempts: number;
  used_fallback: boolean;
  was_duplicate_rejected: boolean;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
  latency_ms: number;
  error_message: string | null;
  created_at: string;
}

export interface PromptVersionResponse {
  id: string;
  name: string;
  section: Section | null;
  version: number;
  system_prompt: string;
  user_prompt_template: string;
  is_active: boolean;
  notes: string | null;
  created_at: string;
}

export interface GeneratedQuestionPreview {
  question_text: string;
  options: string[];
  correct_option: number;
  difficulty: Difficulty;
  category: string;
  explanation: string;
  learning_objective: string;
  attempts: number;
  used_fallback: boolean;
}

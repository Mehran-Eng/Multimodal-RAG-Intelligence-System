export interface User {
  user_id: number;
  email: string;
  name: string;
}

export interface Document {
  doc_id: number;
  filename: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  status: 'uploading' | 'processing' | 'ready' | 'error';
  progress_percent: number;
  page_count: number;
  chunk_count: number;
  created_at: string;
}

export interface Citation {
  doc_id: number;
  filename: string;
  page_number: number;
  chunk_index: number;
  text_preview: string;
  relevance_score: number;
}

export interface QueryHistoryItem {
  query_id: number;
  question: string;
  answer: string;
  created_at: string;
}

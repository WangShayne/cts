export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface Project {
  id: number;
  name: string;
  vehicle_model: string | null;
  description: string | null;
  status: string;
  owner_id: number;
  created_at: string;
  updated_at: string;
  requirement_count: number;
  testcase_count: number;
}

export interface Document {
  id: number;
  project_id: number;
  filename: string;
  original_filename: string;
  doc_type: string;
  file_size: number;
  version: string;
  parse_status: string;
  parse_error: string | null;
  template_id: number | null;
  created_at: string;
  updated_at: string;
}

export interface Requirement {
  id: number;
  project_id: number;
  document_id: number | null;
  req_code: string;
  parent_id: number | null;
  title: string;
  description: string | null;
  module: string | null;
  priority: string | null;
  asil_level: string | null;
  status: string;
  version: string;
  sort_order: number;
  created_at: string;
  updated_at: string;
  children?: Requirement[];
}

export interface Signal {
  id: number;
  project_id: number;
  signal_name: string;
  bus_type: string;
  message_name: string | null;
  message_id: string | null;
  start_bit: number | null;
  length: number | null;
  byte_order: string | null;
  value_type: string | null;
  factor: number | null;
  offset: number | null;
  min_value: number | null;
  max_value: number | null;
  unit: string | null;
  value_table: Record<string, string> | null;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface TestStep {
  id: number;
  testcase_id: number;
  step_order: number;
  action: string;
  expected_result: string;
  signal_name: string | null;
  signal_value: string | null;
  wait_time_ms: number | null;
  created_at: string;
}

export interface TestCase {
  id: number;
  project_id: number;
  tc_code: string;
  title: string;
  precondition: string | null;
  test_type: string;
  priority: string | null;
  asil_level: string | null;
  status: string;
  generated_by: string;
  created_by_id: number | null;
  reviewed_by_id: number | null;
  review_comment: string | null;
  sort_order: number;
  created_at: string;
  updated_at: string;
  steps: TestStep[];
  requirement_ids: number[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
}

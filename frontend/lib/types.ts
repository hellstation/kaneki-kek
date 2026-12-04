export type ModuleStatus = "running" | "done" | "empty" | "error";

export type OsintModule = {
  id: string;
  title: string;
  status: ModuleStatus;
  count: number;
  data?: Record<string, unknown>;
};

export type SearchMeta = {
  query: string;
  original: string;
  query_type: string;
  type_label: string;
  mode: string;
};

export type User = { id: number; username: string };

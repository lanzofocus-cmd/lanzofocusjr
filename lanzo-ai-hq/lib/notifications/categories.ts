import type { NotificationCategory } from "@/lib/database/schema";

/** Display metadata for notification categories (shared by server and browser). */
export const CATEGORY_META: Record<NotificationCategory, { label: string; hint: string; color: string; icon: string }> = {
  task_completed: { label: "Task completed", hint: "An AI employee finishes a task.", color: "#34d399", icon: "check" },
  approval_required: { label: "Approval required", hint: "An employee asks for your sign-off.", color: "#fbbf24", icon: "approvals" },
  employee_error: { label: "Employee errors", hint: "An employee hits an error or goes into error status.", color: "#f87171", icon: "alert" },
  manager_attention: { label: "Manager needs attention", hint: "The Manager asks you a question, reports a problem or delivers results.", color: "#a78bfa", icon: "comms" },
  spending: { label: "Monthly spending", hint: "API spending reaches 80% and 100% of the monthly limit.", color: "#fb923c", icon: "costs" },
  morning_brief: { label: "Morning brief", hint: "A daily summary at the time you choose: videos ready, approvals waiting, tasks done.", color: "#fde68a", icon: "dashboard" },
  delivery_test: { label: "Delivery tests", hint: "Test notifications you send yourself from Settings.", color: "#38bdf8", icon: "bell" },
};

import { useQuery } from "@tanstack/react-query";
import { MOCK_COMPANIES, MOCK_DASHBOARD_DATA, MOCK_EVALUATION } from "../mocks";

// These hooks simulate network delay
const delay = (ms: number) => new Promise(res => setTimeout(res, ms));

export function useCompanies() {
  return useQuery({
    queryKey: ["companies"],
    queryFn: async () => {
      await delay(500);
      return MOCK_COMPANIES;
    }
  });
}

export function useDashboardData() {
  return useQuery({
    queryKey: ["dashboardData"],
    queryFn: async () => {
      await delay(600);
      return MOCK_DASHBOARD_DATA;
    }
  });
}

export function useEvaluationReport(id: string) {
  return useQuery({
    queryKey: ["evaluation", id],
    queryFn: async () => {
      await delay(800);
      return MOCK_EVALUATION;
    }
  });
}

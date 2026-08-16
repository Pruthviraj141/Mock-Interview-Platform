export interface CompanyProfile {
  id: string;
  name: string;
}

export interface EvaluationReport {
  score: number;
  notes: string;
}

export const MOCK_COMPANIES: CompanyProfile[] = [
  { id: "c1", name: "TCS" },
  { id: "c2", name: "Infosys" },
  { id: "c3", name: "Amazon" },
  { id: "c4", name: "Google" },
  { id: "c5", name: "Microsoft" },
];

export const MOCK_EVALUATION: EvaluationReport = {
  score: 85,
  notes: "The candidate demonstrated strong knowledge of core data structures, but struggled slightly with the optimal time complexity on the dynamic programming problem. Communication was clear."
};

export const MOCK_DASHBOARD_DATA = {
  readinessPercentage: 78,
  targetCompanies: [
    { company: "TCS", readiness: 90 },
    { company: "Amazon", readiness: 65 },
  ],
  weakAreas: [
    { topic: "System Design", score: 40 },
    { topic: "Dynamic Programming", score: 55 }
  ],
  streak: 5
};

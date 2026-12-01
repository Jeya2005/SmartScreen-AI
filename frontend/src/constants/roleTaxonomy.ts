// Generated from models/role_taxonomy.py. Do not edit independently.
export const TAXONOMY_VERSION = "smartscreen_role_taxonomy_v2" as const;
export const CANONICAL_ROLE_LABELS = [
  "Software Engineer",
  "Software Engineer - Frontend",
  "Software Engineer - Backend",
  "Software Engineer - Full Stack",
  "Mobile App Developer",
  "Java Developer",
  "Python Developer",
  ".NET Developer",
  "Web Developer",
  "Game Developer",
  "Embedded Systems Engineer",
  "QA Engineer",
  "Automation Testing Engineer",
  "Data Scientist",
  "Data Analyst",
  "Data Engineer",
  "AI Engineer",
  "MLOps Engineer",
  "BI Analyst / Developer",
  "Research Scientist (AI/ML)",
  "DevOps Engineer",
  "Cloud Engineer",
  "Site Reliability Engineer",
  "Systems Administrator",
  "Network Engineer",
  "Network Security Engineer",
  "Platform Engineer",
  "ETL Developer",
  "IoT Engineer",
  "Robotics Engineer",
  "SAP Developer / Consultant",
  "Project Manager / PMO",
  "Technical Business Analyst",
  "Electrical Engineer"
] as const;
export type CanonicalRole = (typeof CANONICAL_ROLE_LABELS)[number];
export type EvaluationStatus =
  | "INTERNAL_SOURCE_SPLIT_EVALUATED_NOT_EXTERNALLY_VALIDATED"
  | "NO_INTERNAL_SOURCE_SPLIT_HOLDOUT_COVERAGE"
  | "EXTERNAL_INDEPENDENT_HOLDOUT_EVALUATED"
  | "EXTERNAL_INDEPENDENT_HOLDOUT_LIMITED_SUPPORT"
  | "NO_EXTERNAL_HOLDOUT_COVERAGE"
  | "SYNTHETIC_ONLY_NOT_INDEPENDENTLY_EVALUATED"
  | "ABSTAINED_LOW_CONFIDENCE"
  | "NOT_AVAILABLE";
